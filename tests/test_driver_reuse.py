"""Shared Forge sessions and content-verified driver reuse. No Minecraft processes."""
from concurrent.futures import ThreadPoolExecutor
from importlib.util import find_spec
from pathlib import Path
import stat
import tempfile
import time
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from clients import forge, forge_driver
from mc_project import write_json


class SessionSelection(unittest.TestCase):
    def test_fast_and_full_share_only_compatible_sessions(self):
        group = [["boot", "world", "chat", "commands"], ["media", "gif"], ["history"], ["attachment"]]
        individual = [[case] for case in forge.SCENARIOS]
        for mode in ("fast", "full"):
            self.assertEqual(forge.sessions(forge.SCENARIOS, mode), group)
            self.assertEqual(forge.sessions(["gif", "history", "media", "unknown"], mode),
                             [["gif", "media"], ["history"], ["unknown"]])
        for mode in (None, "release"):
            self.assertEqual(forge.sessions(forge.SCENARIOS, mode), individual)

    def test_driver_covers_requested_cases_and_fails_closed_on_mixed_groups(self):
        for cases, expected in [(["boot", "commands"], "commands"), (["chat", "commands"], "chat-commands"),
                                (["world", "boot"], "world"), (["world", "chat"], "chat"),
                                (["media", "gif"], "gif"), (["gif", "media"], "gif")]:
            self.assertEqual(forge.driver_case(cases), expected)
        for case in forge.SCENARIOS:
            self.assertEqual(forge.driver_case([case]), case)
        for cases in ([], ["boot", "history"], ["attachment", "history"], ["chat", "media"], ["media", "media"],
                      ["unknown"]):
            with self.subTest(cases=cases), self.assertRaises(ValueError):
                forge.driver_case(cases)

    @unittest.skipUnless(find_spec("PIL"), "Install Pillow to verify media")
    def test_commands_cannot_prove_chat_extras_without_reset_and_distinct_observations(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "20261229-012345-01234567"
            folder.mkdir()
            run = folder.name
            task = dict(runtime_mc="1.20.1", loader_version="47.4.32", java=17,
                        sha256="a" * 64, driver_sha256="f" * 64)
            marker = forge.runtime_marker(task, run)
            cases = ["boot", "world", "chat", "commands"]
            actual = dict(task, anchor="boot", session_cases=cases, runtime=marker,
                          driver_case="chat-commands", exit_code=0, topology="singleplayer")
            url = "http://127.0.0.1:37123/01234567-"
            log = [marker, f"CHATIMAGE_CHAT {run} editable sent=1 uploads=0",
                   "[CHAT] /chatimage help /chatimage send <name> <url> /chatimage url <url> /chatimage reload",
                   f"CHATIMAGE_COMMAND {run} send Demo", f"[CHAT] [[CICode,name=Demo,url={url}chart.png]]",
                   f"CHATIMAGE_COMMAND {run} url", f"[CHAT] [[CICode,url={url}loop.gif]]",
                   f"CHATIMAGE_TEST {run} stage 9", f"CHATIMAGE_RESET {run} commands complete, input clean",
                   f"CHATIMAGE_TEST {run} nested nsfw reflow history tooltip passed",
                   f"CHATIMAGE_TEST {run} selection draft settings passed", f"CHATIMAGE_TEST {run} complete"]
            logpath = folder / "smoke-chat-commands.log"
            logpath.write_text("\n".join(log))
            write_json(folder / "fixtures.json", dict(seed=run[-8:], case_id="chat-commands"))
            for name in ("selection", "long-command", "settings", "settings-edited", "reloaded"):
                (folder / f"{name}.png").write_bytes(b"checked")
            with patch.object(forge, "validate_steps"), patch("frames.verify_media", return_value={"passed": True}):
                forge.verify_session(task, folder, actual, cases, save=True)
                before = {p.name: p.stat().st_mtime_ns for p in folder.iterdir()}
                forge.verify_session(task, folder, actual, cases)
                self.assertEqual(before, {p.name: p.stat().st_mtime_ns for p in folder.iterdir()})
                for key, value in (("anchor", "chat"), ("session_cases", ["commands"]), ("driver_case", "chat")):
                    with self.subTest(key=key), self.assertRaises(ValueError):
                        forge.verify_session(task, folder, dict(actual, **{key: value}), cases)
                for idx in (0, 4, 6, 7, 8, 9, 10, 11):
                    logpath.write_text("\n".join(log[:idx] + log[idx+1:]))
                    with self.subTest(index=idx), self.assertRaises(ValueError):
                        forge.verify_session(task, folder, actual, cases)


class DriverCache(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.addCleanup(self.restore_permissions)
        self.release = self.root / "release.jar"
        self.release.write_bytes(b"release")
        self.module = self.root / "module"
        self.home = self.root / "jdk"
        self.home.mkdir()
        (self.home / "release").write_bytes(b"Java 17")
        for name in ("settings.gradle", "gradle.properties", "gradlew.bat", "gradlew", *forge_driver.WRAPPER):
            file = self.module / name
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(name.encode())
        for mocked in (patch.object(forge_driver, "LOCAL", self.root / ".local"),
                       patch.object(forge_driver, "installed_jdks", return_value={17: self.home}),
                       patch.object(forge_driver, "gradle_home", return_value=self.home)):
            mocked.start()
            self.addCleanup(mocked.stop)

    def restore_permissions(self):
        for path in self.root.rglob("*"):
            if path.is_file():
                path.chmod(stat.S_IREAD | stat.S_IWRITE)

    def fake_compile(self, module, release, home, offline):
        project = self.root / forge_driver.unique_id()
        (project / "build/libs").mkdir(parents=True)
        (project / "input").mkdir()
        (project / "input/release.jar").write_bytes(release.read_bytes())
        (project / "input/core.jar").write_bytes(b"core")
        with ZipFile(project / "build/libs" / forge_driver.NAME, "w") as jar:
            jar.writestr("META-INF/mods.toml", b"metadata")
            jar.writestr("pack.mcmeta", b"metadata")
            for cls in ("Test", "Smoke", "CacheSmoke", "Network", "Wire"):
                jar.writestr(f"chatimage/tests/ChatImage{cls}.class", b"m_91087_")
        time.sleep(.03)
        return project

    def test_concurrent_calls_publish_once_and_recheck_hit(self):
        def build(_):
            return forge_driver.build(self.module, self.release)

        with patch.object(forge_driver, "_compile", side_effect=self.fake_compile) as compile_driver:
            with ThreadPoolExecutor(4) as pool:
                paths = list(pool.map(build, range(4)))
            self.assertEqual(len(set(paths)), 1)
            path = paths[0]
            self.assertFalse(path.stat().st_mode & stat.S_IWUSR)
            self.assertEqual(build(0), path)
            with self.assertRaisesRegex(ValueError, "mismatch"):
                forge_driver.build(self.module, self.release, expected="f" * 64)
            path.chmod(stat.S_IREAD | stat.S_IWRITE)
            path.write_bytes(b"tampering")
            with self.assertRaisesRegex(ValueError, "mismatch"):
                build(0)
            compile_driver.assert_called_once()

    def test_temporary_windows_lock_retries_publication_without_recompiling(self):
        rename = Path.rename
        attempts = []

        def rename_after_unlock(path, target):
            attempts.append(path)
            if len(attempts) == 1:
                raise PermissionError(13, "file in use")
            return rename(path, target)

        with patch.object(forge_driver, "_compile", side_effect=self.fake_compile) as compile_driver, \
                patch("mc_project.os") as windows, patch.object(Path, "rename", rename_after_unlock):
            windows.name = "nt"
            jar = forge_driver.build(self.module, self.release)
        self.assertTrue(jar.is_file())
        self.assertEqual(len(attempts), 2)
        compile_driver.assert_called_once()

    def test_driver_settings_wrapper_release_and_java_are_part_of_key(self):
        def fingerprint():
            return forge_driver.build_inputs(self.module, self.release, self.home)

        original = fingerprint()
        for file in (self.module / "settings.gradle", self.module / "gradle.properties", self.release,
                     self.home / "release", *(self.module / name for name in forge_driver.WRAPPER)):
            content = file.read_bytes()
            file.write_bytes(content + b"new")
            self.assertNotEqual(fingerprint(), original)
            file.write_bytes(content)
        sources = self.root / "drivers"
        for name in (*forge_driver.SUBSCRIBERS, "forge-release/build.gradle"):
            path = sources / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(name.encode())
        with patch.object(forge_driver, "DRIVERS", sources):
            before = fingerprint()
            path.write_bytes(b"new driver")
            self.assertNotEqual(before, fingerprint())

    def test_changed_inputs_or_unapproved_bytes_cannot_publish(self):
        with patch.object(forge_driver, "_compile", side_effect=self.fake_compile):
            with self.assertRaisesRegex(ValueError, "driver digest mismatch"):
                forge_driver.build(self.module, self.release, expected="0" * 64)

        def changed(*args):
            project = self.fake_compile(*args)
            self.release.write_bytes(b"replaced during build")
            return project

        with patch.object(forge_driver, "_compile", side_effect=changed):
            with self.assertRaisesRegex(ValueError, "inputs changed"):
                forge_driver.build(self.module, self.release)
        self.assertEqual(list((self.root / ".local/driver-cache").iterdir()), [])
        with self.assertRaisesRegex(ValueError, "Invalid preparation lock"):
            with forge_driver.lock("../unsafe"):
                self.fail("Lock must be confined to the cache")
