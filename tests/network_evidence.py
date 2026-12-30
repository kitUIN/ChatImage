"""Offline N01–N06 and R01 evidence checker. See network_evidence.md for the capture contract."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re

from v2_events import REF, verify_events, verify_piece

ASSETS = ("chart.png", "loop.gif", "chunks.gif")
# A single transmission provides distinct submission, download and preview checks.
STEPS = [("N02", "A", "B", asset) for asset in ASSETS] + [
         ("N05", "B", "A", asset) for asset in ASSETS] + [("N06", "A", "B", "chunks.gif")]
CLIENTS = ("A", "B")
ROLES = (*CLIENTS, "server")
COMMON = {"endpoint", "session_id", "case_id", "step", "type", "seq", "generation", "monotonic_ns"}


def steps_for(through):
    if through == "R01":
        return [("R01", "A", "B", "chunks.gif")] * 2
    return STEPS[:{"N01": 0, "N02": 3, "N03": 3, "N04": 3, "N05": 6, "N06": 7}[through]]


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def one(rows, kind):
    matches = [r for r in rows if r["type"] == kind]
    require(len(matches) == 1, f"Expected one {kind}, found {len(matches)}")
    return matches[0]


def timeline(folder, session, role, reconnect):
    lines = (folder / "events" / (role + ".jsonl")).read_text(encoding="utf-8").splitlines()
    rows = [json.loads(line) for line in lines]
    require(rows, f"Missing {role} events")
    previous = -1
    seen = set()
    generation = rows[0].get("generation")
    for seq, row in enumerate(rows, 1):
        require(row["endpoint"] == role and row["session_id"] == session["session_id"]
                and type(row["seq"]) is int and row["seq"] == seq
                and type(row["monotonic_ns"]) is int and row["monotonic_ns"] >= previous,
                f"{role} wrong attempt, ordering or missing event at {seq}")
        previous = row["monotonic_ns"]
        if role == "coordinator":
            require(set(row) <= COMMON | {"observed"}
                    and all(k in ROLES and type(v) is int for k, v in row.get("observed", {}).items()),
                    "Coordinator may only relay signals and event numbers")
        if role in CLIENTS:
            if reconnect and role == "A" and row["step"] and row["type"] == "JOINED":
                generation += 1
            require(row["generation"] == generation, f"{role} unexpected connection change")
            if row["type"] in ("PUT", "GET"):
                require(row["transfer_id"] not in seen, f"{role} transfer ID reused")
                seen.add(row["transfer_id"])
    return rows


def reconnect_barriers(step, controls, up, server, original, session, handshake, seen, breakpoint=None):
    """Validate the interrupted submission and return the new connection's successful attempt."""
    require([e["type"] for e in controls[:2]] == ["INTERRUPT", "RESUME"], "Missing interruption signals")
    begin, resume, send = controls[:3]
    left = one(up, "DISCONNECTED")
    cut = up.index(left)
    require(cut > 3 and [e["type"] for e in up[:3]] == ["INTERRUPT_BEGIN", "PUT", "ACCEPT"]
            and up[0]["barrier"] == begin["seq"], "Missing old transfer")
    put, accept = up[1:3]
    transfer_id = put["transfer_id"]
    digest = sha256(original).hexdigest()
    chunk = accept["chunk_size"]
    require(re.fullmatch("[0-9a-f]{32}", transfer_id) and int(transfer_id, 16)
            and put["size"] == len(original) <= handshake[1]["max_file"] and put["sha256"] == digest
            and not handshake[1]["features"] & ~handshake[0]["features"]
            and handshake[1]["max_chunk"] <= handshake[0]["max_chunk"] <= 24576
            and 4096 <= chunk <= handshake[1]["max_chunk"] and accept["start"] == 0
            and digest not in seen["sha256"], "Invalid interrupted source or negotiation")
    seen["sha256"].add(digest)
    count = (len(original) + chunk - 1) // chunk
    transmitted = 0
    for frame in up[2:cut + 1]:
        require(frame["transfer_id"] == transfer_id, "Mixed interrupted transfers")
        if frame["type"] == "DATA":
            require(frame["index"] == transmitted, "Skipped or duplicate interrupted slice")
            verify_piece(frame, handshake[1], original, chunk)
            transmitted += 1
        elif frame["type"] == "ACK":
            require(0 <= frame["next"] <= transmitted, "Early progress in interrupted transfer")
        elif frame["type"] == "FIN":
            require(step == 2 and transmitted == count, "Premature FIN")
        else:
            require(frame in (accept, left), "Old callback, submission or unexpected frame")
    if session.get("interception") == "client":
        # A client-side Netty cut is not a server event. The independent server
        # witnesses the logout and subsequent return via two console list responses.
        require([e["type"] for e in server] == ["OFFLINE", "ONLINE"]
                and breakpoint and breakpoint["type"] == ("UPLOAD_CUT" if step == 1 else "STORED_HELD"),
                "Missing client fault breakpoint")
        terminal = breakpoint
        offline, online = server
    else:
        require([e["type"] for e in server] == [
            "ABORTED" if step == 1 else "STORED_HELD", "OFFLINE", "ONLINE"], "Missing fault breakpoint")
        terminal, offline, online = server
        require(terminal["chat_visible"] is False and (step != 1 or terminal["published"] is False),
                "Old attachment became visible")
    require(terminal["transfer_id"] == transfer_id and terminal["barrier"] == begin["seq"],
            "Unexpected interrupted transfer")
    if step == 1:
        require(0 < transmitted < count, "Missed mid-upload interruption")
    else:
        require(transmitted == count and one(up[:cut], "FIN") and REF.fullmatch(terminal["ref"])
                and terminal["sha256"] == digest and terminal["ttl_seconds"] > 0,
                "Missing held confirmation or retention evidence")
        seen["ref"].add(terminal["ref"])
    players, world = session["players"], session["world"]
    require(offline["player"] == players["A"] and offline["players"] == [players["B"]]
            and offline["world"] == world and resume["observed"] == {"A": left["seq"], "server": offline["seq"]},
            "Reconnect before disconnection")
    joined, hello, welcome, drained = up[cut + 1:cut + 5]
    require([r["type"] for r in (joined, hello, welcome, drained)] == ["JOINED", "HELLO", "WELCOME", "DRAINED"]
            and joined["barrier"] == online["barrier"] == resume["seq"] and joined["player"] == players["A"]
            and joined["world"] == online["world"] == world and sorted(online["players"]) == sorted(players.values())
            and drained["transfer_id"] == transfer_id and drained["draft_unchanged"] is True
            and send["observed"] == {"A": drained["seq"], "server": online["seq"]}, "Reconnect not ready")
    return controls[2:], up[cut + 5:], [hello, welcome]


def verify_network(folder, *, expected=None, reconnect=False, through=None):
    """Return observations only. The caller must authenticate the evidence and bind the expected plan."""
    folder = Path(folder).resolve()
    stage = "session"
    try:
        from frames import captures, verify_media

        require(folder.is_dir() and all(p.resolve() == p for p in folder.rglob("*")), "Unsafe evidence path")
        session = json.loads((folder / "session.json").read_text(encoding="utf-8"))
        for key in ("plan_id", "task_id", "session_id", "lease_id", "runtime_mc", "world"):
            require(isinstance(session[key], str) and session[key].strip(), f"Missing {key}")
        require(type(session["attempt"]) is int and session["attempt"] > 0
                and re.fullmatch("[0-9a-f]{64}", session["jar_sha256"]), "Bad attempt or JAR digest")
        for key, value in (expected or {}).items():
            require(session[key] == value, f"Unexpected {key}")
        players, nodes = session["players"], session["roles"]
        require(set(players) == set(CLIENTS) and len(set(players.values())) == 2
                and all(re.fullmatch("[0-9a-f]{32}", p) and int(p, 16) for p in players.values()),
                "Expected two different player identities")
        require(set(nodes) == set(ROLES) and all(isinstance(n, str) and n.strip() for n in nodes.values())
                and nodes["A"] == nodes["server"], "Wrong role assignment")
        split = session["placement"] == "split"
        require(session["placement"] in ("local", "split") and split == (nodes["A"] != nodes["B"])
                and session["connection"] == ("tunnel" if split else "loopback"), "Wrong placement")
        through = through or ("R01" if reconnect else "N06")
        require(through in (("R01",) if reconnect else ("N01", "N02", "N03", "N04", "N05", "N06")),
                "Unsupported final case")
        steps = steps_for(through)
        records = {r: timeline(folder, session, r, reconnect) for r in (*ROLES, "coordinator")}

        def block(role, step):
            return [r for r in records[role] if r["step"] == step]

        stage = "N01"
        world = session["world"]
        end = len(steps) + 1
        hello = {}
        for role, rows in records.items():
            order = [r["step"] for r in rows]
            required = set(range(end + 1))
            if role == "server" and not reconnect:
                required = {0, 7, end} if through == "N06" else {0, end}
            require(set(order) == required and order == sorted(order), f"{role} steps incomplete or out of order")
            for row in rows:
                step = row["step"]
                case = "N01" if step == 0 else "exit" if step == end else steps[step - 1][0]
                require(row["case_id"] == case, f"{role} wrong case for step {step}")
            if role == "coordinator":
                continue
            loaded = one(rows, "LOADED")
            require(loaded == rows[0] and loaded["lease_id"] == session["lease_id"]
                    and loaded["node"] == nodes[role] and loaded["jar_sha256"] == session["jar_sha256"]
                    and loaded["runtime_mc"] == session["runtime_mc"], f"{role} load identity mismatch")
            start = block(role, 0)
            if role == "server":
                require([r["type"] for r in start] == ["LOADED", "READY", "ONLINE"]
                        and start[1]["world"] == start[2]["world"] == world
                        and sorted(start[2]["players"]) == sorted(players.values()),
                        "Server did not observe both players in the same world")
                continue
            other = "B" if role == "A" else "A"
            require(len(start) == 6 and start[1]["type"] == "JOINED"
                    and start[1]["world"] == world and start[1]["player"] == players[role],
                    f"{role} player or world mismatch")
            hello[role] = [one(start, kind) for kind in ("HELLO", "WELCOME")]
            sent, received = one(start, "TEXT_SENT"), one(start, "TEXT_RECEIVED")
            require(hello[role][0]["seq"] < hello[role][1]["seq"] < min(sent["seq"], received["seq"])
                    and sent["message"] == f"ci-{session['session_id']}-{role}"
                    and received["message"] == f"ci-{session['session_id']}-{other}"
                    and received["from"] == players[other], f"{role} handshake or plain chat mismatch")
        ready = block("coordinator", 0)
        require(len(ready) == 1 and ready[0]["type"] == "READY"
                and ready[0]["observed"] == {role: block(role, 0)[-1]["seq"] for role in ROLES},
                "Missing login barrier")

        seen = {k: set() for k in ("ref", "marker", "sha256")}
        checks = []
        for step, (case, sender, receiver, asset) in enumerate(steps, 1):
            stage = f"{case} {asset} {sender}→{receiver}"
            controls = block("coordinator", step)
            up, down = block(sender, step), block(receiver, step)
            manifest_dir = folder / "sources" / sender / str(step)
            if reconnect:
                fault = (json.loads((manifest_dir / "breakpoint.json").read_bytes())
                         if session.get("interception") == "client" else None)
                controls, up, hello[sender] = reconnect_barriers(
                    step, controls, up, block("server", step), (manifest_dir / "interrupted.bin").read_bytes(),
                    session, hello[sender], seen, fault)
            require([e["type"] for e in controls] == ["SEND", "MOVE", "OPEN", "DONE"], "Missing step barrier")
            send, move, opened, done = controls
            require(up[0]["type"] == "BEGIN" and up[0]["barrier"] == send["seq"], "Unscheduled submission")
            submitted, incoming = one(up, "CHAT_SENT"), one(down, "CHAT_RECEIVED")
            require(down[0] == incoming and incoming["from"] == players[sender]
                    and move["observed"] == {sender: submitted["seq"], receiver: incoming["seq"]},
                    "Source release before chat receipt or wrong sender")
            refs = REF.findall(incoming["message"])
            require(len(refs) == 1 and refs[0].endswith("." + asset.split(".")[-1]), "Expected one full reference")
            ref = refs[0]
            moved = one(up, "SOURCE_MOVED")
            require(moved["seq"] > submitted["seq"] and moved["barrier"] == move["seq"]
                    and moved["original_missing"] is True, "Source not relocated after receipt")
            observed = {sender: moved["seq"]}
            if case == "N06":
                left = one(up, "LEFT")
                offline = block("server", step)
                require(left["barrier"] == move["seq"] and submitted["seq"] < left["seq"]
                        and len(offline) == 1 and offline[0]["type"] == "OFFLINE"
                        and offline[0]["barrier"] == move["seq"] and offline[0]["player"] == players[sender]
                        and offline[0]["players"] == [players[receiver]] and offline[0]["world"] == world,
                        "Missing server-confirmed sender departure")
                observed["server"] = offline[0]["seq"]
            else:
                require(not any(r["type"] == "LEFT" for r in up), "Unexpected sender departure")
            require(opened["observed"] == observed and down[1]["type"] == "PERMITTED"
                    and set(down[1]) <= COMMON | {"barrier"}
                    and down[1]["barrier"] == opened["seq"], "First hover before release barrier")
            ready = one(down, "PREVIEW_DONE")
            require(down[-1] == ready and ready["ref"] == ref
                    and done["observed"] == {receiver: ready["seq"]}, "Missing preview completion barrier")
            manifest = json.loads((manifest_dir / "fixtures.json").read_text(encoding="utf-8"))
            require(manifest["seed"] == session["seeds"][sender] and manifest["role"] == sender
                    and manifest["case_id"] == case and manifest["message"] == step,
                    "Wrong source role, case or sequence")
            spec = manifest["files"][asset]
            original = (manifest_dir / "source.bin").read_bytes()
            cached = (folder / "cache" / receiver / f"{step}.bin").read_bytes()
            cache = one(down, "CACHE")
            require(cache["ref"] == ref and moved["sha256"] == sha256(original).hexdigest()
                    and cache["sha256"] == sha256(cached).hexdigest(), "Wrong file evidence")
            for key, value in (("ref", ref), ("marker", spec["marker"]), ("sha256", moved["sha256"])):
                require(value not in seen[key], f"Repeated {key} for fresh publication")
                seen[key].add(value)
            wire_up = [r for r in up[1:] if r["type"] not in ("SOURCE_MOVED", "LEFT")]
            wire_down = [incoming, *down[2:-1]]
            transfer = verify_events(hello[sender] + wire_up, hello[receiver] + wire_down,
                                     [original], {ref: cached}, multi=[0] if asset == "chunks.gif" else [])[0]
            frames = folder / "frames" / receiver / str(step)
            report = verify_media(frames, assets=(asset,), manifest=manifest, sources={asset: original})
            require(report["passed"], "Frame or playback check failed")
            rows = list(captures(frames).values())
            hover = next(r for r in down if r["type"] == "HOVER")
            require(rows[0]["hit_ns"] == hover["monotonic_ns"] and hover["ref"] == ref
                    and one(down, "FIN")["seq"] < cache["seq"] < ready["seq"]
                    and rows[0]["time_ns"] >= one(down, "FIN")["monotonic_ns"]
                    and rows[-1]["time_ns"] <= ready["monotonic_ns"], "Capture outside hover interval")
            checks.append(dict(step=step, cases=["N02", "N03", "N04"] if case == "N02" else [case],
                               sender=sender, receiver=receiver, asset=asset,
                               transfer=transfer, preview=report["assets"][asset]))

        stage = "exit"
        stop = block("coordinator", end)
        require([r["type"] for r in stop] == ["STOP_CLIENTS", "STOP_SERVER"], "Missing stop barriers")
        for role in ROLES:
            exits = block(role, end)
            require(len(exits) == 1 and exits[0]["type"] == "EXIT" and type(exits[0]["exit_code"]) is int
                    and exits[0]["exit_code"] == 0
                    and exits[0]["released"] is True and exits[0]["barrier"] == stop[int(role == "server")]["seq"],
                    f"{role} early exit or cleanup failed")
        require(stop[1]["observed"] == {c: records[c][-1]["seq"] for c in CLIENTS}, "Server stopped before clients")
        return dict(evidence_complete=True, session_id=session["session_id"], placement=session["placement"],
                    cases=["R01"] if reconnect else [f"N{i:02}" for i in range(1, int(through[1:])+1)],
                    transmissions=checks)
    except (ValueError, KeyError, TypeError, IndexError, OSError, AttributeError, StopIteration) as exc:
        raise ValueError(f"{stage}: {exc}") from exc


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--reconnect", action="store_true", help="Check a separate R01 session")
    mode.add_argument("--through", choices=[f"N{i:02}" for i in range(1, 7)])
    args = parser.parse_args()
    try:
        print(json.dumps(verify_network(args.folder, reconnect=args.reconnect, through=args.through)))
    except ValueError as failure:
        parser.error(str(failure))
