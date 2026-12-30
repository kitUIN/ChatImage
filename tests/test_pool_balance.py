"""Replay the 61-pair workload with synthetic ready tasks and no game processes."""
from collections import Counter
from threading import Barrier, Lock
from types import SimpleNamespace
import unittest

import coordinator
import scheduling


def node(name, graphics=3, servers=1):
    return dict(name=name, primary=name == "main", java=[17], memory_mb=16384, disk_mb=32768,
                graphics=graphics, server_slots=servers, eula=True, identities=[])


def sessions(nodes, pairs, jobs=3):
    tasks = []
    for i in range(pairs):
        for layer, cases in (("L2", "boot world chat commands media gif history attachment"),
                             ("L3", "S01 S02"), ("L4", "N01 N02 N03 N04 N05 N06 R01")):
            task = dict(layer=layer, task_id=f"{layer}-{i}", cases=cases.split(), java=17,
                        singleplayer=layer == "L2", authentication="offline",
                        status="READY", exempt={}, driver_gaps=[])
            if layer == "L4":
                task["server_task_id"] = f"L3-{i}"
            task["sessions"] = scheduling.groups(task, "full")
            tasks.append(task)
    allocation = coordinator.assign(tasks, nodes, jobs=jobs, whole_node=True)
    args = SimpleNamespace(placement="local", jobs=jobs)
    groups = scheduling.plan_sessions(tasks, nodes, allocation, args, live=True)
    # As in release_run.execute, dispatch is gated by the actual S02 verdict.
    for group in groups:
        if group["task_id"].startswith("L4-"):
            group["requires"] = "L3-" + group["task_id"][3:]
    return groups


class PoolBalance(unittest.TestCase):
    def test_full_matrix_shares_offline_work_evenly(self):
        for jobs in (2, 3):
            with self.subTest(jobs=jobs):
                groups = sessions([node("main", jobs), node("win-01", jobs)], 61, jobs)
                self.assertTrue(all(group["ready"] for group in groups))
                ends = {g["task_id"]: g["end"] for g in groups if "S02" in g["cases"]}
                pairs = [g for g in groups if "requires" in g]
                self.assertCountEqual([(g["task_id"], g["cases"][0]) for g in pairs],
                                      [(f"L4-{i}", case) for i in range(61) for case in ("N01", "R01")])
                self.assertEqual(Counter(g["node"] for g in pairs), {"main": 61, "win-01": 61})
                for g in pairs:
                    self.assertGreaterEqual(g["start"], ends[g["requires"]])
                    self.assertEqual(g["roles"], dict.fromkeys(("server", "A", "B"), g["node"]))
                    self.assertEqual(g["identities"], coordinator.LOCAL_PLAYERS)

    def test_concurrent_workers_serialize_their_own_pair_after_server_passes(self):
        # Enough graphics and server slots to admit two pairs on the same
        # machine. Only the offline player reservation should prevent that.
        nodes = [node("main", 4, 2), node("win-01", 4, 2)]
        groups = sessions(nodes, 2)
        pairs = [g for g in groups if "requires" in g]
        self.assertEqual(Counter(g["node"] for g in pairs), {"main": 2, "win-01": 2})
        self.assertEqual(len({(g["node"], g["start"]) for g in pairs}), 4)
        gate = Barrier(2, timeout=5)
        mutex = Lock()
        active, passed = set(), set()
        completed = Counter()

        def run(group, ready):
            if "requires" in group:
                self.assertTrue(ready)
                name = group["node"]
                with mutex:
                    self.assertIn(group["requires"], passed)
                    self.assertNotIn(name, active)
                    active.add(name)
                gate.wait()
                with mutex:
                    active.remove(name)
                    completed[name] += 1
            return [dict(task_id=group["task_id"], case_id=c, status="PASS") for c in group["cases"]]

        def save(rows):
            with mutex:
                passed.update(r["task_id"] for r in rows if r["case_id"] == "S02")

        scheduling.parallel(groups, nodes, 3, run, save)
        self.assertEqual(completed, {"main": 2, "win-01": 2})

    def test_resources_cannot_be_pooled_to_split_the_pair(self):
        for primary, eligible in ((node("main"), True), (node("main", servers=0), False)):
            groups = sessions([primary, node("win-01", graphics=1)], 2)
            for group in groups:
                if "requires" in group:
                    self.assertEqual(group["ready"], eligible)
                    self.assertEqual(set(group["roles"].values()), {"main"} if eligible else set())
