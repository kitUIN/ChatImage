"""Exercise screen-local clipboard files and slider settings without a game or desktop."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

import mc_env
from test_v2_transport import classpath


class ClientInput(unittest.TestCase):
    def run_driver(self, driver, *sources):
        jars = classpath()
        jdks = mc_env.installed_jdks()
        if not jdks:
            self.skipTest("Requires a JDK")
        base = mc_env.ROOT / "origin/src/main/java/io/github/kituin/chatimage"
        check = mc_env.ROOT / "tests/drivers/input" / (driver.rsplit(".", 1)[-1] + ".java")
        for version in [v for v in (8, 17) if v in jdks] or [max(jdks)]:
            with self.subTest(jdk=version), tempfile.TemporaryDirectory() as tmp:
                binaries = jdks[version] / "bin"
                cp = os.pathsep.join(map(str, [Path(tmp), *jars]))
                subprocess.run([binaries / ("javac" + mc_env.EXE), "-encoding", "UTF-8", "-proc:none",
                                "-d", tmp, "-cp", cp, *(base / name for name in sources), check],
                               check=True, timeout=60)
                subprocess.run([binaries / ("java" + mc_env.EXE), "-ea", "-Djava.awt.headless=true",
                                "-Djava.io.tmpdir=.", "-cp", cp, driver], cwd=tmp, check=True, timeout=45)

    def test_clipboard_encoding_and_cleanup(self):
        self.run_driver("io.github.kituin.chatimage.paste.ClipboardImageCheck",
                        "paste/ChatDraft.java", "paste/ClipboardImage.java", "paste/DraftController.java")

    def test_slider_round_trip_and_persistence(self):
        self.run_driver("SliderSettingCheck", "settings/SliderSetting.java")
