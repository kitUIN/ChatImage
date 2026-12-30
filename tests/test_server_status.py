"""Loopback status packets and Forge boot supervision with an in-memory child."""
from contextlib import contextmanager, redirect_stdout
import io
import json
from pathlib import Path
import queue
import tempfile
import threading
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, patch
from urllib.parse import quote

import mc_eula
import mc_project
from servers import forge, status


VERSION = {"name": "1.20.1", "protocol": 763}
PORT = 25587
WORLD = "ci-world-0123456789ab"


def packet(document, *, packet_id=0, offset=0):
    body = json.dumps(document).encode()
    payload = status.varint(packet_id) + status.varint(len(body) + offset) + body
    return status.varint(len(payload)) + payload


class ServerStatus(unittest.TestCase):
    def test_query_uses_loopback_status_state_and_one_request(self):
        sock = MagicMock()
        sock.makefile.return_value = io.BytesIO(packet({"version": VERSION, "description": "x" * 300}))
        with patch.object(status.socket, "create_connection") as open_socket:
            open_socket.return_value.__enter__.return_value = sock
            self.assertEqual(status.query(PORT), VERSION)
            open_socket.assert_called_once_with(("127.0.0.1", PORT), timeout=8)
        request = io.BytesIO(sock.sendall.call_args.args[0])
        handshake = io.BytesIO(request.read(status.number(request)))
        self.assertEqual(status.number(handshake), 0)
        self.assertEqual(status.number(handshake), 763)
        self.assertEqual(handshake.read(status.number(handshake)), b"127.0.0.1")
        self.assertEqual(handshake.read(), PORT.to_bytes(2, "big") + b"\x01")
        self.assertEqual(request.read(), b"\x01\x00")

    def test_wrong_truncated_or_oversized_frames_are_not_status(self):
        valid = {"version": VERSION}
        for malformed in (b"", b"\x80", b"\x80" * 5, b"\1\0", status.varint(1048577),
                          packet(valid, packet_id=1), packet(valid, offset=1), packet(valid, offset=-1),
                          packet(valid)[:-1], b"\x04\0\x02!!"):
            with self.subTest(raw=malformed), self.assertRaises(ValueError):
                status.read_status(io.BytesIO(malformed))

    def test_missing_or_malformed_version_rejected(self):
        for document in (None, [], "Done", {"description": "1.20.1"}, {"version": None},
                         {"version": {"name": "1.20.1"}}, {"version": dict(VERSION, protocol=True)},
                         {"version": dict(VERSION, name="  ")}, {"version": dict(VERSION, protocol="763")}):
            with self.subTest(body=document), self.assertRaises(ValueError):
                status.read_status(io.BytesIO(packet(document)))

    def test_varint_boundaries(self):
        for value in (0, 127, 128, 255, 65535, 2**31 - 1):
            self.assertEqual(status.number(io.BytesIO(status.varint(value))), value)
        for value in (-1, 2**31):
            with self.assertRaises(ValueError):
                status.varint(value)


def connection(ip="127.0.0.1", port=PORT, state="LISTEN"):
    return SimpleNamespace(status=state, laddr=SimpleNamespace(ip=ip, port=port))


class SimulatedConsole:
    """Only emit responses after receiving a command. Never invoke a shell or JVM."""

    def __init__(self, marker=538, stale=False, exit_code=0, *, offline=False, world=WORLD, players=()):
        self.marker = marker
        self.players = iter(players)
        self.commands = []
        self.responses = queue.Queue()
        self.exhausted = threading.Event()
        self.stale = stale
        self.responses.put(b"Forge mod loading, version 47.4.32, for MC 1.20.1\n")
        if offline:
            self.responses.put((forge.OFFLINE_WARNING + "\n").encode())
        self.responses.put(f'Preparing level "{world}"\n'.encode())
        self.responses.put(b"Done (3.45s)!\n")
        if stale:
            self.responses.put(b"There are 0 of a max of 20 players online\n")
            self.responses.put(None)
        self.proc = MagicMock(pid=99999, returncode=exit_code)
        self.proc.stdout.__iter__.return_value = self.read()
        self.proc.stdin.write.side_effect = self.handle
        self.proc.poll.side_effect = lambda: exit_code if "stop" in self.commands else None
        self.proc.wait.return_value = exit_code

    def read(self):
        while True:
            line = self.responses.get(timeout=5)
            if line is None:
                self.exhausted.set()
                return
            yield line

    def handle(self, data):
        command = data.decode("ascii").strip()
        self.commands.append(command)
        if self.stale:
            return
        if command == "list":
            people = next(self.players, [])
            reply = (f"[11:30:10] [Server thread/INFO] [minecraft/MinecraftServer]: There are "
                     f"{len(people)} of a max of 20 players online: {', '.join(people)}")
            self.responses.put((reply + "\n").encode())
            return
        reply = {"scoreboard objectives add ci_world dummy": "Created new objective [ci_world]",
                 "scoreboard players set Probe ci_world 538": "Set [ci_world] for Probe to 538",
                 "scoreboard players get Probe ci_world": f"Probe has {self.marker} [ci_world]",
                 "stop": "Stopping server"}[command]
        self.responses.put((reply + "\n").encode())
        if command == "stop" or command.startswith("scoreboard players get") and self.marker != 538:
            self.responses.put(None)


class ForgeServer(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.run = self.root / "server instance"
        self.jar = self.run / "mods/ChatImage-2.0.0+1.20.1+forge.jar"
        self.jar.parent.mkdir(parents=True)
        self.jar.write_bytes(b"pinned mod")
        (self.run / WORLD).mkdir()
        (self.run / WORLD / "level.dat").write_bytes(b"world")
        self.properties = self.run / "server.properties"
        self.base = f"server-ip=127.0.0.1\nserver-port={PORT}\nlevel-name={WORLD}\n"
        self.properties.write_text(self.base + "online-mode=true\n")
        self.task = dict(server="forge", runtime_mc="1.20.1", server_build="47.4.32",
                         server_loader_version="47.4.32", java=17, sha256=forge.digest(self.jar.read_bytes()))
        self.log = self.run / "classes.log"
        self.log.write_text(self.sources(self.jar), encoding="utf8")

    @staticmethod
    def sources(jar):
        url = quote(jar.as_posix(), safe="/:")
        return "".join(f"[info][class,load] io.github.kituin.chatimage.{name} source: union:/{url.lstrip('/')}%23101!/\n"
                       for name in ("ChatImage", "network.ChatImagePacket"))

    def test_source_requires_both_classes_from_this_instances_exact_jar(self):
        self.assertEqual(len(forge.source_evidence(self.log, self.jar.name)), 2)
        for body in ("Done (3.45s)!", self.sources(self.jar).splitlines()[0],
                     self.sources(self.jar.with_name("old.jar")),
                     self.sources(self.root / "other/mods" / self.jar.name)):
            self.log.write_text(body, encoding="utf8")
            with self.subTest(body=body), self.assertRaises(ValueError):
                forge.source_evidence(self.log, self.jar.name)

    def test_port_must_be_listening_on_the_expected_interface(self):
        for sock in (connection(ip="0.0.0.0"), connection(port=PORT + 1), connection(state="ESTABLISHED")):
            owner = SimpleNamespace(net_connections=lambda kind: [sock])
            self.assertFalse(forge.owns_port(owner, PORT))
        self.assertTrue(forge.owns_port(SimpleNamespace(connections=lambda kind: [connection()]), PORT))
        self.assertFalse(forge.owns_port(SimpleNamespace(net_connections=lambda kind: [
            connection(), connection(ip="::")]), PORT))

    def test_cached_installer_and_libraries_are_verified_before_execution(self):
        with patch.object(forge, "LOCAL", self.root), patch.object(forge, "urlopen") as fetch, \
                patch.object(forge.subprocess, "run") as launch:
            with self.assertRaises(FileNotFoundError):
                forge.ensure_installer("a" * 64, offline=True)
            base = self.root / "forge-dist"
            libraries = base / forge.DIST / "libraries"
            libraries.mkdir(parents=True)
            jar = libraries / "forge.jar"
            jar.write_bytes(b"library")
            installer = base / forge.INSTALLER
            installer.write_bytes(b"installer")
            self.task.update(server_sha256=forge.digest(installer.read_bytes()),
                             dependencies={"libraries": forge.libraries_hash(libraries)})
            self.assertEqual(forge.prepare(self.task, self.root, self.log, offline=True), libraries)
            jar.write_bytes(b"different")
            with self.assertRaisesRegex(ValueError, "library drift"):
                forge.prepare(self.task, self.root, self.log, offline=True)
            installer.write_bytes(b"other installer")
            with self.assertRaisesRegex(ValueError, "installer drift"):
                forge.prepare(self.task, self.root, self.log, offline=True)
            fetch.assert_not_called()
            launch.assert_not_called()

    def test_revoke_only_removes_generated_consent_from_release_instances(self):
        # All consent fixtures are local to this temporary test tree.
        with patch.object(mc_project, "LOCAL", self.root):
            record = mc_eula.record_path()
            record.write_text(json.dumps(dict(accepted=True, url=mc_eula.URL)))
            normal = self.root / "server-runs/batch/instance"
            control = normal.with_name("instance-control")
            for directory in (normal, control):
                mc_eula.check_server(directory)
                self.assertEqual((directory / "eula.txt").read_text(), mc_eula.MANAGED)
            receipt = normal / "server.properties"
            receipt.write_text("server-ip=127.0.0.1\n")
            preserve = {
                self.root / "server-runs/batch/manual": "# local choice\neula=true\n",
                self.root / "server-runs/batch/declined": "eula=false\n",
                self.root / "client-runs/batch/other": mc_eula.MANAGED,
                self.root / "backups/batch/old": mc_eula.MANAGED,
            }
            for directory, text in preserve.items():
                directory.mkdir(parents=True)
                (directory / "eula.txt").write_text(text)
            with self.assertRaisesRegex(ValueError, "unchanged"):
                mc_eula.check_server(self.root / "server-runs/batch/declined")
            with redirect_stdout(io.StringIO()):
                mc_eula.command("revoke")
            self.assertFalse(record.exists())
            self.assertTrue(receipt.exists())
            for directory in (normal, control):
                self.assertFalse((directory / "eula.txt").exists())
                with self.assertRaisesRegex(ValueError, "authorization"):
                    mc_eula.check_server(directory)
            for directory, text in preserve.items():
                self.assertEqual((directory / "eula.txt").read_text(), text)
            mc_eula.check_server(self.root / "server-runs/batch/manual")

    @contextmanager
    def environment(self, child, *, version=VERSION, owned=True, closed=True):
        owner = SimpleNamespace(net_connections=lambda kind: [connection()] if owned else [])

        def query(port):
            self.assertEqual(port, PORT)
            if child.stale:
                self.assertTrue(child.exhausted.wait(timeout=5))
            return version

        with patch.object(forge.mc_eula, "check_server"), patch.object(forge, "processes") as psutil, \
                patch.object(forge.subprocess, "Popen", return_value=child.proc), \
                patch.object(forge, "query", side_effect=query), patch.object(forge.socket, "socket") as port_probe:
            psutil.return_value.Process.return_value = owner
            port_probe.return_value.connect_ex.return_value = 1 if closed else 0
            yield

    def supervise(self, child, *, restart=False, **kwargs):
        evidence = self.root / ("S02" if restart else "S01")
        with self.environment(child, **kwargs):
            return forge.boot(self.run, PORT, self.root, self.task, evidence, 538, restart=restart)

    def test_only_explicit_new_offline_instance_disables_login(self):
        source = self.root / "libraries"
        source.mkdir()
        (source / "driver.jar").write_bytes(b"forge")
        task = dict(self.task, dependencies={"libraries": forge.libraries_hash(source)})
        original = self.properties.read_bytes()
        with patch.object(forge.mc_eula, "check_server"):
            for mode in ("online", "offline"):
                target = self.root / mode
                if mode == "offline":
                    task["authentication"] = mode
                port = forge.create(target, source, self.jar, task)
                self.assertRegex(forge.verify_settings(target, port, mode), "^ci-world-[a-f0-9]{12}$")
                props = (target / "server.properties").read_text()
                self.assertIn("online-mode=false" if mode == "offline" else "online-mode=true", props)
                self.assertIn("server-ip=127.0.0.1", props)
                self.assertNotIn("enforce-secure-profile", props)
            with self.assertRaises(FileExistsError):
                forge.create(self.run, source, self.jar, task)
            self.assertEqual(self.properties.read_bytes(), original)
            with self.assertRaisesRegex(ValueError, "authentication"):
                forge.create(self.root / "invalid", source, self.jar, dict(task, authentication="other"))

    def test_offline_rejects_unexpected_configuration_before_start(self):
        self.task.update(authentication="offline")
        props = self.base + "online-mode=false\n"
        for text in (props.replace("127.0.0.1", "0.0.0.0"), props.replace("false", "true"),
                     props.replace(str(PORT), "25565"), props + "server-ip=\n", props + "enable-rcon=true\n",
                     props + "enable-query=true\n", props.replace(WORLD, "../world")):
            self.properties.write_text(text)
            with self.subTest(text=text), patch.object(forge.subprocess, "Popen") as popen:
                with self.assertRaises(ValueError):
                    forge.boot(self.run, PORT, self.root, self.task, self.root / str(hash(text)), 538)
                popen.assert_not_called()

    def test_offline_world_restart_with_authentication_evidence(self):
        self.task.update(authentication="offline")
        self.properties.write_text(self.base + "online-mode=false\n")
        for restart in (False, True):
            result = self.supervise(SimulatedConsole(offline=True), restart=restart)
            self.assertEqual(result["world"], WORLD)
            self.assertEqual(result["authentication"], "offline")
            self.assertTrue(result["released"])

    def test_require_runtime_authentication_and_world(self):
        with self.assertRaisesRegex(ValueError, "authentication"):
            self.supervise(SimulatedConsole(offline=True))
        with self.assertRaisesRegex(ValueError, "world"):
            self.supervise(SimulatedConsole(world="different"), restart=True)

    def test_two_players_then_one_with_confirmed_disconnect(self):
        self.task.update(authentication="offline")
        self.properties.write_text(self.base + "online-mode=false\n")
        child = SimulatedConsole(offline=True, players=[[], ["A"], ["B", "A"], ["A", "B"], ["B"]])
        poll = MagicMock()
        with self.environment(child), patch.object(forge.time, "sleep"):
            with forge.multiplayer(self.run, PORT, self.root, self.task, self.root / "network") as live:
                self.assertEqual(live.world, WORLD)
                self.assertEqual(live.result["status"], VERSION)
                self.assertEqual(live.result["sha256"], self.task["sha256"])
                self.assertEqual(len(live.result["classes"]), 2)
                self.assertEqual(live.players(["A", "B"], check=poll), ["B", "A"])
                self.assertEqual(live.players(["B"], check=poll), ["B"])
                self.assertGreaterEqual(poll.call_count, 4)
                index = live.result["events"][-1]["line"]
                self.assertTrue(live.log.read_text().splitlines()[index - 1].endswith("online: B"))
                self.assertFalse(live.result["released"])
            self.assertEqual(live.result["exit_code"], 0)
            self.assertTrue(live.result["released"])
            self.assertEqual(child.commands[-1], "stop")

    def test_missing_player_or_failure_cannot_advance(self):
        for cause in ("client", "duplicate", "exit"):
            child = SimulatedConsole(players=[[], ["A", "A"]])
            with self.subTest(cause=cause), self.environment(child):
                with self.assertRaises(ValueError):
                    with forge.multiplayer(self.run, PORT, self.root, self.task, self.root / cause) as live:
                        if cause == "exit":
                            child.proc.poll.side_effect = lambda: 0
                            child.responses.put(None)
                        check = MagicMock(side_effect=ValueError("client exited")) if cause == "client" else None
                        live.players(["A", "B"], check=check)
                self.assertFalse(live.result["released"])

    def test_world_marker_survives_restart_without_rewriting_it(self):
        initial, restart = SimulatedConsole(), SimulatedConsole()
        first = self.supervise(initial)
        second = self.supervise(restart, restart=True)
        self.assertEqual(first["marker"], second["marker"])
        self.assertIn("scoreboard players set Probe ci_world 538", initial.commands)
        self.assertEqual(restart.commands, ["list", "scoreboard players get Probe ci_world", "stop"])
        self.assertEqual([x["type"] for x in second["events"]], ["startup", "list", "read-marker", "stop"])
        self.assertEqual(second["step"], "complete")

    def test_stale_list_reply_before_command_is_not_accepted(self):
        with self.assertRaisesRegex(ValueError, "Premature exit during list"):
            self.supervise(SimulatedConsole(stale=True))

    def test_fake_ready_and_wrong_status_do_not_pass(self):
        first = SimulatedConsole()
        with self.assertRaisesRegex(ValueError, "own loopback"):
            self.supervise(first, owned=False)
        self.assertEqual(first.commands, ["stop"])
        second = SimulatedConsole()
        with self.assertRaisesRegex(ValueError, "Wrong status version"):
            self.supervise(second, restart=True, version=dict(VERSION, protocol=762))
        self.assertEqual(second.commands, ["stop"])

    def test_wrong_world_or_leaked_port_cannot_pass(self):
        with self.assertRaisesRegex(ValueError, "Premature exit during read-marker"):
            self.supervise(SimulatedConsole(marker=539), restart=True)
        with self.assertRaisesRegex(ValueError, "Port still in use"):
            self.supervise(SimulatedConsole(), closed=False)

    def test_nonzero_exit_and_missing_jar_cannot_pass(self):
        with self.assertRaisesRegex(ValueError, "Nonzero server exit"):
            self.supervise(SimulatedConsole(exit_code=1))
        self.jar.unlink()
        with self.assertRaisesRegex(ValueError, "Unexpected mods"):
            self.supervise(SimulatedConsole(), restart=True)


if __name__ == "__main__":
    unittest.main()
