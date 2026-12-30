"""Offline authentication, resource checks and process supervision without a game."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, patch

import acceptance
import coordinator
import mc
import mc_project
import mc_run
import multiplayer
import worker


TARGET = "forge-1.20"
LOCAL = dict(name="local", primary=True, os="Windows", arch="AMD64", java=[17], graphics=2,
             memory_mb=8192, disk_mb=16384, identities=[], eula=True)


class OfflinePlan(unittest.TestCase):
    def plan(self, *options, node=LOCAL):
        args = mc.parser().parse_args(["server-test", "--target", TARGET, "--mc", "1.20.1",
                                       "--server", "forge", "--suite", "network", "--plan", *options])
        entry = dict(file="test.jar", sha256="a" * 64, build_mc="1.20.1",
                     constraints={"minecraft": "[1.20,1.20.1]", "loader": "[47,)"})
        with patch.object(acceptance.plan, "projects", return_value={TARGET: set()}), \
                patch.object(acceptance.artifacts, "load", return_value={TARGET: entry}), \
                patch.object(acceptance, "runner_fingerprint", return_value="b" * 64), \
                patch.object(worker, "local_node", return_value=node) as local, \
                patch.object(multiplayer.client, "supports", return_value=True), \
                patch("subprocess.Popen", side_effect=AssertionError("unexpected process")), \
                patch("socket.create_connection", side_effect=AssertionError("unexpected network")):
            plan = acceptance.make_plan(args, None)
        if args.pool:
            local.assert_not_called()
        else:
            local.assert_called_once_with(multiplayer=True)
        return plan

    def test_network_without_accounts_and_with_or_without_cached_dependencies(self):
        default = self.plan()
        cached = self.plan("--offline")
        self.assertEqual(default, cached)
        server, pair = default["frozen"]["tasks"]
        self.assertEqual(server["authentication"], "offline")
        self.assertEqual(pair["authentication"], "offline")
        self.assertEqual(pair["server_task_id"], server["task_id"])
        self.assertEqual(pair["cases"], list(multiplayer.NETWORK))
        self.assertEqual(pair["driver_gaps"], [])
        slot = default["allocation"][pair["task_id"]]
        self.assertEqual(slot["status"], "READY")
        self.assertEqual(slot["roles"], {"server": "local", "A": "local", "B": "local"})
        self.assertEqual(slot["identities"], {"A": "ChatImageA", "B": "ChatImageB"})
        self.assertEqual(slot["resources"]["local"]["graphics"], 2)

    def test_no_display_or_memory_still_blocks_the_pair(self):
        for field, capacity in (("graphics", 0), ("graphics", 1), ("memory_mb", 4096)):
            with self.subTest(field=field, capacity=capacity):
                plan = self.plan(node={**LOCAL, field: capacity})
                server, pair = plan["frozen"]["tasks"]
                self.assertEqual(plan["allocation"][server["task_id"]]["status"], "READY")
                slot = plan["allocation"][pair["task_id"]]
                self.assertEqual(slot["status"], "BLOCKED")
                self.assertIn(field, slot["reason"])
                self.assertNotIn("identity", slot["reason"])
                self.assertFalse(slot["roles"])

    def test_split_snapshot_never_borrows_local_names(self):
        nodes = [dict(LOCAL, graphics=1), dict(LOCAL, name="win-01", primary=False, graphics=1)]
        with patch.object(worker, "load_pool", return_value=nodes):
            plan = self.plan("--pool", "lab", "--placement", "split", "--offline")
        server, pair = plan["frozen"]["tasks"]
        for task in (server, pair):
            self.assertNotEqual(task.get("authentication"), "offline")
        self.assertFalse(multiplayer.supported_cases(pair))
        slot = plan["allocation"][pair["task_id"]]
        self.assertEqual(slot["status"], "BLOCKED")
        self.assertFalse(slot["identities"])

    def test_direct_dispatch_cannot_reuse_local_offline_tasks_on_workers(self):
        pair = self.plan()["frozen"]["tasks"][1]
        remote = dict(LOCAL, name="win-01", primary=False, identities=["first", "second"])
        for nodes, placement in (([LOCAL, remote], "split"), ([remote], "local"), ([LOCAL, remote], "local")):
            with self.subTest(nodes=nodes, placement=placement):
                slot = coordinator.assign([pair], nodes, placement=placement)[pair["task_id"]]
                self.assertEqual(slot["status"], "BLOCKED")
                self.assertIn("loopback", slot["reason"])
                self.assertFalse(slot["roles"])

    def test_local_pair_cannot_be_double_booked(self):
        pair = self.plan()["frozen"]["tasks"][1]
        other = dict(pair, task_id="second")
        node = dict(LOCAL, memory_mb=16384, graphics=4, server_slots=2)
        slots = coordinator.assign([pair, other], [node], jobs=2)
        first, second = sorted(slots.values(), key=lambda entry: entry["start"])
        self.assertEqual(first["status"], "READY")
        self.assertEqual(second["status"], "READY")
        self.assertLessEqual(first["end"], second["start"])

    def test_windows_graphics_capacity_requires_display_and_multiplayer(self):
        ps = SimpleNamespace(virtual_memory=lambda: SimpleNamespace(available=8192 * 2**20))
        with patch.dict(sys.modules, {"psutil": ps}), patch.object(worker, "installed_jdks", return_value={17: "."}), \
                patch.object(worker.mc_eula, "accepted", return_value=True), \
                patch.object(worker.platform, "system", return_value="Windows"):
            for display, paired, graphics in ((True, True, 2), (True, False, 1), (False, True, 0)):
                with patch.object(worker, "has_display", return_value=display):
                    node = worker.local_node(multiplayer=paired)
                    self.assertEqual(node["graphics"], graphics)
                    self.assertEqual(node["identities"], [])


class OfflineServerSettings(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        local = patch.object(mc_project, "LOCAL", Path(tmp.name).resolve())
        local.start()
        self.addCleanup(local.stop)
        game = mc_project.workspace_path(TARGET, "server") / "forge" / TARGET / "run"
        game.mkdir(parents=True)
        self.eula = game / "eula.txt"
        self.eula.write_text("eula=true\n")
        self.properties = game / "server.properties"

    def test_fresh_dev_server_is_offline_and_loopback_only(self):
        host, port = mc_run.server_settings(TARGET).split(":")
        self.assertEqual(host, "127.0.0.1")
        self.assertTrue(0 < int(port) <= 65535)
        self.assertEqual(self.properties.read_text().splitlines(),
                         ["server-ip=127.0.0.1", "server-port=" + port, "online-mode=false"])

    def test_existing_authentication_and_manual_properties_are_preserved(self):
        address = mc_run.server_settings(TARGET)
        for mode in ("online-mode=true", "online-mode=false", "# keep default"):
            original = f"server-ip=127.0.0.1\r\nserver-port={address.split(':')[1]}\r\n{mode}\r\nmotd=test\r\n"
            self.properties.write_bytes(original.encode("ascii"))
            self.assertEqual(mc_run.server_settings(TARGET), address)
            self.assertEqual(self.properties.read_bytes(), original.encode("ascii"))

    def test_no_public_listener_or_eula_override(self):
        self.eula.write_text("eula=false\n")
        with self.assertRaisesRegex(ValueError, "unchanged"):
            mc_run.server_settings(TARGET)
        self.assertFalse(self.properties.exists())
        self.eula.write_text("eula=true\n")
        original = b"server-ip=0.0.0.0\nonline-mode=false\n"
        self.properties.write_bytes(original)
        with self.assertRaisesRegex(ValueError, "loopback"):
            mc_run.server_settings(TARGET)
        self.assertEqual(self.properties.read_bytes(), original)


class OfflineRosters(unittest.TestCase):
    def setUp(self):
        empty = "There are 0 of a max of 20 players online:"
        both = "There are 2 of a max of 20 players online: ChatImageB, ChatImageA"
        one = "There are 1 of a max of 20 players online: ChatImageB"
        self.log = [empty, both, one, both, one, both]
        self.rows = [dict(line=n, type="list", observed=line) for n, line in enumerate(self.log, 1)]

    def test_offline_and_return_must_be_confirmed_by_the_server(self):
        multiplayer.check_rosters(self.log, self.rows[:2], "N01")
        multiplayer.check_rosters(self.log, self.rows[:3], "N06")
        multiplayer.check_rosters(self.log, self.rows, "R01")
        for size, suite in ((1, "N01"), (2, "N06"), (5, "R01")):
            with self.subTest(suite=suite), self.assertRaises(ValueError):
                multiplayer.check_rosters(self.log, self.rows[:size], suite)

    def test_stale_or_duplicate_names_do_not_prove_a_pair(self):
        with self.assertRaises(ValueError):
            multiplayer.check_rosters(self.log, self.rows[::-1], "R01")
        self.log[1] = self.log[1].replace("ChatImageB", "ChatImageA")
        with self.assertRaises(ValueError):
            multiplayer.check_rosters(self.log, self.rows, "N01")
        self.rows[1]["observed"] = self.log[1]
        with self.assertRaises(ValueError):
            multiplayer.check_rosters(self.log, self.rows, "N01")


class OfflinePlayer(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        game = self.root / "game"
        (game / "config").mkdir(parents=True)
        self.child = MagicMock()
        self.child.poll.return_value = None
        session = dict(session_id="20261229-120000-1234abcd", world="world", lease_id="lease", through="N06")
        with patch.object(multiplayer, "LOCAL", self.root), \
                patch.object(multiplayer.client, "game_directory", return_value=game), \
                patch.object(multiplayer.client, "game_command", return_value=["java"]), \
                patch.object(multiplayer, "gradle_env", return_value={}), \
                patch.object(multiplayer.subprocess, "Popen", return_value=self.child) as launch:
            self.player = multiplayer.Player("B", session, 25567, {"sha256": "a" * 64},
                                             self.root, None, None, [], self.root)
        self.assertIn("127.0.0.1:25567", launch.call_args.args[0])

    def test_zero_exit_before_completion_fails(self):
        self.child.poll.return_value = self.child.returncode = 0
        with self.assertRaisesRegex(ValueError, "B exited early"):
            self.player.signal("OPEN", 7)
        self.assertFalse(list((self.player.out / "commands").iterdir()))
        self.player.close()
        self.child.kill.assert_not_called()

    def test_duplicate_events_and_driver_errors_are_fatal(self):
        event = json.dumps(dict(step=7, type="GET")) + "\n"
        self.player.trace.write_text(event * 2)
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            self.player.observed(7, "GET")
        (self.player.out / "error.txt").write_text("wrong world")
        with self.assertRaisesRegex(ValueError, "wrong world"):
            self.player.check()

    def test_timeout_reaps_only_the_launched_process(self):
        self.child.wait.side_effect = [subprocess.TimeoutExpired("java", 15), 1]
        self.player.close()
        self.assertTrue((self.player.out / "stop").is_file())
        self.child.kill.assert_called_once_with()
        self.assertEqual(self.child.wait.call_count, 2)
