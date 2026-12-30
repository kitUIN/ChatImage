"""Evidence integrity, retries and release-scope accounting."""
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest

from artifacts import fingerprint
from mc_project import write_json
import report
from acceptance import shard_tasks
from release_run import restore


class Reports(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.task = dict(task_id="L3-abc", layer="L3", cases=["S01", "S02"], status="READY",
                         target="forge-1.20", runtime_mc="1.20.1", server="forge", profile=None,
                         loader_version="47.4.32", server_build="47.4.32", java=17, exempt={}, sha256="a" * 64)
        frozen = {"tasks": [self.task], "kind": "server"}
        self.plan = {"frozen": frozen, "plan_id": fingerprint(frozen)}
        self.session = "20261229-120000-1234abcd"

    def record(self, case, attempt=1, status="PASS", marker=751, session=None):
        row = dict(plan_id=self.plan["plan_id"], task_id=self.task["task_id"], case_id=case,
                   attempt=attempt, session_id=session or self.session)
        folder = self.root / "evidence" / row["task_id"] / case / str(attempt)
        (folder / "server").mkdir(parents=True)
        write_json(folder / "session.json", dict(row, task=self.task))
        if status == "PASS":
            steps = ["startup", "list"]
            if case == "S01":
                steps.extend(["create-marker", "write-marker"])
            steps.extend(["read-marker", "stop"])
            observed = dict(exit_code=0, sha256=self.task["sha256"], step="complete", restart=case == "S02",
                            control=False, status=dict(name="1.20.1", protocol=763), java=17, marker=marker,
                            loader="47.4.32", classes={"entry": "release", "packet": "release"},
                            events=[dict(type=item) for item in steps])
            write_json(folder / "observed.json", observed)
            write_json(folder / "server/server.json", observed)
            for log in ("console", "classes"):
                (folder / f"server/{log}.log").write_text(log)
        row.update(status=status, files=report.inventory(folder))
        write_json(folder / "result.json", row)
        return row

    def shard(self, *rows):
        return self.root, dict(plan_id=self.plan["plan_id"], results=list(rows))

    def test_count_once_and_require_digests_on_merge(self):
        a, b = self.shard(self.record("S01")), self.shard(self.record("S02"))
        result = report.merge(self.plan, [b, a])
        self.assertEqual({"PASS": 2}, result["counts"])
        self.assertTrue(result["selected_passed"])
        with self.assertRaisesRegex(ValueError, "duplicate"):
            report.merge(self.plan, [a, b, b])
        with self.assertRaisesRegex(ValueError, "Missing"):
            report.merge(self.plan, [a])
        (self.root / "evidence/L3-abc/S02/1/server/classes.log").write_text("changed")
        with self.assertRaisesRegex(ValueError, "changed evidence"):
            report.merge(self.plan, [a, b])

    def test_same_world_and_session_required(self):
        a = self.shard(self.record("S01"))
        b = self.shard(self.record("S02", marker=752))
        with self.assertRaisesRegex(ValueError, "world"):
            report.merge(self.plan, [a, b])
        c = self.shard(self.record("S01", 2), self.record("S02", 2, session="20261229-120001-ffffffff"))
        with self.assertRaisesRegex(ValueError, "world"):
            report.merge(self.plan, [c])

    def test_unstable_failure_survives_successful_retry(self):
        first = self.shard(self.record("S01", status="FAIL"), self.record("S02", status="NOT_RUN"))
        second = self.shard(self.record("S01", 2), self.record("S02", 2))
        result = report.merge(self.plan, [second, first])
        self.assertEqual(result["counts"], {"FAIL": 1, "PASS": 1})
        self.assertEqual(result["unstable"], [["L3-abc", "S01"]])
        self.assertEqual(result["attempts"], 4)
        self.assertFalse(result["selected_passed"])

    def test_missing_evidence_cannot_pass_or_be_waived(self):
        row = self.record("S01", status="BLOCKED")
        other = self.record("S02", status="NOT_RUN")
        self.assertFalse(report.merge(self.plan, [self.shard(row, other)])["selected_passed"])
        for status in ("PASS", "NO_STABLE", "N/A"):
            with self.subTest(status=status), self.assertRaises(ValueError):
                report.merge(self.plan, [self.shard(dict(row, status=status), other)])

    def test_cross_plan_results_are_rejected(self):
        root, shard = self.shard(self.record("S01"), self.record("S02"))
        with self.assertRaisesRegex(ValueError, "different plan"):
            report.merge(self.plan, [(root, dict(shard, plan_id="another"))])
        drift = deepcopy(self.plan)
        drift["frozen"]["tasks"][0]["sha256"] = "b" * 64
        with self.assertRaisesRegex(ValueError, "Plan fingerprint"):
            report.merge(drift, [(root, shard)])

    def test_resume_copies_only_checked_attempts(self):
        early = self.record("S01")
        _, shard = self.shard(early, self.record("S02", status="BLOCKED"))
        report_path = self.root / "partial.json"
        write_json(report_path, shard)
        restored = {"results": []}
        batch = dict(self.plan, assigned=["L3-abc"])
        dest = self.root / "retry"
        latest = restore(batch, report_path, dest, restored)
        self.assertEqual("BLOCKED", latest["L3-abc", "S02"]["status"])
        self.assertEqual(report.merge(batch, [(dest, dict(restored, plan_id=batch["plan_id"]))])["counts"],
                         {"PASS": 1, "BLOCKED": 1})
        (self.root / "evidence/L3-abc/S01/1/observed.json").unlink()
        with self.assertRaisesRegex(ValueError, "changed evidence"):
            restore(batch, report_path, self.root / "bad", {"results": []})

    def test_partial_reports_do_not_claim_full_coverage(self):
        result = report.merge(self.plan, [self.shard(self.record("S01"))], partial=True)
        self.assertEqual(result["incomplete"], 1)
        self.assertTrue(result["shard_passed"])
        self.assertFalse(result["selected_passed"])

    def test_balanced_shards_respect_server_dependencies(self):
        tasks = [self.task, dict(task_id="L4-one", server_task_id="L3-abc", cases=["N01"]),
                 dict(task_id="L3-other", cases=["S01", "S02"])]
        shards = [set(shard_tasks(tasks, f"{i}/2")) for i in (1, 2)]
        self.assertIn({"L3-abc", "L4-one"}, shards)
        self.assertEqual(set.union(*shards), {t["task_id"] for t in tasks})
        self.assertFalse(set.intersection(*shards))
        for invalid in ("0/1", "1/3", "2/1", "1"):
            with self.assertRaises(ValueError):
                shard_tasks(tasks, invalid)
