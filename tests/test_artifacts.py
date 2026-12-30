"""A frozen report must outlive a reused Gradle build without trusting stale inputs."""
import io
import json
from pathlib import Path
import stat
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import artifacts
import verify_v2_jars as verify


def archive(name, data):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as zip_file:
        zip_file.writestr(name, data)
    return buffer.getvalue()


class FrozenArtifacts(unittest.TestCase):
    target = "forge-1.20"
    markers = {"forge/forge-1.20/support_version.txt"}

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name).resolve()
        self.core = self.folder / "core.jar"
        self.core.write_bytes(archive("core.class", b"reference"))
        self.release = f"{verify.VERSION}+1.20.1+forge"
        self.build = self.folder / f"ChatImage-{self.release}.jar"
        self.data = archive("META-INF/mods.toml", """
[[dependencies.chatimage]]
modId="forge"
versionRange="[47,)"
[[dependencies.chatimage]]
modId="minecraft"
versionRange="[1.20,1.20.1]"
""")
        self.build.write_bytes(self.data)
        self.inputs = "e" * 64
        for mocked in (patch.object(verify, "MAVEN", self.core),
                       patch.object(artifacts, "projects", return_value={self.target: self.markers}),
                       patch.object(artifacts.mc_project, "fingerprint_inputs", side_effect=lambda *_: self.inputs)):
            mocked.start()
            self.addCleanup(mocked.stop)
        self.row = dict(minecraft_version="1.20.1", mod_version=verify.VERSION, code_version=verify.CODE_VERSION,
                        base_commit="e" * 40, input_sha256=self.inputs, stage="build")
        self.manifest = self.folder / "artifacts.json"
        self.copy = self.folder / "jars" / self.build.name
        self.addCleanup(self.restore_permissions)

    def restore_permissions(self):
        for path in (self.copy, self.manifest):
            if path.exists():
                path.chmod(stat.S_IWRITE | stat.S_IREAD)

    def freeze(self):
        # Verification of classes and bundled resources has dedicated archive
        # tests. Here assert which byte stream passed through inspection and got pinned.
        with patch.object(verify, "artifact", return_value=(self.build, self.release)), \
                patch.object(verify, "core_files", return_value={"core.class": b"reference"}), \
                patch.object(verify, "inspect_jar", return_value="nested") as inspect:
            entry = artifacts.freeze(self.folder, self.target, self.row, self.markers)
        inspect.assert_called_once_with(self.target, self.data, self.release, {"core.class": b"reference"})
        artifacts.manifest(self.folder, {self.target: {"ok": True, "artifact": entry}})
        return entry

    def loaded(self):
        return artifacts.load(self.manifest)[self.target]

    def test_rebuild_does_not_replace_verified_snapshot(self):
        entry = self.freeze()
        self.build.write_bytes(b"next build")
        self.assertEqual(self.copy.read_bytes(), self.data)
        self.assertEqual(entry["commit"], self.row["base_commit"])
        self.assertEqual(entry["core_sha256"], artifacts.digest(self.core.read_bytes()))
        self.assertEqual(entry["sha256"], artifacts.digest(self.data))
        self.assertEqual(entry["size"], len(self.data))
        for file in (self.copy, self.manifest):
            self.assertFalse(file.stat().st_mode & stat.S_IWUSR)
        loaded = self.loaded()
        self.assertEqual(loaded["constraints"]["minecraft"], "[1.20,1.20.1]")
        self.assertEqual(loaded["constraints"]["loader"], "[47,)")
        self.assertNotIn("error", loaded)

    def test_stale_source_core_version_and_target_rejected(self):
        entry = self.freeze()
        self.inputs = "c" * 64
        self.assertIn("stale source", self.loaded()["error"])
        self.inputs = entry["input_sha256"]
        self.core.write_bytes(b"different core")
        self.assertIn("core changed", self.loaded()["error"])
        for field in ("target", "mod_version", "code_version"):
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "stale target or version"):
                artifacts.snapshot(self.folder, self.target, dict(entry, **{field: "old"}), self.markers,
                                   entry["core_sha256"])

    def test_missing_or_modified_snapshot_never_falls_back_to_build(self):
        self.freeze()
        self.restore_permissions()
        self.copy.write_bytes(self.data[:-1] + bytes([self.data[-1] ^ 1]))
        self.assertIn("digest mismatch", self.loaded()["error"])
        self.copy.unlink()
        self.assertIn("invalid snapshot", self.loaded()["error"])
        self.assertTrue(self.build.exists())

    def test_snapshot_requires_exact_name_even_when_another_copy_is_available(self):
        entry = self.freeze()
        altered = dict(entry, file="../" + self.build.name)
        with self.assertRaisesRegex(ValueError, "snapshot path"):
            artifacts.snapshot(self.folder, self.target, altered, self.markers, entry["core_sha256"])

    def test_manifest_digest_and_unknown_target_are_checked_before_selection(self):
        self.freeze()
        self.restore_permissions()
        data = json.loads(self.manifest.read_text(encoding="utf8"))
        data["targets"][self.target]["sha256"] = "0" * 64
        self.manifest.write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError, "invalid or stale"):
            artifacts.load(self.manifest)
        data["targets"]["forge-99.1"] = {"error": "unknown"}
        data["sha256"] = artifacts.fingerprint(data["targets"])
        self.manifest.write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError, "unknown targets"):
            artifacts.load(self.manifest)

    def test_absent_manifest_and_failed_build_are_distinct(self):
        self.assertEqual(artifacts.load(None), {})
        artifacts.manifest(self.folder, {self.target: dict(self.row, ok=False)})
        self.assertEqual(self.loaded(), {"error": "build failed", "build_mc": "1.20.1"})
        self.assertFalse(self.copy.exists())


if __name__ == "__main__":
    unittest.main()
