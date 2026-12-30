"""Exercise the actual release CLI without a game or user-supplied build artifacts."""
import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import acceptance
import artifacts
import mc
from mc_env import ROOT, mod_targets, projects


class ReleaseCLI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        directory = tempfile.TemporaryDirectory()
        cls.addClassCleanup(directory.cleanup)
        cls.folder = Path(directory.name).resolve()
        # Isolate planning from prior local builds and from the user's latest report.
        cls.manifest = cls.folder / "artifacts.json"
        entries = {"forge-1.20": {"error": "build failed", "build_mc": "1.20.1"}}
        cls.manifest.write_text(json.dumps(dict(format=1, targets=entries, sha256=artifacts.fingerprint(entries))))

    def cli(self, command, *args, ok=True):
        before = {p.name: (p.stat().st_mtime_ns, p.read_bytes()) for p in self.folder.iterdir()}
        result = subprocess.run([sys.executable, "-B", ROOT / "tests/mc.py", command, "--plan",
                                 "--artifacts", self.manifest, *args], cwd=self.folder,
                                capture_output=True, encoding="utf-8", errors="replace", timeout=60)
        self.assertEqual(before, {p.name: (p.stat().st_mtime_ns, p.read_bytes()) for p in self.folder.iterdir()})
        self.assertNotIn("Traceback", result.stderr)
        if not ok:
            self.assertNotEqual(result.returncode, 0)
            self.assertTrue(result.stderr.strip())
            return
        self.assertEqual(result.returncode, 0, result.stderr)
        batch = json.loads(result.stdout)
        self.assertEqual(batch["plan_id"], artifacts.fingerprint(batch["frozen"]))
        ids = [t["task_id"] for t in batch["frozen"]["tasks"]]
        self.assertEqual(len(set(ids)), len(ids))
        self.assertEqual(set(ids), set(batch["allocation"]))
        self.assertEqual(batch["scope"]["tasks"], len(ids))
        return batch

    def test_all_keeps_failed_and_missing_builds_in_shared_denominators(self):
        client = self.cli("client-test", "--all", "--suite", "full")
        server = self.cli("server-test", "--all", "--suite", "boot")
        counts = client["frozen"]["counts"]
        self.assertEqual(counts, server["frozen"]["counts"])
        mods = set(mod_targets(projects()))
        self.assertEqual(counts["targets"], len(mods))
        self.assertEqual(counts["assessments"], 6 * counts["pairs"])
        self.assertEqual(len(server["frozen"]["assessments"]), counts["assessments"])
        with (ROOT / "docs/ChatImage-Server-Matrix.csv").open(encoding="utf-8-sig", newline="") as file:
            baseline = list(csv.DictReader(file))
        if {row["target"] for row in baseline} == mods:
            self.assertEqual([counts[k] for k in ("targets", "minecraft", "pairs", "assessments")],
                             [44, 32, 60, 360])
        self.assertEqual(len(client["frozen"]["cases"]), 22)
        self.assertEqual(len(server["frozen"]["cases"]), 16)
        self.assertTrue(all(t["layer"] == "L2" for t in client["frozen"]["tasks"]))
        self.assertTrue(all(t["layer"] == "L3" and t["cases"] == ["S01", "S02"]
                            for t in server["frozen"]["tasks"]))
        self.assertTrue(all(t["status"] != "READY" for t in client["frozen"]["tasks"]))
        old = next(t for t in client["frozen"]["tasks"] if t["target"] == "forge-1.16.5")
        self.assertTrue({"commands", "reload", "preview"} <= old["exempt"].keys())
        self.assertNotIn("chat", old["exempt"])

    def test_client_filters_smoke_and_normalized_runtime(self):
        batch = self.cli("client-test", "--target", "forge-1.20", "--mc", "1.20.1",
                         "--profile", "minimal", "--loader-version", "47.4.32", "--suite", "smoke")
        task, = batch["frozen"]["tasks"]
        self.assertEqual(task["cases"], ["boot", "world", "chat", "commands", "media", "gif"])
        self.assertEqual(task["status"], "BLOCKED")
        self.assertIn("build failed", task["reason"])
        self.assertGreater(batch["frozen"]["counts"]["pairs"], 1)
        other = self.cli("client-test", "--target", "neoforge-1.21.0", "--mc", "1.21.0",
                         "--scenario", "history", "attachment", "history")
        self.assertNotEqual(other["plan_id"], batch["plan_id"])
        for item in other["frozen"]["tasks"]:
            self.assertEqual((item["runtime_mc"], item["build_mc"]), ("1.21", "1.21.0"))
            self.assertCountEqual(item["cases"], ["history", "attachment"])

    def test_network_filter_keeps_boot_once_and_expands_prerequisites(self):
        batch = self.cli("server-test", "--target", "forge-1.20", "--mc", "1.20.1", "--server", "forge",
                         "--server-build", "47.4.32", "--loader-version", "47.4.32", "--scenario", "N06")
        server, network = batch["frozen"]["tasks"]
        self.assertEqual(server["cases"], ["S01", "S02"])
        self.assertEqual(server["task_id"], network["server_task_id"])
        self.assertEqual(network["cases"], ["N01", "N02", "N03", "N04", "N05", "N06"])
        self.assertEqual(batch["scope"]["estimated_starts"], {"clients": 2, "servers": 3})

    def test_conflicting_and_empty_selections_return_nonzero(self):
        for kind, args in (("client", ["--all", "--target", "forge-1.20"]),
                           ("client", ["--all", "--scenario", "media", "--suite", "full"]),
                           ("server", ["--target", "forge-1.20", "--server", "fabric"]),
                           ("server", ["--target", "forge-1.20", "--server", "forge", "--scenario", "R08"]),
                           ("client", ["--target", "forge-1.16.5", "--scenario", "commands"]),
                           ("client", ["--target", "forge-1.20", "--mc", "1.21"]),
                           ("client", ["--all", "--scenario", "N01"]),
                           ("server", ["--all", "--placement", "split", "--suite", "network"]),
                           ("server", ["--all", "--jobs", "0"])):
            with self.subTest(kind=kind, args=args):
                self.cli(kind + "-test", *args, ok=False)

    def test_split_uses_pool_snapshot_without_persisting_or_starting_anything(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(acceptance, "LOCAL", Path(tmp)):
            pool = Path(tmp) / "pools/lab.json"
            pool.parent.mkdir()
            capability = dict(java=[17], graphics=1, memory_mb=8192, disk_mb=16384)
            nodes = [dict(capability, name="main", eula=True, identities=["a"]),
                     dict(capability, name="win", eula=False, identities=["b"])]
            pool.write_text(json.dumps({"nodes": nodes}))
            args = mc.parser().parse_args(["server-test", "--target", "forge-1.20", "--mc", "1.20.1",
                                           "--server", "forge", "--suite", "network", "--pool", "lab",
                                           "--placement", "split", "--plan"])
            with patch.object(acceptance.plan, "projects", return_value={"forge-1.20": set()}), \
                    patch("subprocess.Popen", side_effect=AssertionError("unexpected subprocess")), \
                    patch("socket.create_connection", side_effect=AssertionError("unexpected connection")), \
                    patch("pathlib.Path.write_text", side_effect=AssertionError("unexpected write")):
                batch = acceptance.make_plan(args, None)
            self.assertEqual(batch["frozen"]["placement"], "split")
            role_map = [batch["allocation"][row["task_id"]]["roles"] for row in batch["frozen"]["tasks"]
                        if row["layer"] == "L4"]
            self.assertEqual(role_map, [{"server": "main", "A": "main", "B": "win"}])
            self.assertEqual(set(Path(tmp).iterdir()), {pool.parent})

    def test_evidence_copy_is_not_automatically_selected_as_build_input(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(acceptance, "LOCAL", Path(tmp)):
            evidence = Path(tmp) / "reports/session/artifacts.json"
            evidence.parent.mkdir(parents=True)
            evidence.touch()
            self.assertIsNone(acceptance.latest_manifest())
            build = Path(tmp) / "reports/build/artifacts.json"
            build.parent.mkdir()
            build.touch()
            (build.parent / "report.json").touch()
            self.assertEqual(acceptance.latest_manifest(), build)


if __name__ == "__main__":
    unittest.main()
