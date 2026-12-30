"""Exercise the actual cross-process queue with temporary shares. Never launch Minecraft."""
from copy import deepcopy
import json
import multiprocessing
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import artifacts
from mc_project import read_state, write_json
import node_pool as pool
import report


def _fixture_group(job, config, ticket, root):
    """Use an explicit diagnostic result, never a fake PASS or a test-only CLI command."""
    rows = []
    for case in job["cases"]:
        path = root / "evidence" / job["task_id"] / case / str(job["attempt"])
        path.mkdir(parents=True)
        identity = dict(task_id=job["task_id"], case_id=case, attempt=job["attempt"], node=job["node"],
                        plan_id=job["batch"]["plan_id"], session_id="20260101-000000-12345678")
        write_json(path / "session.json", identity)
        (path / "test input.txt").write_text("fixture", encoding="ascii")
        row = dict(identity, status="BLOCKED", observed="No game in test", files=report.inventory(path))
        write_json(path / "result.json", row)
        rows.append(row)
    return rows


def _worker(config):
    pool.LOCAL = config.parent
    raise SystemExit(pool.serve(config, once=True, timeout=15, execute=_fixture_group))


class PoolTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        local = patch.object(pool, "LOCAL", self.root)
        local.start()
        self.addCleanup(local.stop)
        (self.root / "pools").mkdir()
        (self.root / "share").mkdir()
        self.secret = self.root / "win.key"
        self.secret.write_bytes(b"k" * 32)
        self.settings = dict(share="../share", keys={"win": "../win.key"}, claim_s=8, lease_s=8, timeout_s=20)
        self.config = self.root / "worker.json"
        self.worker = dict(pool="lab", name="win", key="win.key", share="share",
                           targets=["forge-1.20"], layers=["L2"])
        write_json(self.config, self.worker)
        write_json(self.root / "pools/lab.json", self.settings)
        self.output = self.root / "report"
        self.output.mkdir()
        self.source = self.root / "artifacts.json"
        self.jar = self.root / "jars/release.jar"
        self.jar.parent.mkdir()
        self.jar.write_bytes(b"frozen bytes")
        sha = pool._hash(self.jar)
        entry = dict(file=self.jar.name, sha256=sha, size=self.jar.stat().st_size)
        self.cases = ["boot", "world"]
        self.task = dict(task_id="L2-123", layer="L2", target="forge-1.20", profile="minimal", server=None,
                         runtime_mc="1.20.1", loader_version="47.4.32", server_build=None,
                         sha256=sha, cases=self.cases, sessions=[self.cases], status="READY", exempt={})
        frozen = dict(kind="client", placement="local", artifacts={"forge-1.20": entry}, tasks=[self.task],
                      runner="a" * 64)
        self.batch = dict(frozen=frozen, plan_id=artifacts.fingerprint(frozen), assigned=[self.task["task_id"]],
                          sessions=[dict(task_id=self.task["task_id"], node="win", cases=self.cases, ready=True)])
        self.job = dict(node="win", pool="lab", batch=self.batch, task_id=self.task["task_id"],
                        cases=list(self.cases), attempt=1, offline=True, lease_s=5)
        self.ticket = self.root / ("a" * 32)
        self.ticket.mkdir()

    def dispatch(self):
        return pool.dispatch("lab", "win", self.batch, self.task, self.cases, 1, self.output, self.source, True)

    def test_live_two_process_claim_and_signed_evidence(self):
        child = multiprocessing.get_context("spawn").Process(target=_worker, args=(self.config,))
        child.start()
        try:
            rows = self.dispatch()
            child.join(10)
            self.assertEqual(0, child.exitcode)
        finally:
            if child.is_alive():
                child.terminate()
                child.join(10)
            child.close()
        self.assertEqual([row["case_id"] for row in rows], self.cases)
        self.assertEqual({row["node"] for row in rows}, {"win"})
        self.assertEqual({row["status"] for row in rows}, {"BLOCKED"})
        self.assertEqual((self.output / "evidence/L2-123/boot/1/test input.txt").read_bytes(), b"fixture")
        queue = self.root / "share/chatimage-v1/lab/win"
        ticket, = queue.iterdir()
        self.assertTrue((ticket / "claimed").is_dir())
        self.assertTrue((ticket / "closed.json").is_file())
        self.assertEqual([], list(pool._pending(queue, self.secret.read_bytes(), set())))
        self.assertEqual(b"frozen bytes", (ticket / "release.jar").read_bytes())
        self.assertFalse(pool._handle(ticket, self.secret.read_bytes(), self.job, self.worker, _fixture_group))

    def test_malformed_plan_unauthorized_target_and_runner_drift(self):
        self.assertIs(pool._task(self.job), self.task)
        for field, value in (("cases", ["boot"]), ("node", "other"), ("attempt", 0),
                             ("offline", "true"), ("task_id", "../escape")):
            with self.subTest(field=field), self.assertRaises(ValueError):
                pool._task(dict(self.job, **{field: value}))
        with self.assertRaisesRegex(ValueError, "allowlist"):
            pool._stage(self.job, dict(self.worker, targets=[]), self.ticket, self.output)
        with self.assertRaisesRegex(ValueError, "Unapproved"):
            pool._stage(self.job, dict(self.worker, plan_ids=["a" * 64]), self.ticket, self.output)
        with self.assertRaisesRegex(ValueError, "runner"):
            pool._stage(self.job, self.worker, self.ticket, self.output)
        drift = deepcopy(self.job)
        drift["batch"]["frozen"]["tasks"][0]["profile"] = "other"
        with self.assertRaisesRegex(ValueError, "plan"):
            pool._task(drift)
        self.assertFalse(list(self.output.iterdir()))

    def test_stale_and_forged_messages_rejected(self):
        key = self.secret.read_bytes()
        pool._send(self.ticket, key, "grant", nonce="fresh", beat=1)
        message = self.ticket / "grant.json"
        with self.assertRaisesRegex(ValueError, "signature"):
            pool._receive(self.ticket, b"w" * 32, "grant")
        other = self.root / ("b" * 32)
        other.mkdir()
        (other / message.name).write_bytes(message.read_bytes())
        with self.assertRaisesRegex(ValueError, "ticket"):
            pool._receive(other, key, "grant")
        envelope = read_state(message)
        envelope["data"]["body"]["nonce"] = "spoof"
        write_json(message, envelope)
        with self.assertRaisesRegex(ValueError, "signature"):
            pool._receive(self.ticket, key, "grant")

    def test_bad_request_does_not_starve_a_legitimate_worker(self):
        key = self.secret.read_bytes()
        other = self.root / ("b" * 32)
        other.mkdir()
        pool._send(self.ticket, b"w" * 32, "request", **self.job)
        pool._send(other, key, "request", **self.job)
        rejected = set()
        self.assertEqual([(other, self.job)], list(pool._pending(self.root, key, rejected)))
        self.assertEqual(rejected, {self.ticket})
        pool._send(self.ticket, key, "request", **self.job)
        self.assertEqual([(other, self.job)], list(pool._pending(self.root, key, rejected)))

    def test_unclaimed_timeout_and_lease_deadline(self):
        key = self.secret.read_bytes()
        with patch.object(pool.time, "monotonic", side_effect=[0, 4]):
            with self.assertRaisesRegex(ValueError, "did not claim"):
                pool._await_reply(self.ticket, key, self.job, self.output, 3, 30)
        pool._send(self.ticket, key, "worker", nonce="a" * 32, beat=1)
        with patch.object(pool.time, "monotonic", side_effect=[0, 31]):
            with self.assertRaisesRegex(ValueError, "timeout"):
                pool._await_reply(self.ticket, key, self.job, self.output, 3, 30)

    def test_lease_expiry_and_stale_results_cannot_turn_green(self):
        key = self.secret.read_bytes()
        pool._send(self.ticket, key, "worker", nonce="a" * 32, beat=1)
        pool._send(self.ticket, key, "reply", nonce="b" * 32, results=[])
        with self.assertRaisesRegex(ValueError, "Expired"):
            pool._await_reply(self.ticket, key, self.job, self.output, 3, 10)
        (self.ticket / "reply.json").unlink()
        with patch.object(pool.time, "monotonic", side_effect=[1, 1, 7]), patch.object(pool.time, "sleep"):
            with self.assertRaisesRegex(ValueError, "Lost worker lease"):
                pool._await_reply(self.ticket, key, self.job, self.output, 3, 10)
        self.assertFalse(list(self.output.iterdir()))

    def test_tampered_or_missing_evidence_rejected_before_import(self):
        agent = self.root / "agent"
        rows = _fixture_group(self.job, self.worker, self.ticket, agent)
        response = pool._pack(self.job, rows, agent, self.ticket)
        for replacements in (dict(node="other"), dict(attempt=2), dict(plan_id="a"*64)):
            with self.assertRaisesRegex(ValueError, "Wrong"):
                list(pool._rows(self.job, [dict(row, **replacements) for row in rows]))
        with self.assertRaisesRegex(ValueError, "Missing or duplicate"):
            list(pool._rows(self.job, [rows[0], rows[0]]))
        with self.assertRaisesRegex(ValueError, "digest mismatch"):
            pool._collect(self.ticket, dict(response, sha256="0" * 64), self.job, self.output)
        with self.assertRaisesRegex(ValueError, "mismatch"):
            pool._verify(self.job, [dict(row, status="PASS") for row in rows], agent)
        self.assertFalse((self.output / "evidence").exists())

    def test_reject_archive_traversal(self):
        for name in ("../bad", "/absolute", r"..\outside", "C:/out", "test.txt:alternate", "CON.txt", "a//b"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                pool._relative(name)
        rows = _fixture_group(self.job, self.worker, self.ticket, self.root / "agent")
        payload = self.ticket / "evidence.zip"
        with zipfile.ZipFile(payload, "x") as zipped:
            zipped.writestr("../spoof", "nothing")
        response = dict(results=rows, size=payload.stat().st_size, sha256=pool._hash(payload))
        with self.assertRaisesRegex(ValueError, "archive"):
            pool._collect(self.ticket, response, self.job, self.output)
        self.assertFalse((self.output / "spoof").exists())

    def test_config_and_release_digest_before_dispatch(self):
        self.assertTrue(pool.enabled("lab"))
        write_json(self.root / "pools/static.json", {"nodes": []})
        self.assertFalse(pool.enabled("static"))
        self.assertFalse(pool.enabled(None))
        with self.assertRaises(ValueError):
            pool.enabled("..")
        self.jar.write_bytes(b"frozen byte?")
        with self.assertRaisesRegex(ValueError, "digest mismatch"):
            self.dispatch()
        with self.assertRaisesRegex(ValueError, "outside"):
            pool._connection(self.config, self.worker, "lab", "win", "share/key")
