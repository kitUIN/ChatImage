"""Check hover and click behavior with the packaged core and an isolated loopback server."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

import mc_env
from test_v2_transport import classpath


class PreviewActions(unittest.TestCase):
    def test_consent_and_explicit_retry(self):
        jars = classpath()
        jdks = mc_env.installed_jdks()
        if not jdks:
            self.skipTest("Requires a JDK")
        source = mc_env.ROOT / "origin/src/main/java/io/github/kituin/chatimage/preview/ImagePreview.java"
        check = mc_env.ROOT / "tests/drivers/preview/ImagePreviewCheck.java"
        for version in [v for v in (8, 17) if v in jdks] or [max(jdks)]:
            with self.subTest(jdk=version), tempfile.TemporaryDirectory() as tmp:
                binaries = jdks[version] / "bin"
                cp = os.pathsep.join(map(str, [Path(tmp), *jars]))
                subprocess.run([binaries / ("javac" + mc_env.EXE), "-encoding", "UTF-8", "-proc:none",
                                "-d", tmp, "-cp", cp, source, check], check=True, timeout=60)
                subprocess.run([binaries / ("java" + mc_env.EXE), "-ea", "-Djava.awt.headless=true",
                                "-cp", cp, "ImagePreviewCheck"], cwd=tmp, check=True, timeout=30)
