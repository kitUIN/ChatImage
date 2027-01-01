"""Supervise isolated Forge distribution servers for boot, restart and multiplayer checks."""
from contextlib import closing, contextmanager
from functools import partial
import os
import queue
import re
import secrets
import shutil
import socket
import subprocess
import threading
import time
from urllib.parse import unquote
from urllib.request import urlopen

from artifacts import digest, fingerprint
import mc_eula
from mc_env import EXE, LOCAL, gradle_env
from mc_project import write_json
from mc_run import processes
from servers.jar_store import copy_library
from servers.status import query
from verify_v2_jars import require


DIST = "forge-1.20.1-47.4.32"
INSTALLER = DIST + "-installer.jar"
SOURCE = f"https://maven.minecraftforge.net/net/minecraftforge/forge/{DIST[6:]}/{INSTALLER}"
LOOPBACK = "127.0.0.1"
OFFLINE_WARNING = "**** SERVER IS RUNNING IN OFFLINE/INSECURE MODE!"
PLAYER_LIST = re.compile(r"^(?:\[[^\]]+\] \[Server thread/INFO\] \[minecraft/MinecraftServer\]: )?"
                         r"There are (\d+) of a max of \d+ players online(?:: *(.*))?$")


def supports(task):
    return (task["server"] == "forge" and task["runtime_mc"] == "1.20.1"
            and task["server_build"] == task["server_loader_version"] == "47.4.32" and task["java"] == 17)


def libraries_hash(root):
    return fingerprint({p.relative_to(root).as_posix(): digest(p.read_bytes())
                        for p in root.rglob("*") if p.suffix == ".jar" or p.name.endswith("_args.txt")})


def ensure_installer(expected_hash, offline):
    base = LOCAL / "forge-dist"
    installer = base / INSTALLER
    require(installer.resolve() == installer, "Unexpected distribution link")
    if offline and not installer.exists():
        raise FileNotFoundError("Forge installer missing in offline mode")
    base.mkdir(exist_ok=True)
    if not installer.exists():
        with urlopen(SOURCE, timeout=60) as stream:
            data = stream.read(32 * 1024 * 1024)
        require(digest(data) == expected_hash, "Forge installer digest mismatch")
        with installer.open("xb") as output:
            output.write(data)
    require(digest(installer.read_bytes()) == expected_hash, "Forge installer drift")
    return installer


def prepare(task, home, log, offline):
    require(supports(task), "Unsupported Forge distribution")
    installer = ensure_installer(task["server_sha256"], offline)
    base = installer.parent
    libraries = base / DIST / "libraries"
    require(libraries.resolve() == libraries, "Unexpected distribution link")
    if offline and not libraries.is_dir():
        raise FileNotFoundError("Forge installation missing in offline mode")
    if not libraries.exists():
        libraries.parent.mkdir(exist_ok=True)
        with log.open("wb") as out:
            subprocess.run([home / "bin" / ("java" + EXE), "-jar", installer, "--installServer", DIST],
                           cwd=base, stdout=out, stderr=subprocess.STDOUT, check=True,
                           env=gradle_env(home), timeout=900)
    require(task["dependencies"] == {"libraries": libraries_hash(libraries)}, "Forge runtime library drift")
    return libraries


def authentication(task):
    mode = task.get("authentication", "online")
    require(mode in ("online", "offline"), "Expected online or offline server authentication")
    return mode


def create(run, libraries, jar, task):
    mode = authentication(task)
    require(run.resolve() == run, "Unexpected link in game directory")
    run.mkdir(parents=True, exist_ok=False)
    mc_eula.check_server(run)
    (run / "mods").mkdir()
    (run / "tmp").mkdir()
    if jar is not None:
        dest = run / "mods" / jar.name
        shutil.copyfile(jar, dest)
        require(digest(dest.read_bytes()) == task["sha256"], "Installed mod digest mismatch")
    shutil.copytree(libraries, run / "libraries",
                    copy_function=partial(copy_library, pool=LOCAL / "server-jars-v1"))
    require(libraries_hash(run / "libraries") == task["dependencies"]["libraries"], "Installed library drift")
    with closing(socket.socket()) as sock:
        sock.bind((LOOPBACK, 0))
        port = sock.getsockname()[1]
    # Only a new local instance receives offline settings. Existing servers are never reconfigured.
    with (run / "server.properties").open("x", encoding="ascii") as stream:
        stream.write(f"server-ip={LOOPBACK}\nserver-port={port}\nlevel-name=ci-world-{secrets.token_hex(6)}\n"
                     f"online-mode={'false' if mode == 'offline' else 'true'}\n"
                     "view-distance=3\nsimulation-distance=3\nlevel-type=minecraft\\:flat\nspawn-protection=0\n")
    return port


def verify_settings(run, port, mode):
    """Accept only the unambiguous properties generated here or saved by the distribution."""
    path = run / "server.properties"
    require(path.resolve() == path, "Unexpected link in server settings")
    fields = {}
    for line in path.read_text(encoding="latin-1").splitlines():
        if not line or line.startswith("#"):
            continue
        key, separator, value = line.partition("=")
        require(separator and re.fullmatch(r"[\w.-]+", key) and key not in fields and not value.endswith("\\"),
                "Unexpected or ambiguous server property")
        fields[key] = value
    require(fields.get("server-ip") == LOOPBACK and fields.get("server-port") == str(port)
            and fields.get("enable-query", "false") == fields.get("enable-rcon", "false") == "false",
            "Only the chosen loopback listener is allowed")
    require(fields.get("online-mode") == ("false" if mode == "offline" else "true"),
            "Server authentication differs from the plan")
    world = fields.get("level-name", "")
    require(re.fullmatch(r"ci-world-[a-f0-9]{12}", world), "Invalid isolated world")
    return world


def clean_temporary_files(run):
    """Call only after all requested restarts and evidence checks have passed."""
    temp = run / "tmp"
    try:
        if (run.parent.parent == LOCAL / "server-runs" and temp.is_dir()
                and temp.resolve() == temp and not temp.is_symlink()):
            shutil.rmtree(temp)
    except (OSError, RuntimeError):
        # A leftover JVM handle or changed path must not invalidate saved evidence.
        return


def source_evidence(path, name):
    found = {}
    for line in path.read_text(encoding="utf8", errors="replace").splitlines():
        match = re.search(r" (io\.github\.kituin\.chatimage\.(?:ChatImage|network\.ChatImagePacket)) source: (.*)", line)
        if match:
            source = unquote(match[2]).replace("\\", "/").split("#", 1)[0]
            expected = (path.parent / "mods" / name).as_posix()
            source = source.removeprefix("union:").removeprefix("file:")
            require(source.lstrip("/") == expected.lstrip("/"),
                    f"Unexpected source for {match[1]}")
            found[match[1]] = name
    require(len(found) == 2, "Missing ChatImage initialization or packet registration class")
    return found


def owns_port(process, port):
    connections = getattr(process, "net_connections", None) or process.connections
    addresses = {c.laddr.ip for c in connections(kind="tcp") if c.status == "LISTEN" and c.laddr.port == port}
    return addresses == {LOOPBACK}


class LiveServer:
    def __init__(self, proc, result, command, wait_for, log):
        self.proc = proc
        self.result = result
        self.world = result["world"]
        self.log = log
        self._command = command
        self._wait_for = wait_for

    def check(self):
        require(self.proc.poll() is None and not self.result.get("fatal"), "Premature server exit or fatal error")

    def players(self, expected, timeout=90, check=None):
        """Require an exact list response after issuing the command, including after logout."""
        names = set(expected)
        require(len(names) == len(expected), "Expected distinct players")
        until = time.monotonic() + timeout
        observed = []
        while time.monotonic() < until:
            self.check()
            if check:
                check()
            self._command("list")
            match = self._wait_for("list", PLAYER_LIST, min(20, until - time.monotonic()), check)
            observed = [name.strip() for name in match[2].split(",")] if match[2] else []
            require(len(observed) == len(set(observed)) == int(match[1]) and all(observed),
                    "Inconsistent player list")
            if set(observed) == names:
                return observed
            if not names:
                break
            time.sleep(min(0.25, max(0, until - time.monotonic())))
        raise ValueError(f"Expected players {sorted(names)}, observed {observed}")

    def verify_marker(self, marker, restart):
        if not restart:
            self._command("scoreboard objectives add ci_world dummy")
            self._wait_for("create-marker", "Created new objective .*ci_world")
            self._command(f"scoreboard players set Probe ci_world {marker}")
            self._wait_for("write-marker", rf"Set .*ci_world.* for Probe to {marker}\b")
        self._command("scoreboard players get Probe ci_world")
        self._wait_for("read-marker", rf"Probe has {marker} .*ci_world")


@contextmanager
def multiplayer(run, port, home, task, evidence, *, marker=None, restart=False, control=False):
    """Yield after verifying the live server. Stop only the Java child owned by this context."""
    evidence.mkdir(parents=True, exist_ok=False)
    args = "win_args.txt" if os.name == "nt" else "unix_args.txt"
    relative = f"libraries/net/minecraftforge/forge/{DIST[6:]}/{args}"
    mode = authentication(task)
    world = verify_settings(run, port, mode)
    mc_eula.check_server(run)
    jars = list((run / "mods").glob("*.jar"))
    require(not jars if control else len(jars) == 1 and digest(jars[0].read_bytes()) == task["sha256"],
            "Unexpected mods in server instance")
    events = []
    start = time.monotonic_ns()
    result = dict(events=events, port=port, java=task["java"], loader=task["server_build"], marker=marker,
                  control=control, restart=restart, world=world, authentication=mode, bind=LOOPBACK, released=False)
    lines = queue.Queue()
    proc = subprocess.Popen([home / "bin" / ("java" + EXE), "-Xmx1536m", "-Djava.io.tmpdir=tmp",
                             "-Xlog:class+load=info:file=classes.log", "@" + relative, "nogui"],
                            cwd=run, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            env=gradle_env(home))

    sequence = 0

    def consume():
        nonlocal sequence
        with (evidence / "console.log").open("wb") as out:
            for raw in proc.stdout:
                out.write(raw)
                out.flush()
                text = raw.decode("utf8", "replace").strip()
                sequence += 1
                lines.put((sequence, text))
                if "ServerLoginPacketListenerImpl" in text and "lost connection:" in text:
                    result.setdefault("login_disconnect", sequence)
                if "FATAL" in text or "Encountered an unexpected exception" in text:
                    result.setdefault("fatal", text)
        lines.put(None)

    def command(value):
        nonlocal sent
        sent = sequence
        proc.stdin.write((value + "\n").encode("ascii"))
        proc.stdin.flush()

    def wait_for(step, pattern, timeout=20, check=None):
        result["step"] = step
        until = time.monotonic() + timeout
        while time.monotonic() < until:
            try:
                remaining = max(0, until - time.monotonic())
                item = lines.get(timeout=min(0.25, remaining) if check else remaining)
            except queue.Empty:
                if check:
                    check()
                continue
            require(item is not None, f"Premature exit during {step}")
            sampled, line = item
            if sampled <= sent:
                continue
            result["last_event"] = line
            if match := re.search(pattern, line):
                events.append(dict(seq=len(events) + 1, line=sampled, type=step, monotonic_ns=time.monotonic_ns() - start,
                                   observed=line))
                return match
        raise ValueError(f"Timeout during {step}")

    sent = 0
    reader = threading.Thread(target=consume, daemon=True)
    reader.start()
    live = LiveServer(proc, result, command, wait_for, evidence / "console.log")
    try:
        wait_for("startup", r"Done \([0-9.]+s\)!", 240)
        result["step"] = "status"
        owner = processes().Process(proc.pid)
        require(owns_port(owner, port), "Server does not own loopback port")
        version = query(port)
        result["status"] = version
        require(version["name"] == task["runtime_mc"] and version["protocol"] == 763, "Wrong status version")
        live.players([], timeout=20)
        result["step"] = "runtime"
        log = live.log.read_text(encoding="utf8", errors="replace")
        require(f"Forge mod loading, version {task['server_build']}, for MC {task['runtime_mc']}" in log,
                "Forge runtime version not confirmed")
        require((OFFLINE_WARNING in log) == (mode == "offline"), "Runtime authentication not confirmed")
        require(f'Preparing level "{world}"' in log, "Runtime world not confirmed")
        require(verify_settings(run, port, mode) == world, "World changed at startup")
        if not control:
            result["classes"] = source_evidence(run / "classes.log", jars[0].name)
            result["sha256"] = digest(jars[0].read_bytes())
            require(result["sha256"] == task["sha256"], "Server JAR changed during startup")
        result["step"] = "ready"
        yield live
        live.check()
        command("stop")
        wait_for("stop", r"Stopping server")
        require(proc.wait(timeout=60) == 0, "Nonzero server exit")
        reader.join(timeout=5)
        require(not reader.is_alive() and not result.get("fatal"), "Fatal server error or open console")
        require(not any((run / "crash-reports").glob("*")), "Server crash report")
        require((run / world / "level.dat").is_file(), "Missing saved world")
        with closing(socket.socket()) as sock:
            require(sock.connect_ex((LOOPBACK, port)) != 0, "Port still in use")
        require(verify_settings(run, port, mode) == world, "World changed during test")
        if not control:
            require(digest(jars[0].read_bytes()) == task["sha256"], "Server JAR changed during test")
        result.update(step="complete", released=True)
    finally:
        if proc.poll() is None:
            try:
                command("stop")
                proc.wait(timeout=30)
            except (OSError, subprocess.TimeoutExpired):
                proc.kill()
                proc.wait(timeout=15)
        reader.join(timeout=5)
        proc.stdin.close()
        proc.stdout.close()
        result.update(exit_code=proc.returncode, elapsed_ns=time.monotonic_ns() - start)
        if (run / "classes.log").exists():
            shutil.copyfile(run / "classes.log", evidence / "classes.log")
        write_json(evidence / "server.json", result)


def boot(run, port, home, task, evidence, marker, *, restart=False, control=False):
    with multiplayer(run, port, home, task, evidence, marker=marker, restart=restart, control=control) as live:
        live.verify_marker(marker, restart)
    return live.result


def new_marker():
    return secrets.randbelow(2**30) + 1
