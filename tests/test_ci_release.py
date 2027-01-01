"""Offline checks for the release gates, platform payloads and retry behavior."""
from contextlib import redirect_stdout
from email.message import Message
from email import policy
from email.parser import BytesParser
import hashlib
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import MagicMock, patch
from urllib.error import HTTPError
import zipfile

import ci_publish as publish
import ci_release as ci


class ReleaseMatrix(unittest.TestCase):
    def test_generated_coordinate_and_supported_versions_are_distinct(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(ci, "ROOT", Path(tmp)), \
                patch.object(ci, "projects", return_value=["forge-1.20"]):
            (ci.ROOT / "version.txt").write_text("2.0.1\n")
            module = ci.ROOT / "forge/forge-1.20"
            module.mkdir(parents=True)
            (module / "gradle.properties").write_text(
                "mod_name=ChatImage\nmaven_group=io.github.kituin\nminecraft_version_name=1.20.1\n")
            config = {"mc-loader": "forge", "mc-version": "1.20", "publish-loaders": "forge",
                      "publish-version": "[1.20,1.20.1]"}
            row, = ci.matrix([config])["include"]
            self.assertEqual(row["file"], "ChatImage-2.0.1+1.20.1+forge.jar")
            self.assertEqual(row["games"], ["1.20", "1.20.1"])
            self.assertEqual(row["java"], "17")
            plugin = ci.ROOT / "bukkit/bukkit-1.16.5"
            plugin.mkdir(parents=True)
            (plugin / "support_version.txt").write_text("[1.16.5,1.20.1,26.2]\n")
            with patch.object(ci, "projects", return_value=["forge-1.20", plugin.name]):
                self.assertEqual(ci.matrix([config])["include"], [row])
                mod, bukkit = ci.matrix([config], include_bukkit=True)["include"]
                self.assertEqual(mod, row)
                self.assertEqual(bukkit["file"], "ChatImage-2.0.1+1.16.5+bukkit.jar")
                self.assertEqual(bukkit["games"], ["1.16.5", "1.20.1", "26.2"])
                self.assertEqual(bukkit["java"], "21")
                self.assertEqual(bukkit["loaders"], ["bukkit", "spigot", "paper"])
            with self.assertRaises(ValueError):
                ci.matrix([config, config])

    def test_compatibility_ranges(self):
        self.assertEqual(ci.game_versions("[1.18,1.18.2]"), ["1.18", "1.18.1", "1.18.2"])
        self.assertEqual(ci.game_versions("[1.21.6,1.21.7,1.21.8]"), ["1.21.6", "1.21.7", "1.21.8"])
        self.assertEqual(ci.game_versions("26.4.1"), ["26.4.1"])
        with self.assertRaises(ValueError):
            ci.game_versions("[1.21.8,1.21.2]")

    @patch.object(ci, "urlopen")
    def test_maven_only_skips_complete_coordinates(self, fetch):
        found = MagicMock()
        found.__enter__.return_value.status = 200
        missing = HTTPError("maven", 404, "Not found", {}, None)
        for results, expected in [([found, found], True), ([missing, missing], False)]:
            fetch.side_effect = results
            self.assertEqual(ci.maven_exists("ChatImage", "2.0.1+1.20.1+forge"), expected)
            self.assertTrue(fetch.call_args.args[0].full_url.endswith("/ChatImage-2.0.1+1.20.1+forge.jar"))
        fetch.side_effect = [found, missing]
        with self.assertRaises(ValueError):
            ci.maven_exists("ChatImage", "2.0.1")
        fetch.side_effect = HTTPError("maven", 503, "Unavailable", {}, None)
        with self.assertRaises(HTTPError):
            ci.maven_exists("ChatImage", "2.0.1")


class Publish(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.row = dict(file="ChatImage-2.0.1+1.20+fabric.jar", version="2.0.1+1.20+fabric",
                        loaders=["fabric", "quilt"], games=["1.20", "1.20.1"])
        self.jar = self.root / self.row["file"]
        with zipfile.ZipFile(self.jar, "w") as jar:
            jar.writestr("io/github/kituin/chatimage/ChatImage.class", b"test")
        self.release = dict(id=123, tag_name="v2.0.1", draft=False, prerelease=True,
                            body="## 更新\n- $HOME\n- \x60echo test\x60\n", assets=[])
        self.index = dict(id=publish.CURSE_ID, files=[dict(name="older.jar")])
        self.asset = dict(id=20, name=self.jar.name, state="uploaded")
        self.env = patch.dict(os.environ, dict(GITHUB_EVENT_NAME="workflow_dispatch", GITHUB_STEP_SUMMARY="",
                                               GITHUB_REPOSITORY="owner/repo", GH_TOKEN="test-gh",
                                               MODRINTH_TOKEN="test-mr", CURSEFORGE_TOKEN="test-cf"))
        self.env.start()
        self.addCleanup(self.env.stop)

    @patch.object(publish, "read_version", return_value="2.0.1")
    @patch.object(publish, "github")
    def test_tag_and_checked_out_commit_must_match(self, github, _version):
        for tag in ("", "v1.4.7", "../master"):
            with self.assertRaises(ValueError):
                publish.release_metadata(tag, "abc", False)
        self.assertFalse(publish.release_metadata("", "abc", True)["prerelease"])
        github.assert_not_called()
        github.side_effect = [self.release, {"sha": "abc"}]
        self.assertEqual(publish.release_metadata("v2.0.1", "abc", False), self.release)
        github.side_effect = [self.release, {"sha": "def"}]
        with self.assertRaises(ValueError):
            publish.release_metadata("v2.0.1", "abc", False)

    def test_duplicate_checks_are_per_platform(self):
        def planned(assets, versions, index):
            return publish.plan_uploads([self.row], dict(self.release, assets=assets), versions, index)[0]
        row = planned([self.asset], [dict(version_number=self.row["version"], files=[])], self.index)
        self.assertFalse(row["github"] or row["modrinth"])
        self.assertTrue(row["curseforge"])
        row = planned([], [], dict(self.index, files=[dict(name=self.jar.name)]))
        self.assertTrue(row["github"] and row["modrinth"])
        self.assertFalse(row["curseforge"])
        for entry in [dict(name=self.jar.name.replace("+", "-")),
                      dict(name="stored.jar", display=self.jar.name)]:
            row = planned([self.asset], [], dict(self.index, files=[entry]))
            self.assertTrue(row["modrinth"])
            self.assertFalse(row["curseforge"])
        receipt = dict(self.asset, label=self.jar.name + " (CurseForge #747)")
        self.assertFalse(planned([receipt], [], self.index)["curseforge"])

    def test_release_and_beta_changelog(self):
        for pre, expected in [(False, "release"), (True, "beta")]:
            mr, cf = publish.metadata(self.row, dict(self.release, prerelease=pre), None)
            self.assertEqual((mr["version_type"], cf["releaseType"]), (expected, expected))
            self.assertEqual(mr["changelog"], self.release["body"])
            self.assertEqual(cf["changelog"], self.release["body"])

    def test_bukkit_has_a_server_only_version_and_no_curseforge_upload(self):
        row = ci.bukkit_row("2.0.1")
        plan = publish.plan_uploads([self.row, row], self.release, [], self.index)
        self.assertTrue(plan[0]["curseforge"])
        self.assertTrue(plan[1]["github"] and plan[1]["modrinth"])
        self.assertFalse(plan[1]["curseforge"])
        mr, cf = publish.metadata(row, self.release, None)
        self.assertIsNone(cf)
        self.assertEqual(mr["environment"], "dedicated_server_only")
        self.assertEqual(mr["version_number"], "2.0.1+1.16.5+bukkit")
        self.assertIn("plugins/", mr["changelog"])
        self.assertTrue(mr["changelog"].endswith(self.release["body"]))
        with self.assertRaisesRegex(ValueError, "Invalid Bukkit plugin"):
            publish.validate_jar(self.jar, row)

    def test_resume_recognizes_a_plugin_added_to_an_older_mod_release(self):
        mod = dict(self.row, mod="2.0.1")
        plugin = ci.bukkit_row(mod["mod"])
        self.assertEqual(publish.resume_rows([mod], self.release), [mod])
        self.release["assets"] = [dict(self.asset, name=plugin["file"])]
        rows = publish.resume_rows([mod], self.release)
        self.assertEqual(rows, [mod, plugin])
        self.assertEqual(publish.resume_rows(rows, self.release), rows)
        version = dict(version_number=plugin["version"], files=[])
        _, item = publish.plan_uploads(rows, self.release, [version], self.index)
        self.assertFalse(item["github"] or item["modrinth"] or item["curseforge"])

    def run_batch(self, dry, rows=None):
        with redirect_stdout(io.StringIO()):
            publish.publish(rows or [self.row], self.release, self.root, dry)

    @patch.object(publish, "request")
    def test_incomplete_or_corrupt_batch_blocks_every_upload(self, request):
        with self.assertRaises(ValueError):
            self.run_batch(False, [self.row, dict(self.row, file="missing.jar")])
        self.jar.write_bytes(b"not a jar")
        with self.assertRaises(zipfile.BadZipFile):
            self.run_batch(False)
        request.assert_not_called()

    def responses(self):
        return [[], self.index, [dict(version=v, version_type="release") for v in self.row["games"]]]

    @patch.object(publish, "request")
    def test_dry_run_only_reads_public_data(self, request):
        request.side_effect = self.responses()
        self.run_batch(True)
        self.assertEqual(request.call_count, 3)
        for call in request.call_args_list:
            self.assertFalse(call.kwargs.get("data"))
            self.assertFalse(call.args[1:2] and call.args[1])

    @patch.object(publish, "request")
    def test_unknown_game_version_aborts_before_first_upload(self, request):
        request.side_effect = self.responses() + [[]]
        with self.assertRaisesRegex(ValueError, "Unknown CurseForge"):
            self.run_batch(False)
        self.assertEqual(request.call_count, 4)

    @patch.object(publish, "request")
    def test_retry_reuses_github_bytes_and_only_posts_missing_platform(self, request):
        self.release["assets"] = [dict(self.asset, label=self.jar.name + " (CurseForge #747)")]
        original = self.jar.read_bytes()
        with zipfile.ZipFile(self.jar, "a") as jar:
            jar.writestr("rebuilt", b"different timestamps")
        request.side_effect = self.responses() + [original, {"id": "mr"}]
        self.run_batch(False)
        download, post = request.call_args_list[-2:]
        self.assertTrue(download.kwargs["binary"])
        self.assertTrue(download.args[0].endswith("releases/assets/20"))
        self.assertEqual(post.args[0], f"{publish.MODRINTH}/version")
        self.assertIn(original, post.kwargs["data"])

    @patch.object(publish, "request")
    def test_absent_credentials_stop_before_any_upload(self, request):
        with patch.dict(os.environ, CURSEFORGE_TOKEN=""), self.assertRaisesRegex(ValueError, "CURSEFORGE_TOKEN"):
            self.run_batch(False)
        request.assert_not_called()

    @patch.object(publish, "request")
    def test_resume_checks_the_release_digest_before_upload(self, request):
        for assets in ([], [dict(self.asset, digest="sha256:bad")]):
            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                publish.publish([self.row], dict(self.release, assets=assets), self.root, False, only="curseforge")
        request.assert_not_called()

    @patch.object(publish, "request")
    def test_resume_uses_only_the_selected_platform_and_original_bytes(self, request):
        data = self.jar.read_bytes()
        self.release["assets"] = [dict(self.asset, digest="sha256:" + hashlib.sha256(data).hexdigest())]
        ids = [dict(name=name, id=i) for i, name in enumerate(["1.20", "1.20.1", "Fabric", "Quilt", "Client", "Server"])]
        request.side_effect = [self.index, ids, {"id": 747}, {}]
        with patch.dict(os.environ, MODRINTH_TOKEN=""), redirect_stdout(io.StringIO()):
            publish.publish([self.row], self.release, self.root, False, only="curseforge")
        self.assertEqual(request.call_count, 4)
        self.assertIn("upload-file", request.call_args_list[2].args[0])
        self.assertIn(data, request.call_args_list[2].kwargs["data"])
        self.assertEqual(request.call_args.kwargs["method"], "PATCH")
        request.reset_mock()
        request.side_effect = [[], self.responses()[2], {"id": "mr"}]
        with patch.dict(os.environ, CURSEFORGE_TOKEN=""), redirect_stdout(io.StringIO()):
            publish.publish([self.row], self.release, self.root, False, only="modrinth")
        self.assertEqual(request.call_count, 3)
        self.assertEqual(request.call_args.args[0], f"{publish.MODRINTH}/version")
        self.assertIn(data, request.call_args.kwargs["data"])

    @patch.object(publish, "request")
    def test_upload_reports_rejection_without_credentials(self, request):
        body = io.BytesIO(b'{"errorMessage":"Invalid game version test-secret"}')
        request.side_effect = HTTPError("upload", 400, "Bad Request", Message(), body)
        with self.assertRaisesRegex(RuntimeError, r"HTTP 400 Invalid game version \[redacted\]") as failure:
            publish.upload("upload", {"X-Api-Token": "test-secret"}, "metadata", {}, self.jar)
        self.assertNotIn("test-secret", str(failure.exception))

    @patch.object(publish, "request")
    def test_wire_payloads_and_retry_receipt(self, request):
        ids = [dict(name=name, id=i) for i, name in enumerate(["1.20", "1.20.1", "Fabric", "Quilt", "Client", "Server"])]
        ids.append(dict(name="1.20", id=17526))
        request.side_effect = self.responses() + [ids, self.asset, {"id": "mr"}, {"id": 747}, {}]
        self.run_batch(False)
        gh, mr, cf, receipt = request.call_args_list[-4:]
        self.assertIn("uploads.github.com/repos/owner/repo/releases/123/assets?name=ChatImage-2.0.1%2B", gh.args[0])
        self.assertEqual(gh.kwargs["data"], self.jar.read_bytes())
        self.assertEqual(mr.args[1]["Authorization"], "test-mr")
        self.assertEqual(cf.args[1]["X-Api-Token"], "test-cf")
        for call, key in ((mr, "data"), (cf, "metadata")):
            header = f"Content-Type: {call.args[1]['Content-Type']}\r\n\r\n".encode()
            msg = BytesParser(policy=policy.default).parsebytes(header + call.kwargs["data"])
            info, jar = msg.iter_parts()
            self.assertEqual(info.get_param("name", header="content-disposition"), key)
            self.assertEqual(info.get_content_type(), "text/plain" if key == "metadata" else "application/json")
            data = json.loads(info.get_payload(decode=True))
            self.assertEqual(data["changelog"], self.release["body"])
            if key == "metadata":
                self.assertEqual(data["gameVersionNames"], ["1.20", "1.20.1", "Fabric", "Quilt", "Client", "Server"])
                self.assertNotIn("gameVersions", data)
            self.assertEqual(jar.get_filename(), self.jar.name)
            self.assertEqual(jar.get_payload(decode=True), self.jar.read_bytes())
        self.assertEqual(receipt.kwargs["method"], "PATCH")
        self.assertIn("CurseForge #747", json.loads(receipt.kwargs["data"])["label"])
