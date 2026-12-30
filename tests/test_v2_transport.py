"""Exercise the locally packaged ChatImageCode in three JVMs, without a game or network port."""
from importlib.util import find_spec
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

import mc_env
from mc_project import unique_id
from v2_events import verify_events


def read_events(client):
    return [json.loads(line) for line in (client / "events.jsonl").read_text(encoding="utf-8").splitlines()]


def classpath():
    version = (mc_env.ROOT / "code_version.txt").read_text().strip()
    maven = Path.home() / ".m2/repository"
    core = maven / f"io/github/kituin/ChatImageCode/{version}/ChatImageCode-{version}.jar"
    cache = Path(os.environ.get("GRADLE_USER_HOME", Path.home() / ".gradle"))
    gson = cache / "caches/modules-2/files-2.1/com.google.code.gson/gson"
    jar = next((gson / "2.8.9").glob("*/gson-2.8.9.jar"), None)
    if not jar:
        jar = maven / "com/google/code/gson/gson/2.8.9/gson-2.8.9.jar"
    if not core.is_file() or not jar.is_file():
        raise unittest.SkipTest("Build ChatImageCode with publishToMavenLocal first")
    return [core, jar]


@unittest.skipUnless(find_spec("PIL"), "Install Pillow to generate the GIFs")
class PackagedTransport(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        jars = classpath()
        jdks = mc_env.installed_jdks()
        if not jdks:
            raise unittest.SkipTest("Requires a JDK")
        versions = [v for v in (8, 17) if v in jdks] or [max(jdks)]
        check = mc_env.ROOT / "tests/drivers/network/V2ProcessCheck.java"
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        root = Path(temp.name).resolve()
        binaries = jdks[min(versions)] / "bin"
        cls.cp = os.pathsep.join(map(str, [root, *jars]))
        cls.java = {v: jdks[v] / "bin" / ("java" + mc_env.EXE) for v in versions}
        subprocess.run([binaries / ("javac" + mc_env.EXE), "-encoding", "UTF-8", "-proc:none",
                        "-d", root, "-cp", cls.cp, check, check.with_name("V2Trace.java"),
                        check.with_name("V2FaultCheck.java")], check=True, timeout=60)

    def test_faults(self):
        from fixtures import fixture_marker, make_gif
        seed = int(os.environ.get("CHATIMAGE_FAULT_SEED", "73"))
        report = mc_env.LOCAL / "reports" / unique_id() / "protocol"
        report.mkdir(parents=True)
        print("V2 fault report:", report / "faults.jsonl", flush=True)
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            make_gif(folder / "chunks.gif", True, fixture_marker(seed, "A", "pipe", 1, "chunks.gif"))

            def run(action, cp):
                path = folder / (action + ".jsonl")
                try:
                    subprocess.run([self.java[max(self.java)], "-Djava.io.tmpdir=.", "-cp", cp, "V2ProcessCheck",
                                    "--" + action, str(seed)], cwd=folder, check=True, timeout=90)
                finally:
                    if path.exists():
                        (report / path.name).write_bytes(path.read_bytes())
                return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]

            rows = run("faults", self.cp)
            self.assertEqual("control", rows[0]["case_id"])
            self.assertEqual({r["case_id"] for r in rows[1:]}, {f"F{i:02}" for i in range(1, 7)})
            self.assertEqual(17, len({r["action"] for r in rows}))
            for row in rows:
                self.assertEqual(seed, row["seed"])
                self.assertNotEqual("FAILED", row["terminal"])
                if row.get("frame"):
                    self.assertEqual(1, row["hits"])
            self.assertEqual(1, next(r["available"] for r in rows if r["action"] == "CODECS"))
            # Same optional version as the ChatImageCode -PtestZstd task.
            zstd = Path.home() / ".m2/repository/com/github/luben/zstd-jni/1.5.5-11/zstd-jni-1.5.5-11.jar"
            if zstd.is_file():
                native = run("zstd", self.cp + os.pathsep + str(zstd))
                self.assertEqual(3, native[0]["available"])
            self.assertFalse(list(folder.rglob("*.part")))

    def test_sender_leaves_before_raw_viewer_opens_the_chat(self):
        from fixtures import fixture_marker, make_gif
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            for version, java in self.java.items():
                with self.subTest(jdk=version):
                    server = root / str(version)
                    sender, viewer = server / "sender", server / "viewer"
                    sender.mkdir(parents=True)
                    viewer.mkdir()
                    originals = []
                    (server / "config").mkdir()
                    (server / "config/chatimageconfig.json").write_text(
                        json.dumps({"serverCache": {"directory": "attachments", "maxFiles": 3}}), encoding="utf-8")
                    for name in ("loop.gif", "chunks.gif", "sea.1, ].webp"):
                        source = sender / name
                        make_gif(source, name == "chunks.gif", fixture_marker(73, "A", "pipe", 1, name))
                        originals.append(source.read_bytes())
                    subprocess.run([java, "-Djava.io.tmpdir=.", "-cp", self.cp, "V2ProcessCheck", java],
                                   cwd=server, check=True, timeout=60)
                    for client in (sender, viewer):
                        self.assertFalse(list((client / "ChatImageCache/history").glob("*.bin")))
                    files = {p.name: p.read_bytes() for p in (viewer / "cache-evidence").glob("*.bin")}
                    self.assertCountEqual(originals, files.values())
                    events = read_events(viewer)
                    cache = {r["ref"]: files[r["file"]] for r in events if r["type"] == "CACHE"}
                    results = verify_events(read_events(sender), events, originals, cache, confirm=True, multi=[1])
                    for ref, content in cache.items():
                        self.assertEqual((server / "attachments" / ref.removeprefix("ci://")).read_bytes(), content)
                    self.assertLess(results[1]["upload"]["chunks"], results[1]["download"]["chunks"])
                    self.assertFalse(list(sender.glob("*.gif")))
                    self.assertFalse(list(sender.glob("*.webp")))
                    self.assertFalse(list(server.rglob("*.part")))
