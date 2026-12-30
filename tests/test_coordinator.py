"""Capacity and placement checks using local snapshots only."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from coordinator import assign, LeaseBook
import plan
import worker


def node(name="main", **changes):
    result = dict(name=name, java=[17, 21], graphics=2, memory_mb=16384, disk_mb=32768,
                  identities=["first", "second"], eula=True, server_slots=1, build_slots=1)
    result.update(changes)
    return result


def task(layer, key="one", **fields):
    return dict(task_id=key, layer=layer, java=17, **fields)


class Nodes(unittest.TestCase):
    def test_snapshot_does_not_grant_new_permissions_or_expose_other_fields(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "pool.json"
            path.write_text(json.dumps({"nodes": [node(), {"name": "win-01", "unrelated": "test"}]}))
            primary, child = worker.load_pool(path)
            self.assertTrue(primary["primary"])
            self.assertFalse(child["primary"])
            self.assertFalse(child["eula"])
            self.assertEqual(child["identities"], [])
            self.assertNotIn("unrelated", child)
        with patch("worker.mc_eula.accepted", return_value=False), patch("worker.installed_jdks", return_value={17: 1}):
            local = worker.local_node()
            self.assertEqual(local["java"], [17])
            self.assertFalse(local["eula"])
            self.assertEqual(local["identities"], [])

    def test_invalid_snapshots_rejected(self):
        for nodes in ([], [node(), node("MAIN")], [node(eula="true")], [node(identities=["a", "A"])],
                      [node(java=["17"])], [node(graphics=-1)], [node("..\\bad")],
                      [node(primary=True), node("win", primary=True)]):
            with self.subTest(nodes=nodes), self.assertRaises(ValueError):
                worker.validate_nodes(nodes)


class Placement(unittest.TestCase):
    def test_one_and_two_nodes_same_matrix_without_duplicate_tasks(self):
        batch = plan.matrix(targets=["forge-1.20"], catalog={})["tasks"]
        expected = {j["task_id"] for j in batch}
        local = assign(batch, [node()])
        split = assign(batch, [node(graphics=1, identities=["first"]),
                               node("win", graphics=1, identities=["second"], eula=False)], placement="split")
        for records in (local, split):
            self.assertEqual(set(records), expected)
            self.assertTrue(all(r["status"] == "READY" for r in records.values()))
        for item in batch:
            key = item["task_id"]
            if item["layer"] == "L4":
                self.assertEqual(split[key]["roles"], {"A": "main", "server": "main", "B": "win"})
                self.assertEqual(split[key]["identities"], {"A": "first", "B": "second"})
                self.assertGreaterEqual(split[key]["start"], split[item["server_task_id"]]["end"])
                self.assertEqual(set(local[key]["roles"].values()), {"main"})

    def test_split_never_falls_back_to_local_or_shared_identity(self):
        group = [task("L4")]
        failures = (
            ([node()], "separate"),
            ([node(), node("win", graphics=0)], "B on win"),
            ([node(identities=["a"]), node("win", identities=["A"])], "distinct"),
            ([node(eula=False), node("win")], "server on main"),
            ([node(), node("win", java=[21])], "B on win: missing Java 17"),
        )
        for nodes, reason in failures:
            with self.subTest(reason=reason):
                result = assign(group, nodes, placement="split")["one"]
                self.assertEqual(result["status"], "BLOCKED")
                self.assertIn(reason, result["reason"])
                self.assertEqual(result["roles"], {})

    def test_atomic_reservation_checks_aggregate_slots_and_budgets(self):
        group = [task("L4", server_java=21)]
        for n, field in ((node(java=[17]), "server on main: missing Java 21"),
                         (node(memory_mb=4096), "memory_mb"), (node(graphics=1), "graphics"),
                         (node(disk_mb=4096), "disk_mb"), (node(server_slots=0), "server_slots")):
            self.assertIn(field, assign(group, [n])["one"]["reason"])
        granted = assign(group, [node()], jobs=1)["one"]
        self.assertEqual(granted["resources"]["main"]["jobs"], 1)
        self.assertEqual(granted["resources"]["main"]["graphics"], 2)

    def test_identity_serial_and_parallelism(self):
        two = [task("L2", "a", estimated_seconds=3), task("L2", "b", estimated_seconds=9)]
        for pool, jobs in (([node()], 1), ([node(identities=["first"]), node("win", identities=["first"])], 2)):
            schedule = assign(two, pool, jobs=jobs)
            self.assertEqual(schedule["b"]["start"], 0)
            self.assertEqual(schedule["a"]["start"], 9)
        for pool, jobs in (([node()], 2), ([node(), node("win")], 1)):
            schedule = assign(two, pool, jobs=jobs)
            self.assertEqual(schedule["a"]["start"], 0)
            self.assertNotEqual(schedule["a"]["identities"]["A"], schedule["b"]["identities"]["A"])

    def test_server_does_not_require_graphics_and_client_does_not_require_eula(self):
        group = [task("L2", "client"), task("L3", "server")]
        result = assign(group, [node(graphics=0, identities=[]), node("win", eula=False)])
        self.assertEqual(result["server"]["roles"], {"server": "main"})
        self.assertEqual(result["client"]["roles"], {"A": "win"})
        self.assertEqual(result["server"]["start"], result["client"]["start"])

    def test_singleplayer_identity_exemption_does_not_extend_to_network(self):
        result = assign([task("L2", "dev", singleplayer=True), task("L4", "net", singleplayer=True)],
                        [node(identities=[])])
        self.assertEqual(result["dev"]["status"], "READY")
        self.assertEqual(result["dev"]["identities"], {})
        self.assertEqual(result["net"]["status"], "BLOCKED")

    def test_unplaceable_server_only_blocks_its_own_group(self):
        batch = [task("L3", "s", server_memory_mb=1024 * 1024), task("L4", "pair", server_task_id="s"),
                 task("L2", "independent")]
        result = assign(batch, [node()])
        self.assertIn("server task s blocked", result["pair"]["reason"])
        self.assertEqual(result["independent"]["start"], 0)

    def test_jobs_independent_of_build_and_server_slot_limits(self):
        batch = [task("L1", "build1"), task("L1", "build2"), task("L3", "server1"), task("L3", "server2")]
        result = assign(batch, [node()], jobs=4)
        self.assertEqual([result[key]["start"] for key in ("build1", "build2", "server1", "server2")], [0, 1, 0, 1])
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            assign(batch + batch, [node()])

    def test_windows_can_run_independent_tasks_then_take_b_while_next_job_waits(self):
        batch = [task("L3", "s", estimated_seconds=2), task("L4", "net", server_task_id="s", estimated_seconds=4),
                 task("L2", "first", estimated_seconds=3), task("L2", "second", estimated_seconds=1)]
        result = assign(batch, [node(), node("win", eula=False)], placement="split")
        self.assertGreaterEqual(result["net"]["start"], result["s"]["end"])
        self.assertGreaterEqual(result["net"]["start"], result["first"]["end"])
        self.assertGreaterEqual(result["second"]["start"], result["net"]["end"])


class LeaseRecovery(unittest.TestCase):
    def setUp(self):
        self.now = 0
        self.book = LeaseBook(10, lambda: self.now)
        self.group = assign([task("L4")], [node(), node("win")], placement="split")["one"]
        self.lease = self.book.issue("plan", "one", 1, self.group)

    def send(self, role, data=b"frame", path="frames/test.png"):
        return self.book.evidence(self.lease, self.group["roles"][role], role, path,
                                  data, len(data), hashlib.sha256(data).hexdigest())

    def finish(self, role, complete=True, released=True):
        self.book.finish(self.lease, self.group["roles"][role], role,
                         complete=complete, exit_code=0, released=released)

    def test_offline_leases_are_exclusive_only_on_their_host(self):
        pair = task("L4", authentication="offline")
        main, other = [assign([pair], [node(name)], whole_node=True)["one"] for name in ("main", "win")]
        self.assertEqual(main["identities"], other["identities"])
        first = self.book.issue("offline", "a", 1, main)
        self.book.issue("offline", "b", 1, other)
        with self.assertRaisesRegex(ValueError, "not been released"):
            self.book.issue("offline", "c", 1, main)
        with self.assertRaisesRegex(ValueError, "same node"):
            self.book.issue("offline", "c", 1, dict(main, identity_node="elsewhere"))
        for role in main["roles"]:
            self.book.finish(first, "main", role, complete=False, exit_code=1, released=True)
        self.book.issue("offline", "c", 1, main)

    def test_account_leases_stay_global_even_for_local_player_names(self):
        book = LeaseBook(10)
        for host, alias in (("main", "ChatImageA"), ("win", "chatimagea")):
            assignment = assign([task("L2")], [node(host, identities=[alias])])["one"]
            if host == "main":
                book.issue("plan", "a", 1, assignment)
            else:
                with self.assertRaisesRegex(ValueError, "not been released"):
                    book.issue("plan", "b", 1, assignment)

    def test_expired_worker_keeps_reservation_and_late_result_is_isolated(self):
        self.now = 5
        self.assertTrue(self.book.renew(self.lease, "main"))
        self.now = 10
        self.assertFalse(self.book.renew(self.lease, "win"))
        self.assertIn("win", self.book.snapshot(self.lease)["reason"])
        self.finish("A")
        self.finish("server")
        with self.assertRaisesRegex(ValueError, "not been released"):
            self.book.issue("plan", "one", 2, self.group)
        self.finish("B")
        current = self.book.issue("plan", "one", 2, self.group)
        self.assertFalse(self.send("B"))
        self.assertEqual(self.book.snapshot(current)["evidence"], {})
        self.assertEqual(self.book.late[0]["lease"], self.lease)

    def test_early_zero_exit_fails_whole_group(self):
        self.finish("B", complete=False)
        self.assertEqual(self.book.snapshot(self.lease)["state"], "FAILED")
        self.assertFalse(self.book.renew(self.lease, "main"))
        with self.assertRaisesRegex(ValueError, "Attempt already"):
            self.book.issue("plan", "one", 1, self.group)

    def test_resumed_transfers_deduplicate_by_role_and_path(self):
        for role in ("A", "B", "server"):
            self.assertTrue(self.send(role))
            self.assertTrue(self.send(role))
            self.finish(role)
        row = self.book.snapshot(self.lease)
        self.assertEqual(row["state"], "COMPLETE")
        self.assertEqual(sum(map(len, row["evidence"].values())), 3)

    def test_missing_conflicting_or_misrouted_evidence_cannot_complete(self):
        for path in ("../outside", "C:\\outside", "/outside", "frames/../log", "./file"):
            with self.subTest(path=path), self.assertRaisesRegex(ValueError, "path"):
                self.send("B", path=path)
        with self.assertRaisesRegex(ValueError, "role"):
            self.book.evidence(self.lease, "main", "B", "result", b"", 0, "")
        with self.assertRaisesRegex(ValueError, "mismatch"):
            self.book.evidence(self.lease, "win", "B", "result", b"", 0, "a" * 64)
        self.assertTrue(self.send("B"))
        self.assertFalse(self.send("B", data=b"different"))
        self.assertEqual(self.book.snapshot(self.lease)["state"], "FAILED")

    def test_zero_evidence_and_unconfirmed_release_are_failures(self):
        self.finish("A", released=False)
        self.assertIn("Missing evidence", self.book.snapshot(self.lease)["reason"])
        self.assertNotIn("A", self.book.snapshot(self.lease)["released"])


if __name__ == "__main__":
    unittest.main()
