"""Game-free checks for session boundaries, resource budgets and concurrent reporting."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import tempfile
from threading import Barrier, Lock
import unittest
from unittest.mock import patch

import acceptance
import artifacts
import coordinator
import mc
import release_run
import report
import scheduling


NODE = dict(name="local", primary=True, os="Windows", arch="AMD64", java=[17], memory_mb=12288,
            disk_mb=24576, graphics=2, eula=True, identities=[], server_slots=1, build_slots=1)


def make_plan(mode, *extras):
    args = mc.parser().parse_args(["check", "--target", "forge-1.20", "--mc", "1.20.1", "--server", "forge",
                                   "--mode", mode, "--plan", *extras])
    entry = dict(file="fixture.jar", sha256=artifacts.digest(b"fixture"), build_mc="1.20.1",
                 constraints={"minecraft": "[1.20,1.20.1]", "loader": "[47,)"})
    with patch.object(acceptance.plan, "projects", return_value=["forge-1.20"]), \
            patch.object(artifacts, "load", return_value={"forge-1.20": entry}), \
            patch.object(acceptance, "runner_fingerprint", return_value="fixture"), \
            patch.object(scheduling, "local_capacity", return_value=NODE), \
            patch.object(release_run.client, "supports", return_value=True):
        return acceptance.make_plan(args, None)


class Modes(unittest.TestCase):
    def test_full_and_release_have_different_scopes_and_session_boundaries(self):
        full = make_plan("full")
        release = make_plan("release")
        self.assertNotEqual(full["plan_id"], release["plan_id"])
        client, server, network = full["frozen"]["tasks"]
        self.assertEqual(full["scope"]["cases"], 17)
        self.assertEqual(full["scope"]["runnable_sessions"], 7)
        self.assertIn("R02", full["scope"]["unimplemented"])
        self.assertEqual(client["sessions"], [["boot", "world", "chat", "commands"], ["media", "gif"],
                                              ["attachment"], ["history"]])
        self.assertEqual(server["sessions"], [["S01", "S02"]])
        self.assertEqual(network["sessions"], [[f"N{i:02}" for i in range(1, 7)], ["R01"]])
        self.assertEqual(release["scope"]["cases"], 38)
        self.assertIn("R02", release["frozen"]["tasks"][-1]["driver_gaps"])
        self.assertTrue(all(len(g) == 1 for g in release["frozen"]["tasks"][0]["sessions"]))
        self.assertFalse(release["scope"]["unimplemented"])

    def test_selection_still_honors_isolation(self):
        for mode, expected in (("fast", 1), ("full", 1), ("release", 2)):
            plan = make_plan(mode, "--scenario", "media", "gif")
            self.assertEqual(plan["scope"]["estimated_starts"], {"clients": expected})
            self.assertEqual(plan["scope"]["cases"], 2)
        with self.assertRaisesRegex(ValueError, "No matching runtime"):
            make_plan("full", "--server", "fabric", "--scenario", "boot", "N06")

    def test_vram_and_display_caps(self):
        for slots, free, limit in ((2, 3500, 3), (2, None, 4), (2, 512, 1), (0, 4096, 0)):
            with patch.object(scheduling.worker, "local_node", return_value=dict(NODE, graphics=slots,
                                                                                video_memory_mb=free)):
                self.assertEqual(scheduling.local_capacity(True, 5, 4)["graphics"], limit)

    def test_only_a_compatible_worker_may_run_the_windows_adapter(self):
        client = make_plan("full")["frozen"]["tasks"][0]
        nodes = [dict(NODE, os="Linux"), dict(NODE, name="win-01", primary=False)]
        client["eligible_nodes"] = [n["name"] for n in nodes if release_run.client.supports(client, node=n)]
        self.assertEqual(client["eligible_nodes"], ["win-01"])
        slot = coordinator.assign([client], nodes, whole_node=True)[client["task_id"]]
        self.assertEqual(slot["roles"], {"A": "win-01"})


class ConcurrentScheduler(unittest.TestCase):
    def test_same_pair_is_exclusive_even_when_server_slots_are_available(self):
        pairs = [dict(task_id=f"L4-{n}", cases=[case], start=n, ready=True, node="local",
                      identities={"A": "ChatImageA", "B": "ChatImageB"},
                      resources={"local": dict(graphics=2, server_slots=1, jobs=1)})
                 for n, case in enumerate(("N01", "R01"))]
        # Force the first future to remain live until the scheduler starts waiting.
        from threading import Event
        gate = Event()
        submitted = []
        real_wait = scheduling.wait

        def wait(futures, **kwargs):
            submitted.append(len(futures))
            gate.set()
            return real_wait(futures, **kwargs)

        def run(*args):
            self.assertTrue(gate.wait(3))
            return []

        with patch.object(scheduling, "wait", side_effect=wait):
            scheduling.parallel(pairs, [dict(NODE, graphics=4, server_slots=2)], 2, run, lambda rows: None)
        self.assertEqual(submitted, [1, 1])

    def test_overlapping_independent_jobs_and_real_server_dependency(self):
        rendezvous = Barrier(2, timeout=4)
        sessions = make_plan("full")["sessions"]
        start = [s for s in sessions if s["start"] == 0]
        network = next(s for s in sessions if "N01" in s["cases"])
        network["requires"] = next(s["task_id"] for s in start if "S02" in s["cases"])
        self.assertEqual(len(start), 2)
        saved = []

        def run(s, ready):
            if s in start:
                rendezvous.wait()
                return [{"task_id": s["task_id"], "case_id": c, "status": "FAIL" if c == "S02" else "PASS"}
                        for c in s["cases"]]
            self.assertFalse(ready)
            self.assertEqual(len(saved), 2)
            return []

        scheduling.parallel([*start, network], [NODE], 2, run, saved.append)
        self.assertEqual(len(saved), 3)

    def test_graphics_and_jobs_limit_apply_per_node(self):
        groups = [dict(task_id=f"L2-{i}", cases=["boot"], start=0, ready=True, node=name,
                       resources={name: dict(graphics=1, jobs=1)}) for name in ("local", "second") for i in range(2)]
        gate = Barrier(2, timeout=4)
        active = set()
        mutex = Lock()

        def run(s, ready):
            name = s["node"]
            with mutex:
                self.assertNotIn(name, active)
                active.add(name)
            gate.wait()
            with mutex:
                active.remove(name)
            return []

        for graphics, jobs in ((1, 3), (3, 1)):
            nodes = [dict(NODE, name=name, graphics=graphics) for name in ("local", "second")]
            scheduling.parallel(groups, nodes, jobs, run, lambda rows: None)

    def test_prepare_once_across_client_and_network(self):
        batch = make_plan("full")
        client, _, pair = batch["frozen"]["tasks"]
        inputs = release_run.Prepared()
        with tempfile.TemporaryDirectory() as tmp, \
                patch.object(release_run.client, "prepare", return_value=("jar", [])) as prepare, \
                ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(inputs.client, t, None, None, Path(tmp), True) for t in (client, pair)]
            self.assertEqual([f.result() for f in futures], [("jar", []), ("jar", [])])
            prepare.assert_called_once()


class GroupEvidence(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.source = self.root / "artifacts.json"
        (self.root / "jars").mkdir()
        (self.root / "jars/fixture.jar").write_bytes(b"fixture")
        self.batch = make_plan("full", "--scenario", "boot", "world", "chat")
        self.task, = self.batch["frozen"]["tasks"]
        self.calls = []

    def play(self, task, home, jar, driver, arguments, case, run, captures, *, cases):
        self.calls.append(cases)
        (captures / "frame.png").write_bytes(b"fixture")
        return dict(session_cases=cases, anchor=case, exit_code=0, sha256=task["sha256"])

    def collect(self, play):
        with patch.object(release_run, "installed_jdks", return_value={17: "home"}), \
                patch.object(release_run, "local_node", return_value=NODE), \
                patch.object(release_run.client, "prepare", return_value=("driver", [])), \
                patch.object(release_run.client, "play", side_effect=play):
            rows = release_run.run_group(self.batch, self.task, self.task["cases"], 1,
                                         self.root, self.source, True)
        return dict(plan_id=self.batch["plan_id"], results=rows)

    def test_shared_observation_is_replayed_once_and_tampering_fails(self):
        doc = self.collect(self.play)
        self.assertEqual(self.calls, [["boot", "world", "chat"]])
        self.assertEqual(len({r["session_id"] for r in doc["results"]}), 1)
        with patch.object(release_run.client, "verify_session") as verify:
            result = report.merge(self.batch, [(self.root, doc)])
            self.assertEqual(result["counts"], {"PASS": 3})
            verify.assert_called_once()
        frame, = self.root.rglob("frame.png")
        frame.write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "changed evidence"):
            report.merge(self.batch, [(self.root, doc)])

    def test_failed_reset_restarts_remaining_cases_and_retains_failure(self):
        def fail_group(*args, **kwargs):
            if len(kwargs["cases"]) > 1:
                raise ValueError("reset failed")
            return self.play(*args, **kwargs)

        doc = self.collect(fail_group)
        self.assertEqual(self.calls, [["world"], ["chat"]])
        self.assertEqual(len({r["session_id"] for r in doc["results"]}), 3)
        with patch.object(release_run.client, "verify_session"):
            result = report.merge(self.batch, [(self.root, doc)])
        self.assertEqual(result["counts"], {"FAIL": 1, "PASS": 2})
        self.assertFalse(result["selected_passed"])
