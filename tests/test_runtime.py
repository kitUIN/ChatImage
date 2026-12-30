"""Regression checks for the runner. No Minecraft installation or desktop needed."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stderr, redirect_stdout
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import mc
import mc_env
import mc_project
import mc_run


class Selection(unittest.TestCase):
    def test_inputs(self):
        targets = mc_env.projects()
        self.assertEqual(list(targets), mc_env.affected(targets, {"origin/src/main/a.java"}))
        self.assertEqual([t for t in targets if t.startswith("forge-")],
                         mc_env.affected(targets, {"forge/origin/build.gradle"}))
        self.assertEqual(["forge-1.20"], mc_env.affected(targets, {"forge/forge-1.20/support_version.txt"}))
        self.assertFalse(mc_env.affected(targets, {"README.md", ".idea/workspace.xml", "tests/mc.py"}))

    def test_bukkit_is_build_only(self):
        target = "bukkit-1.16.5"
        projects = mc_env.projects()
        self.assertEqual(mc_env.affected(projects, {"bukkit/origin/build.gradle"}), [target])
        self.assertNotIn(target, mc_env.mod_targets(projects))
        for command in ("client", "server", "network"):
            with self.subTest(command=command), patch.object(sys, "argv", ["mc.py", command, target]), \
                    self.assertRaisesRegex(ValueError, "server plugin"):
                mc.main()

    def test_template_consumers(self):
        targets = ["forge-1.20", "fabric-26.3", "neoforge-26.3", "fabric-26.4.1", "neoforge-26.4.1"]
        root = "origin/src/main/java/io/github/kituin/chatimage/"
        self.assertEqual(targets[3:], mc_env.affected(targets, {root + "integration/NativeImageBackedTexture26_4.java"}))
        self.assertEqual(targets[1:], mc_env.affected(targets, {root + "mixin/ScreenMixin26.java"}))
        self.assertEqual(targets[2::2], mc_env.affected(targets, {"neoforge/" + root + "ChatImage26.java"}))
        self.assertEqual(targets[:1], mc_env.affected(targets, {root + "tool/PreviewClicksLegacy.java"}))
        self.assertEqual(targets, mc_env.affected(targets, {root + "network/V2Payload.java"}))

    def test_jdk_boundaries(self):
        targets = mc_env.projects()
        # The 26.x port also moves the legacy Fabric Loom runtime to JDK 21.
        legacy_fabric = 21 if "fabric-26.1.2" in targets else 17
        self.assertEqual([8, 17, legacy_fabric, 21, 21], [mc_env.required_jdk(t) for t in
            ("forge-1.16.5", "forge-1.20", "fabric-1.20.3", "fabric-1.20.5", "neoforge-1.20.2")])
        for target in ("fabric-26.1.2", "neoforge-26.4.1"):
            if target in targets:
                self.assertEqual(mc_env.required_jdk(target), 25)
        with self.assertRaisesRegex(ValueError, "JDK 17"):
            mc_env.gradle_home("forge-1.20", None, {})


class Instances(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.local = Path(tmp.name).resolve()
        for module, name, value in ((mc_project, "LOCAL", self.local), (mc_run, "JOBS", self.local / "jobs")):
            setting = patch.object(module, name, value)
            setting.start()
            self.addCleanup(setting.stop)
        self.target = "forge-1.20"

    @unittest.skipUnless(sys.platform == "win32", "Windows file sharing")
    def test_state_read_retries_transient_access_denied(self):
        with patch.object(Path, "read_text", side_effect=[
                PermissionError(13, "Permission denied"), '{"phase":"finished"}']):
            self.assertEqual(mc_project.read_state(self.local / "state.json"), {"phase": "finished"})

    @unittest.skipUnless(sys.platform == "win32", "Windows file sharing")
    def test_state_replacement_waits_for_reader(self):
        state = self.local / "state.json"
        mc_project.write_json(state, {"phase": "starting"})
        with state.open() as reader, patch.object(mc_project.time, "sleep",
                                                 side_effect=lambda _: reader.close()) as delay:
            mc_project.write_json(state, {"phase": "running"})
            delay.assert_called()
        self.assertEqual(mc_project.read_state(state), {"phase": "running"})

    def test_sync_generated_module_and_remove_stale_sources(self):
        stage, workspace = self.local / "stage", self.local / "instance"
        relative = Path("neoforge/neoforge-26.4.1")
        source = relative / "src/main/java/Test.java"
        resource = relative / "src/main/resources/logo.png"
        for name in (relative / "gradlew", source, resource, "origin/LICENSE", *mc_env.VERSIONS):
            path = stage / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"source")
        mc_project.sync_project(stage, workspace, relative)
        for name in (source, resource, "origin/LICENSE"):
            self.assertEqual((workspace / name).read_bytes(), b"source")
        (stage / source).unlink()
        (stage / resource).write_bytes(b"updated")
        world = workspace / relative / "run/saves/test"
        world.parent.mkdir(parents=True)
        world.write_bytes(b"world")
        mc_project.sync_project(stage, workspace, relative)
        self.assertFalse((workspace / source).exists())
        self.assertEqual((workspace / resource).read_bytes(), b"updated")
        self.assertEqual(world.read_bytes(), b"world")

    def test_upgrade_manifest_and_case_only_mixin_rename(self):
        stage, workspace = self.local / "stage", self.local / "instance"
        relative = Path("neoforge/neoforge-26.4.1")
        assets = relative / "src/main/resources"
        (workspace / assets).mkdir(parents=True)
        (workspace / assets / "chatimage.mixins.json").write_bytes(b"old")
        manifest = workspace / "generated.txt"
        manifest.write_text(f"{assets.as_posix()}/chatimage.mixins.json\n"
                            "version-overlays/fabric-26.x/src/main/java/Test.java\n"
                            "origin/src/main/resources/logo.png\n", encoding="utf-8")
        for name in (relative / "gradlew", assets / "ChatImage.mixins.json", *mc_env.VERSIONS):
            (stage / name).parent.mkdir(parents=True, exist_ok=True)
            (stage / name).write_bytes(b"new")
        mc_project.sync_project(stage, workspace, relative)
        self.assertEqual([p.name for p in (workspace / assets).iterdir()], ["ChatImage.mixins.json"])
        self.assertEqual((workspace / assets / "ChatImage.mixins.json").read_bytes(), b"new")
        self.assertNotIn("version-overlays", manifest.read_text(encoding="utf-8"))

    def test_preserve_world_on_reset_and_exclude_other_instances(self):
        def world(role):
            return mc_project.workspace_path(self.target, role) / "forge/forge-1.20/run/saves/test"

        for role in ("client-a", "client-b"):
            world(role).parent.mkdir(parents=True)
            world(role).write_text(role)
        with mc_project.reserve(self.target, "client-b"):
            with self.assertRaisesRegex(ValueError, "busy"):
                mc_project.reset(self.target, ["client-a", "client-b"])
        self.assertTrue(world("client-a").exists())
        backup, = mc_project.reset(self.target, ["client-a"])
        self.assertEqual((Path(backup) / "saves/test").read_text(), "client-a")
        self.assertFalse(world("client-a").exists())
        self.assertEqual(world("client-b").read_text(), "client-b")

    def test_reject_traversal(self):
        for target, role in (("../forge-1.20", "server"), (self.target, "../client-a")):
            with self.assertRaises(ValueError):
                mc_project.workspace_path(target, role)

    def test_missing_authorization_writes_nothing(self):
        with self.assertRaisesRegex(ValueError, "authorization"):
            mc_run.server_settings(self.target)
        self.assertFalse(list(self.local.iterdir()))

    def eula(self, *options):
        output = io.StringIO()
        with patch.object(sys, "argv", ["mc.py", "eula", *options]), redirect_stdout(output):
            self.assertEqual(mc.main(), 0)
        return output.getvalue()

    def test_opt_in_is_explicit(self):
        self.assertIn("disabled", self.eula())
        self.assertIn("disabled", self.eula("--status"))
        for options in (("--a",), ("--accept", "--revoke"), ("--status", "--accept")):
            with self.assertRaises(SystemExit), redirect_stderr(io.StringIO()):
                self.eula(*options)
        self.assertFalse(list(self.local.iterdir()))

    def test_reuse_across_servers_and_reset_then_revoke(self):
        self.assertIn("enabled", self.eula("--accept"))
        self.assertIn("enabled", self.eula("--status"))
        other = "fabric-1.21.5"
        with ThreadPoolExecutor(max_workers=2) as pool:
            addresses = list(pool.map(mc_run.server_settings, [self.target, other]))
        self.assertTrue(all(addr.startswith("127.0.0.1:") for addr in addresses))
        run = mc_project.workspace_path(self.target, "server") / "forge/forge-1.20/run"
        self.assertIn("eula=true", (run / "eula.txt").read_text())
        backup, = mc_project.reset(self.target, ["server"])
        mc_run.server_settings(self.target)
        self.assertTrue((run / "eula.txt").exists())
        self.assertIn("disabled", self.eula("--revoke"))
        self.assertFalse(list(self.local.glob("*/server/*/*/run/eula.txt")))
        self.assertTrue((run / "server.properties").exists())
        with self.assertRaisesRegex(ValueError, "authorization"):
            mc_run.server_settings(other)
        # Restoring a previously managed file does not restore consent.
        (run / "eula.txt").write_bytes((Path(backup) / "eula.txt").read_bytes())
        with self.assertRaisesRegex(ValueError, "authorization"):
            mc_run.server_settings(self.target)

    def test_preserve_per_instance_decisions(self):
        run = mc_project.workspace_path(self.target, "server") / "forge/forge-1.20/run"
        run.mkdir(parents=True)
        agreement = run / "eula.txt"
        self.eula("--accept")
        for value in ("eula=false", "eula=true\neula=false", "eula=true invalid"):
            agreement.write_text(value)
            with self.assertRaisesRegex(ValueError, "unchanged"):
                mc_run.server_settings(self.target)
            self.assertEqual(agreement.read_text(), value)
        agreement.write_text("# manual\neula=true\n")
        self.eula("--revoke")
        self.assertTrue(mc_run.server_settings(self.target).startswith("127.0.0.1:"))
        self.assertEqual(agreement.read_text(), "# manual\neula=true\n")

    def test_network_lifecycle_with_standins(self):
        # A Python process per role exercises startup, ordering, stop and cleanup.
        job = mc_run.JOBS / mc_project.unique_id()
        job.mkdir(parents=True)
        args = SimpleNamespace(action="network", target=self.target, timeout=10, port=None, offline=True)
        launched = []

        def generate(target, markers, role, java):
            return dict(instance=role, input_sha256="one-revision")

        def launch(info, home, folder, address, offline):
            role = info["instance"]
            launched.append(role)
            script = ('print("Done (0.1s)!", flush=True)\nassert input()=="stop"' if role == "server" else
                      'from pathlib import Path\nimport time\nprint("Sound engine started", flush=True)\n'
                      'while not Path("stop").exists(): time.sleep(0.05)')
            with (folder / (role + ".log")).open("wb") as stream:
                return subprocess.Popen([sys.executable, "-c", script], cwd=folder,
                                        stdin=subprocess.PIPE, stdout=stream, stderr=stream)

        with patch.object(mc_run, "server_settings", return_value="127.0.0.1:12345"), \
                patch.object(mc_run, "prepare", generate), patch.object(mc_run, "launch", launch), \
                ThreadPoolExecutor(max_workers=1) as pool:
            worker = pool.submit(mc_run.supervise, args, set(), None, None, job)
            try:
                for _ in range(100):
                    active = list(mc_run.status())
                    if active and active[0]["phase"] == "running":
                        break
                    if worker.done():
                        self.fail(str(worker.result()))
                    time.sleep(.05)
                self.assertEqual(launched, ["server", "client-a", "client-b"])
                self.assertEqual(active[0]["phase"], "running")
                self.assertEqual(mc_run.stop(job.name, timeout=10), 0)
            finally:
                (job / "stop").touch()
            self.assertEqual(worker.result(), 0)
        self.assertEqual(list(mc_run.status()), [])
        self.assertEqual(json.loads((job / "state.json").read_text())["phase"], "finished")


if __name__ == "__main__":
    unittest.main()
