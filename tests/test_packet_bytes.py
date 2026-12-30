"""Check the shared V2 payload adapter without starting a game or downloading jars."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

import mc_env


def netty_classpath():
    home = Path(os.environ.get("GRADLE_USER_HOME", Path.home() / ".gradle"))
    cache = home / "caches/modules-2/files-2.1/io.netty"
    for version in sorted((cache / "netty-buffer").glob("4.[12].*.Final"), reverse=True):
        jars = []
        for name in ("netty-buffer", "netty-common"):
            jar = next((cache / name / version.name).glob(f"*/{name}-{version.name}.jar"), None)
            if jar:
                jars.append(str(jar))
        if len(jars) == 2:
            return os.pathsep.join(jars)
    maven = Path.home() / ".m2/repository/io/netty"
    for version in sorted((maven / "netty-buffer").glob("4.[12].*.Final"), reverse=True):
        jars = [maven / name / version.name / f"{name}-{version.name}.jar"
                for name in ("netty-buffer", "netty-common")]
        if all(jar.is_file() for jar in jars):
            return os.pathsep.join(map(str, jars))
    raise unittest.SkipTest("Build a Minecraft target to cache Netty first")


class PayloadAdapter(unittest.TestCase):
    def test_vectors_size_guards_and_play_sessions(self):
        classpath = netty_classpath()
        jdks = mc_env.installed_jdks()
        versions = [version for version in (8, 17) if version in jdks]
        if not versions:
            if not jdks:
                self.skipTest("A JDK is required to test the packet adapter")
            versions = [max(jdks)]
        network = mc_env.ROOT / "origin/src/main/java/io/github/kituin/chatimage/network"
        registration = mc_env.ROOT / "forge" / network.relative_to(mc_env.ROOT) / "V2ChannelRegistration.java"
        check = mc_env.ROOT / "tests/drivers/network/PacketBytesCheck.java"
        for version in versions:
            with self.subTest(jdk=version), tempfile.TemporaryDirectory() as output:
                binaries = jdks[version] / "bin"
                subprocess.run([binaries / ("javac" + mc_env.EXE), "-proc:none", "-encoding", "UTF-8",
                                "-cp", classpath, "-d", output, network / "PacketBytes.java",
                                network / "PlaySession.java", registration, check], check=True)
                subprocess.run([binaries / ("java" + mc_env.EXE), "-ea", "-cp",
                                output + os.pathsep + classpath, "PacketBytesCheck"], check=True)
