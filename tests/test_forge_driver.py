"""Offline checks for the standalone driver and command evidence."""
from importlib.util import find_spec
from pathlib import Path
import tempfile
import unittest
from zipfile import ZipFile

from clients.forge_driver import prepare_sources, verify_driver
from clients.forge import validate_steps
from mc_smoke import command_result


class ForgeDriverTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name)

    def test_standalone_build_uses_release_core_only(self):
        module = self.folder / "module"
        module.mkdir()
        (module / "gradle.properties").write_text("minecraft_version=1.20.1\n")
        (module / "settings.gradle").touch()
        release = self.folder / "release.jar"
        with ZipFile(release, "w") as jar:
            jar.writestr("io/github/kituin/chatimage/ChatImage.class", b"release")
            jar.writestr("META-INF/jarjar/ChatImageCode-2.0.0.jar", b"embedded-core")
        project = self.folder / "project"
        prepare_sources(project, module, release)
        self.assertEqual((project / "input/core.jar").read_bytes(), b"embedded-core")
        self.assertEqual((project / "input/release.jar").read_bytes(), release.read_bytes())
        java = list((project / "src").rglob("*.java"))
        self.assertTrue({"ChatImageTest", "ChatImageSmoke", "ChatImageCacheSmoke", "ChatImageNetwork",
                         "ChatImageWire", "ChatImageVisual", "ChatImageFault", "ChatImageFaultServer",
                         "ChatImageInput", "ChatImageInputPlugin", "ChatImageInputMixins",
                         "ChatImageInputWire"}.issubset({p.stem for p in java}))
        self.assertTrue((project / "src/main/resources/chatimage-input.mixins.json").is_file())
        for path in java:
            self.assertNotIn("@Mod.EventBusSubscriber", path.read_text(encoding="utf-8"))
        (module / "gradle.properties").write_text("minecraft_version=1.20\n")
        with self.assertRaisesRegex(ValueError, "1.20.1"):
            prepare_sources(self.folder / "wrong", module, release)

    def test_forbid_development_names_and_bundled_dependencies(self):
        driver = self.folder / "test.jar"
        for method, extra in ((b"getInstance", None), (b"m_91087_", "META-INF/jarjar/ChatImageCode.jar"),
                              (b"m_91087_", "io/github/kituin/chatimage/ChatImage.class")):
            with ZipFile(driver, "w") as jar:
                jar.writestr("META-INF/mods.toml", "")
                jar.writestr("pack.mcmeta", '{"pack":{"pack_format":15}}')
                for cls in ("ChatImageTest", "ChatImageSmoke", "ChatImageCacheSmoke", "ChatImageNetwork", "ChatImageWire"):
                    jar.writestr("chatimage/tests/" + cls + ".class", method)
                if extra:
                    jar.writestr(extra, b"unexpected")
            with self.assertRaises(ValueError):
                verify_driver(driver)

    def test_command_responses_are_unique_and_follow_input(self):
        base = "http://127.0.0.1:9999/test-"
        run = self.folder.name
        log = [f"CHATIMAGE_CHAT {run} editable sent=1 uploads=0",
               "[CHAT] /chatimage help /chatimage send <name> <url> /chatimage url <url> /chatimage reload",
               f"CHATIMAGE_COMMAND {run} send Demo",
               f"[CHAT] [[CICode,name=Demo,url={base}chart.png]]",
               f"CHATIMAGE_COMMAND {run} url",
               f"[CHAT] [[CICode,url={base}loop.gif]]"]
        self.assertTrue(command_result(self.folder, "\n".join(log), base))
        for bad in (log[1:], log[::-1], [*log, log[-1]], log[:-1], [log[1], log[0], *log[2:]]):
            self.assertFalse(command_result(self.folder, "\n".join(bad), base))


@unittest.skipUnless(find_spec("PIL"), "Install Pillow to verify game captures")
class ClientStepTests(unittest.TestCase):
    def setUp(self):
        from PIL import Image, ImageDraw
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.run = self.folder.name
        self.boot = f"CHATIMAGE_BOOT {self.run} rendered"
        self.world = f"CHATIMAGE_WORLD {self.run} editable"
        self.chat = f"CHATIMAGE_CHAT {self.run} editable sent=1 uploads=0"
        self.done = f"CHATIMAGE_TEST {self.run} complete"
        self.echo = f"[CHAT] <ChatImageTest> chatimage-check-{self.run}"
        self.help = "[CHAT] /chatimage help /chatimage send <name> <url> /chatimage url <url> /chatimage reload"
        self.lines = [self.boot, self.world, self.echo, self.chat, self.help, self.done]
        fake = Image.new("RGB", (854, 480), "green")
        draw = ImageDraw.Draw(fake)
        for y in (216, 264):
            draw.rectangle((226, y, 625, y + 39), fill="gray", outline="black", width=2)
        fake.save(self.folder / "boot.png")
        for name, color in (("world", "blue"), ("chat", "yellow")):
            draw.rectangle((40, 80, 780, 420), fill=color)
            fake.save(self.folder / (name + ".png"))

    def test_prerequisites_and_read_only_validation(self):
        before = {p.name: p.stat().st_mtime_ns for p in self.folder.iterdir()}
        validate_steps(self.folder, "boot", "\n".join([self.boot, self.done]))
        validate_steps(self.folder, "world", "\n".join([self.boot, self.world, self.done]))
        for scenario in ("chat", "commands", "media", "gif"):
            validate_steps(self.folder, scenario, "\n".join(self.lines))
        self.assertEqual(before, {p.name: p.stat().st_mtime_ns for p in self.folder.iterdir()})

    def test_duplicate_foreign_and_premature_events(self):
        good = "\n".join(self.lines)
        for bad in (good.replace("uploads=0", "uploads=01"), good.replace("rendered", "rendered twice"),
                    good.replace(self.chat, self.chat.replace(self.run, "old")), good.replace(self.echo, "missing"),
                    good.replace(self.help, "/chatimage reload"), good + "\n" + self.done,
                    good + "\n" + self.echo, "\n".join([self.echo, self.boot, self.world, *self.lines[3:]])):
            with self.assertRaises(ValueError):
                validate_steps(self.folder, "chat", bad)

    def test_reject_missing_truncated_blank_or_wrong_screen(self):
        from PIL import Image
        path = self.folder / "boot.png"
        valid = path.read_bytes()
        path.unlink()
        log = "\n".join([self.boot, self.done])
        with self.assertRaises(ValueError):
            validate_steps(self.folder, "boot", log)
        for bad in (b"", valid[:1000], (self.folder / "world.png").read_bytes()):
            path.write_bytes(bad)
            with self.assertRaises(ValueError):
                validate_steps(self.folder, "boot", log)
        Image.new("RGB", (854, 480), "red").save(path)
        with self.assertRaisesRegex(ValueError, "Blank"):
            validate_steps(self.folder, "boot", log)
        path.write_bytes(valid)
        (self.folder / "chat.png").write_bytes((self.folder / "world.png").read_bytes())
        with self.assertRaisesRegex(ValueError, "Reused"):
            validate_steps(self.folder, "chat", "\n".join(self.lines))
