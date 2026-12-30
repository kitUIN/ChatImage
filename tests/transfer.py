"""Correlate one V2 upload and download by short reference in fresh debug logs."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re

from v2_events import verify_events, verify_reuse

# V2 logs contain two different short transfer IDs and a shared short reference.
# A PUT does not yet have an attachment ID. Its STORED binds the two at commit.
EVENT = re.compile(
    r"\[V2 (?P<side>up|down) (?P<kind>GET|DATA|STORED|RECEIVED) "
    r"(?P<id>[a-f0-9]{8}) (?P<ref>[a-f0-9]{8}|-) (?P<idx>\d+)/(?P<count>\d+) (?P<size>\d+)\]\s*$"
)


def summarize(path, filename, side):
    prefix = filename[:8]
    events = []
    with path.open(encoding="utf-8", errors="replace") as stream:
        for number, line in enumerate(stream, 1):
            if "[CHAT]" in line:
                continue
            match = EVENT.search(line)
            if match and match["side"] == side:
                events.append((number, match))
    terminal = "STORED" if side == "up" else "RECEIVED"
    ids = {e["id"] for _, e in events if e["ref"] == prefix}
    relevant = [(n, e) for n, e in events if e["id"] in ids]
    totals = {int(e["count"]) for _, e in relevant if e["kind"] != "GET"}
    pieces = [(n, int(e["idx"])) for n, e in relevant if e["kind"] == "DATA"]
    parts = Counter(i for _, i in pieces)
    last = pieces[-1][0] if pieces else 0
    total = next(iter(totals)) if len(totals) == 1 else 0
    commits = [(n, e) for n, e in relevant if e["kind"] == terminal and e["ref"] == prefix]
    merges = [n for n, _ in commits]
    size = int(commits[0][1]["size"]) if len(commits) == 1 else 0
    requests = [n for n, e in relevant if e["kind"] == "GET"]
    # Upload DATA has no reference yet. Every download frame must have it.
    allowed = {"DATA", terminal} if side == "up" else {"GET", "DATA", terminal}
    ambiguous = (len(ids) > 1 or len(totals) > 1 or any(
        e["kind"] not in allowed or e["ref"] != ("-" if side == "up" and e["kind"] == "DATA" else prefix)
        for _, e in relevant))
    request_ok = (not requests if side == "up" else
                  len(requests) == 1 and bool(pieces) and requests[0] < pieces[0][0])
    complete = (not ambiguous and request_ok and 0 < total <= 4096 and set(parts) == set(range(total))
                and (size - 1) // 24576 < total <= 1 + (size - 1) // 4096
                and all(0 < int(e["size"]) <= min(size, 24576) for _, e in relevant if e["kind"] == "DATA"))
    key = {prefix} if len(ids) == 1 else set()
    return dict(total=total, unique=len(parts), duplicates=sum(parts.values()) - len(parts),
                complete=complete, last_chunk_line=last, ambiguous=ambiguous,
                merge_lines=merges, request_lines=requests, original_bytes=size,
                merged_once=(len(merges) == 1 and merges[0] > last > 0 and 0 < size <= 16 << 20
                             and int(commits[0][1]["idx"]) == total)), key


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("server", type=Path, help="Integrated host A or dedicated server log")
    parser.add_argument("receiver", type=Path, help="Independent client B log")
    parser.add_argument("filename", help="V2 attachment ID after ci:// including extension")
    parser.add_argument("--multi", action="store_true", help="Require at least two chunks")
    args = parser.parse_args()
    if not re.fullmatch(r"[a-f0-9]{32}\.(?:png|jpg|jpeg|jfif|bmp|gif|ico|webp)", args.filename):
        parser.error("Use the exact filename, without a path")
    if args.server.samefile(args.receiver):
        parser.error("Server and receiver must have separate logs")
    up, uploads = summarize(args.server, args.filename, "up")
    down, downloads = summarize(args.receiver, args.filename, "down")
    same_prefix = len(uploads) == 1 and uploads == downloads
    # Peers can negotiate different chunk sizes and codecs. Only original byte counts must match.
    ok = (same_prefix and up["original_bytes"] == down["original_bytes"]
          and up["complete"] and down["complete"] and up["merged_once"] and down["merged_once"]
          and min(up["total"], down["total"]) >= (2 if args.multi else 1))
    print(json.dumps({"server": up, "receiver": down, "same_reference_prefix": same_prefix,
                      "chunk_evidence": ok}, indent=2))
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()
