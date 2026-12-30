"""Check the shared component traversal against the packaged parser without Minecraft."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

import mc_env
from test_v2_transport import classpath


class ComponentTraversal(unittest.TestCase):
    def test_rewrite(self):
        jars = classpath()
        jdks = mc_env.installed_jdks()
        if not jdks:
            self.skipTest("Requires a JDK")
        source = mc_env.ROOT / "origin/src/main/java/io/github/kituin/chatimage/message"
        check = mc_env.ROOT / "tests/drivers/message/ComponentRewriterCheck.java"
        versions = [v for v in (8, 17) if v in jdks] or [max(jdks)]
        for version in versions:
            with self.subTest(jdk=version), tempfile.TemporaryDirectory() as tmp:
                binaries = jdks[version] / "bin"
                cp = os.pathsep.join(map(str, [Path(tmp), *jars]))
                subprocess.run([binaries / ("javac" + mc_env.EXE), "-encoding", "UTF-8", "-proc:none",
                                "-d", tmp, "-cp", cp, source / "AttachmentReferences.java",
                                source / "ComponentScanner.java", source / "ComponentRewriter.java",
                                check, check.with_name("AttachmentReferencesCheck.java")], check=True, timeout=60)
                for name in ("ComponentRewriterCheck", "AttachmentReferencesCheck"):
                    subprocess.run([binaries / ("java" + mc_env.EXE), "-ea", "-cp", cp,
                                    "io.github.kituin.chatimage.message." + name],
                                   cwd=tmp, check=True, timeout=60)
