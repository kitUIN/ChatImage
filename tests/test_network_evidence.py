"""Synthetic negative controls only. No Minecraft run or release verdict is produced."""
from copy import deepcopy
import csv
from importlib.util import find_spec
import json
from pathlib import Path
import tempfile
import unittest

from network_evidence import ROLES, STEPS, verify_network
from test_v2_events import session, trace


def fake_captures(folder, source, name, hit):
    from PIL import Image
    from fixtures import ASSETS
    folder.mkdir(parents=True)
    count = ASSETS[name]
    prefix = {"chart.png": "", "loop.gif": "gif-", "chunks.gif": "chunks-"}[name]
    names = ["chart"] if count == 1 else [f"{prefix}{i:03d}" for i in range(2 * count + 6)]
    now = hit
    with Image.open(source) as asset, (folder / "frames.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        for i, frame in enumerate([*names, prefix + "away", prefix + "return"]):
            now += 300_000_000
            if frame.endswith("return"):
                hit = now - 1
            away = frame.endswith("away")
            writer.writerow([frame, now, hit, 260, 140, 1, 5, 5, *asset.size, 260, 140,
                             0 if away else 10, 0 if away else 20])
            asset.seek(i % count)
            region = asset.convert("RGBA")
            if 0 < i < len(names):
                output = region
            else:
                output = Image.new("RGB", (260, 140), (19, 3, 16))
                if not away:
                    output.paste(region, (5, 5), region)
            output.save(folder / (frame + ".png"))
    return now


def fake_session(folder, reconnect=False):
    from fixtures import generate, make_gif
    players = dict(A="1" * 32, B="2" * 32)
    nodes = dict(A="host", B="win-01", server="host")
    manifest = dict(plan_id="test-only", task_id="test", lease_id="test", session_id="fixture",
                    attempt=1, runtime_mc="1.20.1", jar_sha256="a" * 64, world="unique",
                    roles=nodes, players=players, seeds={"A": "test", "B": "test"},
                    placement="split", connection="tunnel")
    (folder / "session.json").write_text(json.dumps(manifest), encoding="utf-8")
    rows = {role: [] for role in (*ROLES, "coordinator")}
    clocks = {role: i * 10**15 for i, role in enumerate(rows)}
    generations = dict.fromkeys(rows, 1)
    step, case = 0, "N01"

    def add(role, type, **fields):
        seq = len(rows[role]) + 1
        clocks[role] += 1_000_000
        rows[role].append(dict(endpoint=role, session_id="fixture", case_id=case, step=step, type=type, seq=seq,
                               generation=generations[role], monotonic_ns=clocks[role], **fields))
        return seq

    for role in ROLES:
        add(role, "LOADED", lease_id="test", node=nodes[role], jar_sha256="a" * 64, runtime_mc="1.20.1")
    add("server", "READY", world="unique")
    add("server", "ONLINE", world="unique", players=list(players.values()))
    for role, other in (("A", "B"), ("B", "A")):
        add(role, "JOINED", world="unique", player=players[role])
        for row in session():
            add(role, **row)
        add(role, "TEXT_SENT", message="ci-fixture-" + role)
        add(role, "TEXT_RECEIVED", message="ci-fixture-" + other, **{"from": players[other]})
        (folder / "cache" / role).mkdir(parents=True)
    add("coordinator", "READY", observed={role: len(rows[role]) for role in ROLES})
    steps = [("R01", "A", "B", "chunks.gif")] * 2 if reconnect else STEPS
    for step, (case, sender, receiver, asset) in enumerate(steps, 1):
        source = folder / "sources" / sender / str(step)
        source.mkdir(parents=True)
        inputs = generate(source, "fake", seed="test", role=sender, case_id=case, message=step)
        inputs[asset].rename(source / "source.bin")
        original = (source / "source.bin").read_bytes()
        digest = json.loads((source / "fixtures.json").read_text())["files"][asset]["sha256"]
        (folder / "cache" / receiver / f"{step}.bin").write_bytes(original)
        ref = f"ci://{step:032x}." + asset.split(".")[-1]
        send_args = {}
        if reconnect:
            action = add("coordinator", "INTERRUPT")
            add("A", "INTERRUPT_BEGIN", barrier=action)
            key = f"{20+step:032x}"
            make_gif(source / "interrupted.gif", True, f"{step:08x}")
            (source / "interrupted.gif").rename(source / "interrupted.bin")
            old = (source / "interrupted.bin").read_bytes()
            attempted = trace(old, ref, True, key, 24576)
            for row in (attempted[:3] if step == 1 else attempted[:-1]):
                add("A", **row)
            left = add("A", "DISCONNECTED", transfer_id=key)
            state = dict(published=False) if step == 1 else dict(
                ref="ci://" + "f" * 32 + ".gif", ttl_seconds=86400, sha256=attempted[0]["sha256"])
            add("server", "ABORTED" if step == 1 else "STORED_HELD", transfer_id=key,
                barrier=action, chat_visible=False, **state)
            offline = add("server", "OFFLINE", player=players["A"], players=[players["B"]], world="unique")
            resume = add("coordinator", "RESUME", observed={"A": left, "server": offline})
            generations["A"] += 1
            add("A", "JOINED", player=players["A"], world="unique", barrier=resume)
            for row in session():
                add("A", **row)
            drained = add("A", "DRAINED", transfer_id=key, draft_unchanged=True)
            online = add("server", "ONLINE", players=list(players.values()), world="unique", barrier=resume)
            send_args = dict(observed={"A": drained, "server": online})
        add(sender, "BEGIN", barrier=add("coordinator", "SEND", **send_args))
        for row in trace(original, ref, True, f"{step:032x}", 24576):
            add(sender, **row)
        sent = add(sender, "CHAT_SENT", message=ref)
        recv = add(receiver, "CHAT_RECEIVED", message=ref, **{"from": players[sender]})
        move = add("coordinator", "MOVE", observed={sender: sent, receiver: recv})
        moved = add(sender, "SOURCE_MOVED", barrier=move, sha256=digest, original_missing=True)
        observed = {sender: moved}
        if case == "N06":
            add(sender, "LEFT", barrier=move)
            observed["server"] = add("server", "OFFLINE", barrier=move, world="unique",
                                     player=players[sender], players=[players[receiver]])
        add(receiver, "PERMITTED", barrier=add("coordinator", "OPEN", observed=observed))
        add(receiver, "HOVER", ref=ref)
        hit = clocks[receiver]
        for row in trace(original, ref, False, f"{step+10:032x}", 12288):
            add(receiver, **row)
        add(receiver, "CACHE", ref=ref, sha256=digest)
        frames = folder / "frames" / receiver / str(step)
        clocks[receiver] = fake_captures(frames, source / "source.bin", asset, hit)
        complete = add(receiver, "PREVIEW_DONE", ref=ref)
        add("coordinator", "DONE", observed={receiver: complete})
    step, case = len(steps) + 1, "exit"
    stop = add("coordinator", "STOP_CLIENTS")
    exited = {r: add(r, "EXIT", barrier=stop, exit_code=0, released=True) for r in players}
    add("server", "EXIT", barrier=add("coordinator", "STOP_SERVER", observed=exited), exit_code=0, released=True)
    return rows


@unittest.skipUnless(find_spec("PIL"), "Install Pillow to check frame evidence")
class NetworkEvidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.root = Path(tmp.name)
        (cls.root / "events").mkdir()
        cls.events = fake_session(cls.root)

    def write(self, rows):
        for role, events in rows.items():
            data = "".join(json.dumps(e) + "\n" for e in events)
            (self.root / "events" / (role + ".jsonl")).write_text(data, encoding="utf-8")

    def test_complete_synthetic_trace_and_required_placement(self):
        self.write(self.events)
        report = verify_network(self.root, expected=dict(placement="split", attempt=1))
        self.assertEqual(report["cases"], [f"N{i:02}" for i in range(1, 7)])
        self.assertEqual(len(report["transmissions"]), 7)
        with self.assertRaisesRegex(ValueError, "attempt"):
            verify_network(self.root, expected=dict(attempt=2))
        with self.assertRaisesRegex(ValueError, "placement"):
            verify_network(self.root, expected=dict(placement="local"))

    def test_partial_session_requires_explicit_scope(self):
        rows = deepcopy(self.events)
        for role, entries in rows.items():
            rows[role] = [r for r in entries if r["step"] == 0 or r["case_id"] == "exit"]
            for n, row in enumerate(rows[role], 1):
                row["seq"] = n
                if row["case_id"] == "exit":
                    row["step"] = 1
                    if role == "coordinator" and row["type"] == "STOP_SERVER":
                        row["observed"] = {"A": 7, "B": 7}
                    elif role != "coordinator":
                        row["barrier"] = 3 if role == "server" else 2
        self.write(rows)
        self.assertEqual(verify_network(self.root, through="N01")["cases"], ["N01"])
        with self.assertRaises(ValueError):
            verify_network(self.root)

    def test_real_client_interceptions_require_independent_breakpoint_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "events").mkdir()
            traces = fake_session(root, reconnect=True)
            path = root / "session.json"
            session = json.loads(path.read_text())
            session["interception"] = "client"
            path.write_text(json.dumps(session))
            server = traces["server"]
            for step in (1, 2):
                cut = next(r for r in server if r["step"] == step)
                server.remove(cut)
                if step == 1:
                    cut["type"] = "UPLOAD_CUT"
                (root / "sources" / "A" / str(step) / "breakpoint.json").write_text(json.dumps(cut))
                for item in traces["coordinator"]:
                    if item["step"] == step and "server" in item.get("observed", {}):
                        item["observed"]["server"] -= step
            for seq, row in enumerate(server, 1):
                row["seq"] = seq
            for role, rows in traces.items():
                (root / "events" / f"{role}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
            self.assertEqual(verify_network(root, reconnect=True)["cases"], ["R01"])
            path = root / "sources/A/2/breakpoint.json"
            original = json.loads(path.read_text())
            for field, value in (("type", "UPLOAD_CUT"), ("barrier", 999), ("sha256", "f" * 64)):
                path.write_text(json.dumps({**original, field: value}))
                with self.subTest(field=field), self.assertRaises(ValueError):
                    verify_network(root, reconnect=True)

    def test_two_reconnect_breakpoints(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "events").mkdir()
            cases = fake_session(root, reconnect=True)
            for role, events in cases.items():
                path = root / "events" / (role + ".jsonl")
                path.write_text("".join(json.dumps(e) + "\n" for e in events), encoding="utf-8")
            self.assertEqual(verify_network(root, reconnect=True)["cases"], ["R01"])
            for step, kind, patch in ((1, "DISCONNECTED", dict(type="CHAT_SENT")),
                                      (2, "JOINED", dict(generation=2)),
                                      (2, "DRAINED", dict(draft_unchanged=False))):
                with self.subTest(step=step, kind=kind), self.assertRaises(ValueError):
                    rows = deepcopy(cases["A"])
                    next(r for r in rows if r["step"] == step and r["type"] == kind).update(patch)
                    (root / "events" / "A.jsonl").write_text(
                        "".join(json.dumps(e) + "\n" for e in rows), encoding="utf-8")
                    verify_network(root, reconnect=True)

    def test_missing_players_early_exit_and_broken_barriers(self):
        for role, step, kind, patch in (
                ("server", 0, "ONLINE", dict(players=["1" * 32])),
                ("B", 0, "LOADED", dict(node="host")),
                ("B", 0, "TEXT_RECEIVED", dict(message="other")),
                ("B", 1, "CHAT_RECEIVED", {"from": "2" * 32}),
                ("A", 1, "SOURCE_MOVED", dict(original_missing=False)),
                ("A", 2, "STORED", dict(generation=2)),
                ("A", 4, "HOVER", dict(type="EXIT", exit_code=0)),
                ("server", 7, "OFFLINE", dict(player="2" * 32)),
                ("coordinator", 7, "OPEN", dict(ref="ci://" + "a" * 32 + ".gif")),
                ("coordinator", 7, "OPEN", dict(observed={"A": 1})),
                ("B", 7, "PERMITTED", dict(barrier=0)),
                ("B", 8, "EXIT", dict(barrier=0)),
                ("server", 8, "EXIT", dict(released=False))):
            with self.subTest(role=role, step=step, kind=kind), self.assertRaises(ValueError):
                events = deepcopy(self.events)
                next(r for r in events[role] if r["step"] == step and r["type"] == kind).update(patch)
                self.write(events)
                verify_network(self.root)

    def test_missing_n06_frame_and_corrupt_cache(self):
        self.write(self.events)
        for file in ("frames/B/7/chunks-008.png", "cache/B/7.bin"):
            path = self.root / file
            original = path.read_bytes()
            try:
                path.write_bytes(b"bad")
                with self.assertRaisesRegex(ValueError, "N06"):
                    verify_network(self.root)
            finally:
                path.write_bytes(original)
