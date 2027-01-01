"""Drive two isolated Forge clients against a fresh loopback-only offline distribution."""
import json
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import tempfile
import time
from uuid import uuid4

from artifacts import digest
from clients import forge as client
from coordinator import LOCAL_PLAYERS
from mc_env import LOCAL, gradle_env
from mc_project import read_state, write_json
from network_evidence import CLIENTS, ROLES, steps_for, verify_network
from servers import forge as server
from verify_v2_jars import require


NETWORK = tuple(f"N{i:02}" for i in range(1, 7))


def supported_cases(task, *, node=None):
    if (task.get("authentication") == "offline" and task["server"] == "forge"
            and task["server_build"] == task["server_loader_version"] == task["loader_version"]
            and client.supports(task, node=node)):
        return {*NETWORK, "R01"}
    return set()


def events(path):
    if not path.is_file():
        return []
    # The JVM appends whole lines. Ignore the unfinished tail during live polling only.
    lines = path.read_bytes().split(b"\n")
    return [json.loads(line) for line in lines[:-1]]


class Player:
    def __init__(self, role, session, port, task, home, jar, driver, arguments, evidence):
        self.role = role
        self.seq = 0
        name = LOCAL_PLAYERS[role]
        run_id = session["session_id"]
        address = f"127.0.0.1:{port}"
        self.out = LOCAL / "signals" / role / run_id
        require(self.out.resolve() == self.out, "Unexpected signal directory link")
        (self.out / "commands").mkdir(parents=True)
        (self.out / "input").mkdir()
        run = LOCAL / "client-runs" / run_id / role
        self.game = client.game_directory(task, jar, driver, run)
        self.log = evidence / f"client-{role}.log"
        self.trace = self.out / "events.jsonl"
        write_json(self.game / "config/chatimageconfig.json", dict(cachePath="ChatImageCache",
                   limitWidth=125, limitHeight=125, diskCacheEnabled=True, maxMemoryMB=0,
                   maxDiskCacheMB=64, gifRate=1.0))
        cmd = client.game_command(home, arguments, self.game, run_id, name)
        cmd.extend(["--quickPlayMultiplayer", address])
        env = gradle_env(home)
        env.update(CHATIMAGE_ROLE=f"network-{role}", CHATIMAGE_EVIDENCE=str(self.out),
                   CHATIMAGE_WORLD=session["world"], CHATIMAGE_JOIN=address, CHATIMAGE_MEDIA="",
                   CHATIMAGE_NODE="local", CHATIMAGE_LEASE=session["lease_id"],
                   CHATIMAGE_SUITE=session["through"], CHATIMAGE_EXPECTED_SHA256=task["sha256"],
                   CHATIMAGE_RECONNECT=str(int(session["through"] == "R01")))
        with self.log.open("wb") as out:
            self.proc = subprocess.Popen(cmd, cwd=self.game, env=env, stdin=subprocess.DEVNULL,
                                         stdout=out, stderr=subprocess.STDOUT)

    def check(self):
        error = self.out / "error.txt"
        if error.exists():
            raise ValueError(f"{self.role} driver: {error.read_text(encoding='utf8', errors='replace')[:300]}")
        require(self.proc.poll() is None, f"{self.role} exited early ({self.proc.returncode})")

    def signal(self, action, step, barrier=0):
        self.check()
        self.seq += 1
        target = self.out / "commands" / f"{self.seq}.txt"
        tmp = target.with_suffix(".tmp")
        tmp.write_text(f"{action} {step} {barrier}\n", encoding="ascii")
        tmp.rename(target)
        return self.out / "acks" / target.name

    def observed(self, step, kind):
        matches = [e for e in events(self.trace) if e["step"] == step and e["type"] == kind]
        require(len(matches) <= 1, f"Duplicate {self.role} {kind} at step {step}")
        return matches[0] if matches else None

    def close(self):
        if self.proc.poll() is None:
            (self.out / "stop").touch()
            try:
                self.proc.wait(timeout=15)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait(timeout=15)


class Session:
    def __init__(self, folder, identity, task, through):
        self.folder = folder
        self.step, self.case = 0, "N01"
        self.clients = {}
        self.live = None
        self.session = {k: identity[k] for k in ("plan_id", "task_id", "session_id", "attempt")}
        self.session.update(lease_id=uuid4().hex, runtime_mc=task["runtime_mc"], jar_sha256=task["sha256"],
                            driver_sha256=task["driver_sha256"], through=through, authentication="offline",
                            roles=dict.fromkeys(ROLES, "local"), connection="loopback", placement="local",
                            players={}, seeds={role: secrets.token_hex(16) for role in CLIENTS})
        (folder / "events").mkdir(parents=True)
        self.seq = dict.fromkeys(ROLES + ("coordinator",), 0)
        self.save()

    def save(self):
        write_json(self.folder / "session.json", self.session)

    def emit(self, endpoint, kind, **fields):
        self.seq[endpoint] += 1
        row = dict(endpoint=endpoint, seq=self.seq[endpoint], session_id=self.session["session_id"],
                   case_id=self.case, step=self.step, type=kind, monotonic_ns=time.monotonic_ns(), **fields)
        if endpoint in CLIENTS:
            previous = events(self.clients[endpoint].trace)[-1]
            row.update(generation=previous["generation"], seq=previous["seq"] + 1,
                       monotonic_ns=max(row["monotonic_ns"], previous["monotonic_ns"]))
        with (self.folder / "events" / f"{endpoint}.jsonl").open("a", encoding="utf8") as stream:
            stream.write(json.dumps(row) + "\n")
        return row["seq"]

    def barrier(self, action, **observed):
        return self.emit("coordinator", action, observed=observed)

    def check(self):
        self.live.check()
        for player in self.clients.values():
            player.check()
        if self.live.result.get("login_disconnect"):
            raise ValueError("A player disconnected during Forge login")

    def wait(self, operation, predicate, timeout=90):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            self.check()
            result = predicate()
            if result:
                return result
            time.sleep(.05)
        raise ValueError(f"{self.case} step {self.step}: timeout waiting for {operation}")

    def action(self, role, kind, barrier=0):
        ack = self.clients[role].signal(kind, self.step, barrier)
        self.wait(f"{role} {kind}", ack.is_file)

    def event(self, role, kind, timeout=60):
        return self.wait(f"{role} {kind}", lambda: self.clients[role].observed(self.step, kind), timeout)

    def roster(self, roles, **fields):
        names = [LOCAL_PLAYERS[role] for role in roles]
        observed = self.live.players(names, timeout=45, check=self.check)
        require(sorted(names) == sorted(observed), "Player list mismatch")
        ids = self.session["players"]
        players = [ids[r] for r in roles]
        return self.emit("server", "ONLINE" if len(roles) == 2 else "OFFLINE", players=players,
                         world=self.live.world, **fields)

    def login(self):
        for role in CLIENTS:
            joined = self.event(role, "JOINED", timeout=220)
            self.session["players"][role] = joined["player"]
        require(len(set(self.session["players"].values())) == 2, "Same player identity")
        self.save()
        self.roster(CLIENTS)
        for role in CLIENTS:
            self.event(role, "WELCOME", timeout=35)
        for role in CLIENTS:
            self.action(role, "TEXT")
        for role in CLIENTS:
            self.event(role, "TEXT_RECEIVED")
        last = {role: events(player.trace)[-1]["seq"] for role, player in self.clients.items()}
        self.barrier("READY", server=self.seq["server"], **last)
        print("N01: both players online, two handshakes and bidirectional chat", flush=True)

    def interrupt(self, src):
        from fixtures import fixture_marker, make_gif
        player = self.clients["A"]
        tag = str(self.step)
        path = player.out / "input" / (tag + "-cut.gif")
        make_gif(path, True, fixture_marker(self.session["seeds"]["A"], "A", "R01-cut", self.step, "chunks.gif"))
        barrier = self.barrier("INTERRUPT")
        self.action("A", "INTERRUPT", barrier)
        left = self.event("A", "DISCONNECTED")
        path.rename(src / "interrupted.bin")
        (player.out / f"break-{tag}.json").rename(src / "breakpoint.json")
        offline = self.roster(["B"], player=self.session["players"]["A"], barrier=barrier)
        resume = self.barrier("RESUME", A=left["seq"], server=offline)
        self.action("A", "RESUME", resume)
        drained = self.event("A", "DRAINED")
        online = self.roster(CLIENTS, barrier=resume)
        require(drained["draft_unchanged"] and not player.observed(self.step, "CHAT_SENT"),
                "Old upload submitted chat or changed a draft")
        return {"A": drained["seq"], "server": online}

    def transfer(self, sender, receiver, asset):
        from fixtures import generate
        source, viewer = self.clients[sender], self.clients[receiver]
        step = str(self.step)
        print(f"{self.case} step {step}: {sender} -> {receiver} {asset}", flush=True)
        src = self.folder / "sources" / sender / step
        src.mkdir(parents=True)
        with tempfile.TemporaryDirectory(dir=source.out) as tmp:
            media = generate(Path(tmp), "sample", seed=self.session["seeds"][sender],
                             role=sender, case_id=self.case, message=self.step)
            path = media[asset]
            original = source.out / "input" / (step + path.suffix)
            path.rename(original)
            (Path(tmp) / "fixtures.json").rename(src / "fixtures.json")
        ready = self.interrupt(src) if self.case == "R01" else {}
        self.action(receiver, "ARM")
        self.action(sender, "SEND", self.barrier("SEND", **ready))
        sent = self.event(sender, "CHAT_SENT")
        received = self.event(receiver, "CHAT_RECEIVED")
        move = self.barrier("MOVE", **{sender: sent["seq"], receiver: received["seq"]})
        self.action(sender, "MOVE", move)
        moved = self.event(sender, "SOURCE_MOVED")
        require(not original.exists(), "Upload source still present")
        (source.out / "moved" / (step + ".bin")).rename(src / "source.bin")
        observed = {sender: moved["seq"]}
        if self.case == "N06":
            self.event(sender, "LEFT")
            observed["server"] = self.roster(["B"], player=self.session["players"]["A"], barrier=move)
        require(not viewer.observed(self.step, "GET"), "GET before first permitted hover")
        self.action(receiver, "OPEN", self.barrier("OPEN", **observed))
        done = self.event(receiver, "PREVIEW_DONE")
        self.barrier("DONE", **{receiver: done["seq"]})
        for name, file in (("cache", step + ".bin"), ("frames", step)):
            target = self.folder / name / receiver / file
            target.parent.mkdir(exist_ok=True, parents=True)
            (viewer.out / name / file).rename(target)

    def stop(self):
        self.step += 1
        self.case = "exit"
        self.check()
        barrier = self.barrier("STOP_CLIENTS")
        acks = {role: c.signal("STOP", self.step, barrier) for role, c in self.clients.items()}
        exits = {}
        for role, c in self.clients.items():
            code = c.proc.wait(timeout=60)
            require(code == 0 and acks[role].is_file() and not any((c.game / "crash-reports").glob("*")),
                    f"{role} unclean exit")
            dest = self.folder / "events" / (role + ".jsonl")
            shutil.copyfile(c.trace, dest)
            exits[role] = self.emit(role, "EXIT", barrier=barrier, exit_code=code, released=True)
        return self.barrier("STOP_SERVER", **exits)

    def run(self, task, server_task, home, jar, driver, arguments, libraries):
        require(task.get("authentication") == server_task.get("authentication") == "offline"
                and task["server_task_id"] == server_task["task_id"] and task["sha256"] == server_task["sha256"]
                and task["sha256"] == digest(jar.read_bytes()), "Expected the same offline release on all peers")
        if self.session["through"] == "R01":
            self.session["interception"] = "client"
        run_id = self.session["session_id"]
        through = self.session["through"]
        run = LOCAL / "server-runs" / run_id / "network"
        port = server.create(run, libraries, jar, server_task)
        with server.multiplayer(run, port, home, server_task, self.folder / "server") as live:
            self.live = live
            self.session.update(world=live.world, port=port)
            self.save()
            self.emit("server", "LOADED", lease_id=self.session["lease_id"], node="local",
                      runtime_mc=live.result["status"]["name"], jar_sha256=live.result["sha256"])
            self.emit("server", "READY", world=live.world)
            try:
                for role in CLIENTS:
                    self.clients[role] = Player(role, self.session, port, task, home, jar, driver, arguments,
                                                self.folder)
                    # Keep the first login independent of a second client's resource reload.
                    self.event(role, "JOINED", timeout=180)
                    self.event(role, "WELCOME", timeout=35)
                self.login()
                for self.step, (self.case, sender, receiver, asset) in enumerate(steps_for(through), 1):
                    self.transfer(sender, receiver, asset)
                stop = self.stop()
            finally:
                for role, c in self.clients.items():
                    c.close()
                    dest = self.folder / "events" / (role + ".jsonl")
                    if c.trace.is_file() and not dest.exists():
                        shutil.copyfile(c.trace, dest)
        self.emit("server", "EXIT", barrier=stop, exit_code=live.result["exit_code"], released=live.result["released"])
        result = validate(self.folder, task, self.session, through)
        write_json(self.folder / "verified.json", result)
        server.clean_temporary_files(run)
        return result


def validate(folder, task, identity, through):
    expected = {k: identity[k] for k in ("session_id", "attempt", "plan_id", "task_id", "lease_id")}
    expected.update(placement="local", roles=dict.fromkeys(ROLES, "local"), authentication="offline",
                    runtime_mc=task["runtime_mc"], jar_sha256=task["sha256"], driver_sha256=task["driver_sha256"],
                    through=through)
    actual = read_state(folder / "server/server.json")
    require(actual["authentication"] == "offline" and actual["bind"] == "127.0.0.1"
            and actual["released"] and actual["step"] == "complete" and not actual["control"]
            and actual["exit_code"] == 0 and actual["sha256"] == task["sha256"]
            and actual["status"]["name"] == task["runtime_mc"] and len(actual["classes"]) == 2
            and actual["loader"] == task["server_build"], "Missing offline server lifecycle evidence")
    expected.update(world=actual["world"], port=actual["port"])
    console = (folder / "server/console.log").read_text(encoding="utf8", errors="replace").splitlines()
    check_rosters(console, actual["events"], through)
    reads = {}
    for role in CLIENTS:
        log = (folder / f"client-{role}.log").read_text(encoding="utf8", errors="replace")
        marker = (f"CHATIMAGE_RELEASE {identity['session_id']} {task['sha256']} "
                  f"{task['runtime_mc']} {task['loader_version']} {task['java']}")
        require(log.count(marker) == 1, f"Missing {role} release identity")
        reads[role] = log.count(f"CHATIMAGE_LOGIN_READ {role}")
        # Count every chat forwarded by the server, including any stray submission
        # from an interrupted connection. Login and system messages are excluded.
        sent = [row["message"] for row in events(folder / "events" / (role + ".jsonl"))
                if row["type"] in ("TEXT_SENT", "CHAT_SENT")]
        user = LOCAL_PLAYERS[role]
        echoed = [match[1] for line in console if
                  (match := re.search(r"\[minecraft/MinecraftServer\]: (?:\[Not Secure\] )?<" + user + "> (.*)$", line))]
        require(sent and sent == echoed, f"Server chat mismatch for {role}")
    if through == "R01":
        expected["interception"] = "client"
    proof = verify_network(folder, expected=expected, reconnect=through == "R01", through=through)
    proof["login_read_requests"] = reads
    return proof


def check_rosters(console, events, through):
    required = [set(), set(LOCAL_PLAYERS.values())]
    if through == "N06":
        required.append({LOCAL_PLAYERS["B"]})
    elif through == "R01":
        required.extend([{LOCAL_PLAYERS["B"]}, set(LOCAL_PLAYERS.values())] * 2)
    index = last = 0
    for row in events:
        if row["type"] != "list":
            continue
        line = row["line"]
        require(last < line <= len(console) and console[line-1].strip() == row["observed"],
                "Missing or out-of-order server list response")
        last = line
        match = server.PLAYER_LIST.fullmatch(row["observed"])
        require(match, "Not a server list response")
        names = [n.strip() for n in match[2].split(",")] if match[2] else []
        require(len(names) == int(match[1]) == len(set(names)), "Duplicate player in list")
        if index < len(required) and set(names) == required[index]:
            index += 1
    require(index == len(required), "Server did not confirm the required players in order")
