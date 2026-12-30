"""Check one V2 chat submission using per-client events and separately captured file bytes.

A trace spans one connection and case. It starts with HELLO and WELCOME. Wire
events include transfer_id (32 lowercase hex digits) and the decoded frame
fields. DATA.sha256 covers the uncompressed slice. CHAT_SENT/CHAT_RECEIVED
carry the synthetic message, HOVER and CONFIRM the full ref. Sequence numbers
and monotonic times are local to each endpoint. Never compare clocks across JVMs.
"""
from collections import defaultdict
from hashlib import sha256
import re

REF = re.compile(r"ci://[a-f0-9]{32}\.(?:png|jpg|jpeg|jfif|bmp|gif|ico|webp)(?![\w./?#])")
LOCAL = re.compile(r"\bfile:|ci-draft:|(?<!\w)[a-z]:[\\/]|\\\\|(?:^|[=,\s])/(?!/|chatimage\b)", re.I)
REUSE = 4
DIRECTIONAL_LIMITS = 16


def _require(ok, reason):
    if not ok:
        raise ValueError(reason)


def _one(rows, kind):
    events = [row for row in rows if row["type"] == kind]
    _require(len(events) == 1, f"Expected exactly one {kind}, got {len(events)}")
    return events[0]


def _trace(events, upload):
    _require(events, "No endpoint events")
    first = events[0]
    endpoint = first["endpoint"]
    _require(endpoint and first["case_id"] and type(first["generation"]) is int and first["generation"] > 0,
             "Missing endpoint, case or connection generation")
    groups = defaultdict(list)
    seq, clock = -1, -1
    frames = {"PUT", "ACCEPT", "STORED"} if upload else {"GET", "META", "RECEIVED"}
    frames.update(("DATA", "ACK", "FIN", "NACK"))
    actions = {"CHAT_SENT", "SUGGEST"} if upload else {"CHAT_RECEIVED", "HOVER", "CONFIRM", "CACHE"}
    case = next((r["case_id"] for r in events if r["type"] not in ("HELLO", "WELCOME")), None)
    for row in events:
        kind = row["type"]
        # The N01 handshake belongs to the connection, not each individual attachment.
        expected_case = first["case_id"] if kind in ("HELLO", "WELCOME") else case
        _require(row["case_id"] == expected_case and all(row[k] == first[k] for k in ("endpoint", "generation")),
                 "Mixed endpoints, cases or connection generations")
        _require(type(row["seq"]) is int and row["seq"] > seq
                 and type(row["monotonic_ns"]) is int and row["monotonic_ns"] >= clock,
                 f"{endpoint} events not in local order")
        seq, clock = row["seq"], row["monotonic_ns"]
        if kind in frames:
            key = row["transfer_id"]
            _require(re.fullmatch("[0-9a-f]{32}", key) and int(key, 16), "Missing full transfer ID")
            groups[key].append(row)
        elif kind in ("CHAT_SENT", "CHAT_RECEIVED", "SUGGEST"):
            _require(kind in actions and not LOCAL.search(row["message"]), "Local URI or invalid chat event")
        elif kind not in ("HELLO", "WELCOME"):
            _require(kind in actions, f"{endpoint} unexpected event {kind}")
    hello = _one(events, "HELLO")
    welcome = _one(events, "WELCOME")
    _require(hello["seq"] < welcome["seq"] and all(g[0]["seq"] > welcome["seq"] for g in groups.values()),
             "Transfer before handshake")
    _require(not welcome["features"] & ~(7 | DIRECTIONAL_LIMITS) and not welcome["features"] & ~hello["features"],
             "Unnegotiated features")
    separate = welcome["features"] & DIRECTIONAL_LIMITS
    _require(4096 <= welcome["max_chunk"] <= hello["max_chunk"] <= 24576
             and 0 < hello["max_file"] <= 16 << 20 and 0 < welcome["max_file"] <= 16 << 20
             and (separate or welcome["max_file"] <= hello["max_file"]), "Invalid negotiated limits")
    if separate and not upload:
        welcome = dict(welcome, max_file=hello["max_file"])
    return list(groups.values()), welcome


def _file(row, source):
    _require(row["size"] == len(source) and row["sha256"] == sha256(source).hexdigest(),
             f"{row['type']} original length or SHA-256 mismatch")


def verify_piece(row, welcome, source, chunk):
    """Validate a DATA slice independently, including before an intentional disconnect."""
    index = row["index"]
    _require(type(index) is int and 0 <= index * chunk < len(source), "Invalid DATA index")
    raw = source[index * chunk:(index + 1) * chunk]
    _require(row["raw_len"] == len(raw) and row["sha256"] == sha256(raw).hexdigest(),
             "Incorrect DATA length or content")
    codec = row["codec"]
    _require((codec == 0 and row["wire_len"] == len(raw))
             or (codec in (1, 2) and welcome["features"] & codec and 0 < row["wire_len"] < len(raw)),
             "Unnegotiated codec or invalid wire length")


def _terminal(rows, kind, replay):
    terminals = [r for r in rows if r["type"] == kind]
    if not replay:
        return _one(rows, kind)
    _require(1 <= len(terminals) <= 3, f"{kind} replay limit")
    for number, current in enumerate(terminals[1:], 2):
        _require(sum(r["type"] == "FIN" and r["seq"] < current["seq"] for r in rows) >= number,
                 f"{kind} replay without repeated FIN")
        for field in ("ref", "size", "sha256", "ttl_seconds"):
            _require(terminals[0].get(field) == current.get(field), f"{kind} replay changed result")
    return terminals[0]


def _transfer(rows, welcome, ref, source, upload, replay):
    begin = _one(rows, "PUT" if upload else "GET")
    meta = _one(rows, "ACCEPT" if upload else "META")
    done = _terminal(rows, "STORED" if upload else "RECEIVED", replay)
    _require(rows[0] == begin and begin["seq"] < meta["seq"] < done["seq"], "Invalid transfer order")
    _require(all(r.get("ref", ref) == ref for r in rows), "Wrong attachment reference")
    if upload:
        _file(begin, source)
        _file(done, source)
        _require(done["ref"] == ref, "Wrong STORED reference")
    else:
        _require(begin["ref"] == meta["ref"] == ref, "Wrong GET/META reference")
        _file(meta, source)
    chunk = meta["chunk_size"]
    _require(type(chunk) is int and 4096 <= chunk <= welcome["max_chunk"] <= 24576 and meta["start"] == 0,
             "Invalid chunk size or start")
    _require(0 < len(source) <= welcome["max_file"] <= 16 << 20, "Invalid file length")
    count = (len(source) + chunk - 1) // chunk
    pieces = set()
    duplicates = 0
    finishes = []
    last_chunk = 0
    ack = -1
    for row in rows:
        kind = row["type"]
        if kind == "FIN":
            finishes.append(row["seq"])
        elif kind == "ACK":
            _require(meta["seq"] < row["seq"] < done["seq"] and 0 <= row["next"] <= count
                     and ack <= row["next"] and all(i in pieces for i in range(max(0, ack), row["next"])),
                     "Invalid ACK progress")
            ack = row["next"]
        elif kind == "DATA":
            index = row["index"]
            _require(meta["seq"] < row["seq"] < done["seq"] and type(index) is int and 0 <= index < count,
                     "DATA index or order")
            _require(upload or ack >= 0, "Download before ACK(0)")
            last_chunk = row["seq"]
            verify_piece(row, welcome, source, chunk)
            duplicates += index in pieces
            pieces.add(index)
    _require(len(pieces) == count, "Missing DATA")
    _require(1 <= len(finishes) <= (3 if replay else 1) and last_chunk < finishes[0] < done["seq"],
             "Missing or unexpected FIN before terminal")
    return dict(chunks=count, duplicates=duplicates, terminal_seq=done["seq"])


def verify_events(sender, receiver, sources, recovered, *, confirm=False, multi=(), replay=False):
    """Return one record per attachment, or raise ValueError at the first failed assertion.

    sources are bytes in chat order. recovered maps each full ref to the actual
    cached bytes. multi lists zero-based attachment positions requiring multiple
    chunks on both legs. replay permits bounded, identical replies to repeated FIN.
    """
    try:
        uploads, up = _trace(sender, True)
        downloads, down = _trace(receiver, False)
        _require(up["endpoint"] != down["endpoint"], "Same endpoint")
        sent = _one(sender, "CHAT_SENT")
        incoming = _one(receiver, "CHAT_RECEIVED")
        _require(sent["case_id"] and sent["case_id"] == incoming["case_id"], "Different chat cases")
        refs = REF.findall(sent["message"])
        _require(refs and refs == REF.findall(incoming["message"])
                 and len(refs) == sent["message"].count("ci://") == incoming["message"].count("ci://"),
                 "Missing or mismatched full chat references")
        _require(len(refs) == len(set(refs)) == len(sources) == len(uploads) == len(downloads)
                 and set(recovered) == set(refs) and set(multi) <= set(range(len(refs))),
                 "Missing or repeated publication, download or file")
        _require(not replay or any(sum(r["type"] in ("STORED", "RECEIVED") for r in group) > 1
                                   for group in uploads + downloads),
                 "No terminal replay observed")
        result = []
        for i, (ref, source) in enumerate(zip(refs, sources)):
            _require(source and sha256(source).digest() == sha256(recovered[ref]).digest()
                     and len(source) == len(recovered[ref]), "Recovered file differs from source")
            # Concurrent uploads can complete in either order.
            publish = [g for g in uploads if _terminal(g, "STORED", replay)["ref"] == ref]
            fetch = [g for g in downloads if _one(g, "GET")["ref"] == ref]
            _require(len(publish) == len(fetch) == 1, "Unmatched full reference")
            upload = _transfer(publish[0], up, ref, source, True, replay)
            _require(upload["terminal_seq"] < sent["seq"], "Chat before all STORED")
            requested = _one(fetch[0], "GET")["seq"]
            hover = next((r for r in receiver if r["type"] == "HOVER" and r["ref"] == ref), None)
            _require(hover and incoming["seq"] < hover["seq"] < requested, "GET before chat or hover")
            if confirm:
                _require(any(r["type"] == "CONFIRM" and r["ref"] == ref and hover["seq"] < r["seq"] < requested
                             for r in receiver), "GET before confirmation")
            download = _transfer(fetch[0], down, ref, source, False, replay)
            _require(i not in multi or min(upload["chunks"], download["chunks"]) >= 2,
                     "Expected multiple chunks in both directions")
            result.append(dict(size=len(source), sha256=sha256(source).hexdigest(), upload=upload, download=download))
        return result
    except (KeyError, TypeError, IndexError) as exc:
        raise ValueError(f"Incomplete V2 event or file evidence ({exc})") from exc


def verify_reuse(sender, source):
    """Two explicit submissions on one connection. Only the second may skip DATA."""
    try:
        groups, welcome = _trace(sender, True)
        messages = [r for r in sender if r["type"] == "CHAT_SENT"]
        _require(welcome["features"] & REUSE and len(groups) == len(messages) == 2, "Reuse not negotiated")
        initial, reused = groups
        first, second = (_one(g, "STORED") for g in groups)
        _transfer(initial, welcome, first["ref"], source, True, False)
        _require([r["type"] for r in reused] == ["PUT", "STORED"], "Expected zero-data reuse")
        _file(reused[0], source)
        _file(second, source)
        _require(first["ref"] != second["ref"] and first["ref"].split(".")[-1] == second["ref"].split(".")[-1],
                 "Reuse must issue a new reference with the same extension")
        _require(first["seq"] < messages[0]["seq"] < reused[0]["seq"] < second["seq"] < messages[1]["seq"]
                 and all(REF.findall(m["message"]) == [r["ref"]] for m, r in zip(messages, (first, second))),
                 "Invalid publication order or reused chat reference")
        return True
    except (KeyError, TypeError, IndexError) as exc:
        raise ValueError(f"Incomplete reuse evidence ({exc})") from exc
