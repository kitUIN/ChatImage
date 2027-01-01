"""No network or publishing credentials are needed for these release scenarios."""
from contextlib import redirect_stdout
import hashlib
import io
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
import zipfile

import ci_backfill as backfill
import ci_publish as api


class Backfill(unittest.TestCase):
    def setUp(self):
        self.head, self.base = "a" * 40, "b" * 40
        self.pin = dict(tag="2.0.1", release_id=7, source=self.head, base=self.base)
        self.row = dict(target="fabric-1.21.11", loader="fabric", mod="2.0.1",
                        version="2.0.1+1.21.11+fabric", file="ChatImage-2.0.1+1.21.11+fabric.jar",
                        games=["1.21.11"], loaders=["fabric", "quilt"])
        self.release = dict(id=7, draft=False, prerelease=False, tag_name="2.0.1",
                            body="Original release notes", assets=[])
        self.index = dict(id=api.CURSE_ID, files=[dict(name="old.jar")])
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.directory = Path(tmp.name)
        self.jar = self.directory / self.row["file"]
        with zipfile.ZipFile(self.jar, "w") as jar:
            jar.writestr("io/github/kituin/chatimage/ChatImage.class", b"test")
        self.data = self.jar.read_bytes()
        self.asset = dict(id=8, name=self.jar.name, state="uploaded", created_at="2027-01-02T10:00:00Z",
                          digest="sha256:" + hashlib.sha256(self.data).hexdigest(),
                          label=f"{self.jar.name} (source {self.head})")
        env = patch.dict(os.environ, GITHUB_EVENT_NAME="workflow_run", GITHUB_REPOSITORY="example/mod",
                         GITHUB_STEP_SUMMARY="", MODRINTH_TOKEN="mock", CURSEFORGE_TOKEN="mock")
        env.start()
        self.addCleanup(env.stop)
        for mock in (patch.object(backfill, "read_version", return_value="2.0.1"),
                     patch.object(api, "read_version", return_value="2.0.1"),
                     patch.object(backfill, "projects", return_value=["fabric-1.21.9", self.row["target"],
                                                                    "bukkit-1.16.5"])):
            mock.start()
            self.addCleanup(mock.stop)
        self.git = patch.object(backfill, "git", side_effect=self.git_result)
        self.git.start()
        self.addCleanup(self.git.stop)

    def git_result(self, *args):
        if args[0] == "ls-tree":
            return b"fabric/fabric-1.21.9\nforge/forge-1.20\n"
        if args[0] == "rev-parse":
            return (self.head if args[-1] == "HEAD" else self.base).encode()
        if args[0] == "merge-base":
            self.assertEqual(args[1:], ("--is-ancestor", self.base, self.head))
            return b""
        if args[0] == "show":
            return b"2.0.1\n"
        self.fail(args)

    @patch.object(api, "github")
    def test_discovery_accepts_v_prefix_and_skips_unreleased_versions(self, github):
        missing = HTTPError("url", 404, "Not found", {}, None)
        github.side_effect = [missing, missing, missing, dict(self.release, tag_name="v2.0.1")]
        self.assertIsNone(backfill.discover(False))
        self.assertEqual(backfill.discover(False), dict(self.pin, tag="v2.0.1"))
        self.assertEqual(backfill.new_targets(self.base), {self.row["target"]})

    @patch.object(api, "github")
    def test_manual_live_run_needs_successful_push_tests(self, github):
        github.return_value = {"workflow_runs": []}
        with patch.dict(os.environ, GITHUB_EVENT_NAME="workflow_dispatch"):
            with self.assertRaisesRegex(ValueError, "must pass"):
                backfill.discover(False)

    @patch.object(api, "github")
    def test_immutable_moved_or_replaced_release_stops_before_upload(self, github):
        github.side_effect = [dict(self.release, immutable=True), self.release, {"sha": self.head},
                              dict(self.release, id=999), {"sha": self.base}]
        with self.assertRaisesRegex(ValueError, "immutable"):
            backfill.discover(False)
        with self.assertRaisesRegex(ValueError, "published Release"):
            backfill.pinned_release(self.pin, False)
        with self.assertRaisesRegex(ValueError, "replaced"):
            backfill.pinned_release(self.pin, False)
        self.assertTrue(all(not c.kwargs.get("data") for c in github.call_args_list))

    @patch.object(api, "request")
    def test_only_new_targets_build_and_partial_retries_skip_gradle(self, request):
        rows = [dict(self.row, target="fabric-1.21.9"), self.row]
        versions = [dict(version_number=self.row["version"], files=[])]
        request.side_effect = [[], self.index, versions, self.index, versions, self.index]
        self.assertEqual(backfill.plan(rows, self.pin, self.release), ([self.row], [self.row]))
        self.release["assets"] = [self.asset]
        self.assertEqual(backfill.plan(rows, self.pin, self.release), ([self.row], []))
        self.asset["label"] += " (CurseForge #123)"
        self.release["body"] += self.asset["digest"]
        self.assertEqual(backfill.plan(rows, self.pin, self.release), ([], []))

    @patch.object(api, "github")
    def test_original_target_and_corrupt_retry_never_publish(self, github):
        github.side_effect = [self.release, {"sha": self.base}, {"sha": self.head}] * 2 + [b"bad"]
        with self.assertRaisesRegex(ValueError, "Unexpected backfill"):
            backfill.publish([dict(self.row, target="fabric-1.21.9")], self.pin, self.directory, False)
        self.release["assets"] = [self.asset]
        with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
            backfill.publish([self.row], self.pin, self.directory, False)
        self.assertTrue(all(not c.kwargs.get("data") for c in github.call_args_list))

    @patch.object(api, "request")
    @patch.object(api, "github")
    def test_retry_with_original_bytes_keeps_first_commit_and_only_fills_curseforge(self, github, request):
        self.release["assets"] = [self.asset]
        self.jar.unlink()
        self.pin["source"] = self.head = "c" * 40
        github.side_effect = [self.release, {"sha": self.base}, {"sha": self.head}, self.data,
                              self.release, {"sha": self.base}, {}, {}]
        names = ["1.21.11", "Fabric", "Quilt", "Client", "Server"]
        request.side_effect = [[dict(version_number=self.row["version"], files=[])], self.index,
                               [dict(version="1.21.11", version_type="release")],
                               [dict(name=n) for n in names], {"id": 123}]
        with redirect_stdout(io.StringIO()):
            backfill.publish([self.row], self.pin, self.directory, False)
        self.assertIn(self.data, request.call_args.kwargs["data"])
        self.assertIn("upload-file", request.call_args.args[0])
        notes, receipt = github.call_args_list[-2:]
        self.assertEqual(notes.args, ("releases/7",))
        self.assertEqual(set(notes.kwargs["data"]), {"body"})
        body = notes.kwargs["data"]["body"]
        for value in ("Original release notes", "2027-01-02", "a" * 40, self.asset["digest"]):
            self.assertIn(value, body)
        self.assertEqual(receipt.kwargs["data"]["label"], self.asset["label"] + " (CurseForge #123)")
        self.assertFalse(backfill.needs_note(self.asset, dict(self.release, body=body)))

    @patch.object(api, "request")
    def test_new_github_attachment_carries_provenance_and_preview_never_writes(self, request):
        versions = [dict(version_number=self.row["version"], files=[])]
        index = dict(self.index, files=[dict(name=self.jar.name)])
        public = [versions, index, [dict(version="1.21.11", version_type="release")]]
        request.side_effect = public + public + [self.asset]
        with patch.dict(os.environ, GH_TOKEN="mock"), redirect_stdout(io.StringIO()):
            api.publish([self.row], self.release, self.directory, True, source_sha=self.head)
            self.assertEqual(request.call_count, 3)
            api.publish([self.row], self.release, self.directory, False, source_sha=self.head)
        self.assertIn("label=", request.call_args.args[0])
        self.assertIn(self.head, request.call_args.args[0])
        self.assertEqual(request.call_args.kwargs["data"], self.data)

    def test_tag_resume_ignores_only_digest_verified_supplements(self):
        old = self.directory / "old.jar"
        old.write_bytes(self.data)
        rows = [{"file": old.name}]
        with self.assertRaisesRegex(ValueError, "unexpected"):
            api.validate_files(rows, self.directory)
        api.validate_files(rows, self.directory, extra_assets=[self.asset])
        self.jar.write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
            api.validate_files(rows, self.directory, extra_assets=[self.asset])
