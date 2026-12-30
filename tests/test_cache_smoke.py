"""Runner checks only. The in-game scenarios provide the actual preview evidence."""
from contextlib import closing
from http.client import HTTPConnection
from importlib.util import find_spec
from pathlib import Path
import tempfile
import unittest
from urllib.parse import urlsplit

import mc
import mc_project
import mc_run


class CacheDrivers(unittest.TestCase):
    def test_scenario_and_source_isolation(self):
        args = mc.parser().parse_args(["test", "forge-1.20", "--scenario", "history", "attachment"])
        self.assertEqual(args.scenario, ["history", "attachment"])
        roots = {}
        for name in ("chat", "media", *args.scenario):
            role = "smoke-" + name
            self.assertIn(role, mc_project.INSTANCES)
            roots[name] = mc_run.driver_path("forge-1.20", role)
            driver = "ChatImageCacheSmoke.java" if name in args.scenario else "ChatImageSmoke.java"
            self.assertTrue((roots[name] / driver).is_file())
        self.assertEqual(roots["chat"], roots["media"])
        self.assertEqual(roots["history"], roots["attachment"])
        self.assertFalse(roots["chat"].is_relative_to(roots["history"]))
        self.assertFalse(roots["history"].is_relative_to(roots["chat"]))


@unittest.skipUnless(find_spec("PIL"), "Install Pillow for the image fixtures")
class CacheFixtures(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.folder = self.root / "20260201-140000-1234abcd"
        self.folder.mkdir()

    def scenario(self, name):
        from mc_cache import cache_scenario

        info = {"instance": "smoke-" + name, "module": str(self.root / name)}
        return cache_scenario(name, info, self.folder)

    def test_history_server_refuses_second_download(self):
        with self.scenario("history") as url:
            endpoint = urlsplit(url)
            self.assertEqual(endpoint.hostname, "127.0.0.1")
            for name, status in (("A", 200), ("B", 200), ("A", 410)):
                with closing(HTTPConnection(endpoint.hostname, endpoint.port, timeout=5)) as client:
                    client.request("GET", endpoint.path + name + ".png")
                    with client.getresponse() as response:
                        self.assertEqual(response.status, status)
                        response.read()
        requests = mc_project.read_state(self.folder / "requests.json")
        self.assertEqual(requests, ["A", "B", "repeated-or-unexpected"])

    def test_attachment_key_is_not_a_drive_letter(self):
        from mc_cache import attachment_result

        with self.scenario("attachment") as url:
            self.assertEqual(url, "")
        source = self.folder / "input 1234abcd, upload.png"
        self.assertGreater(source.stat().st_size, 30000)
        key = "ci://" + "a" * 32 + ".png"
        path = self.folder / "smoke-attachment.log"
        for prefix, safe in (("", True), ("D:/private/", False), ("file:///private/", False)):
            log = (f"ATTACHMENT_SUBMITTED {key}\n"
                   f"[CHAT] <Player> {prefix}[[CICode,url={key},name=Attachment-1234abcd]]\n")
            path.write_text(log, encoding="utf-8")
            result = attachment_result(self.folder, 0, path, log)
            self.assertEqual(result["checks"]["chat_has_only_opaque_attachment"], safe)
            self.assertFalse(result["passed"])  # No transfer or framebuffer evidence.
