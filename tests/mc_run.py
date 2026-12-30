"""Supervise local Gradle game processes. Never stop a process based on a saved PID alone."""
from contextlib import ExitStack
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import time

import mc_eula
from mc_env import LOCAL, ROOT, gradle_env
from mc_project import CACHE_SCENARIOS, prepare, read_state, reserve, unique_id, workspace_path, write_json

JOBS = LOCAL / "jobs"


def server_settings(target, requested=None):
    run = workspace_path(target, "server") / target.split("-")[0] / target / "run"
    props = run / "server.properties"
    if props.resolve() != props:
        raise ValueError("Unexpected link in server settings")
    mc_eula.check_server(run)
    if props.exists():
        entries = dict(re.findall(r"(?m)^([\w-]+)=(.*)$", props.read_text(encoding="latin-1")))
        if entries.get("server-ip") != "127.0.0.1":
            raise ValueError(f"Only loopback is supported. Check server-ip in {props}")
        port = int(entries.get("server-port", 25565))
        if not port or (requested and requested != port):
            raise ValueError(f"Existing server-port is {port}. Keeping {props} unchanged.")
    else:
        port = requested or 0
    if not 0 <= port <= 65535:
        raise ValueError("Invalid port")
    with socket.socket() as s:
        s.bind(("127.0.0.1", port))
        port = s.getsockname()[1]
    if not props.exists():
        with props.open("x", encoding="ascii") as f:
            f.write(f"server-ip=127.0.0.1\nserver-port={port}\nonline-mode=false\n")
    return f"127.0.0.1:{port}"


def processes():
    try:
        import psutil
    except ImportError:
        raise ValueError("Install the runtime dependency with python -m pip install psutil") from None
    return psutil


def status():
    ps = processes()
    for path in sorted(JOBS.glob("*/state.json")):
        info = read_state(path)
        if info["phase"] in ("finished", "failed"):
            continue
        try:
            owner = ps.Process(info["pid"])
            if owner.create_time() == info["created"] and owner.is_running():
                yield info
        except ps.NoSuchProcess:
            pass


def stop(job, timeout=60):
    live = list(status())
    selected = [row for row in live if not job or row["id"] == job]
    if not selected or (not job and len(selected) != 1):
        raise ValueError("Specify one running job ID from 'status'.")
    token = selected[0]["id"]
    if not re.fullmatch(r"\d{8}-\d{6}-[a-f0-9]{8}", token):
        raise ValueError("Invalid job ID")
    folder = JOBS / token
    (folder / "stop").touch()
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        result = read_state(folder / "state.json")
        if result["phase"] in ("finished", "failed"):
            print(token, result["phase"])
            return int(result["phase"] == "failed")
        time.sleep(.25)
    raise ValueError(f"Stop still pending for {token}. Check {folder} and close the test window.")


def wrapper(module, task, offline):
    command = [str(module / ("gradlew.bat" if os.name == "nt" else "gradlew")),
               task, "--console=plain"]
    if offline:
        command.append("--offline")
    return command


def driver_path(target, role):
    # The init script compiles every subscriber in a source root. Keep the
    # original chat/media driver separate from the history/attachment driver.
    group = target + "-cache" if role.removeprefix("smoke-") in CACHE_SCENARIOS else target
    return ROOT / "tests" / "drivers" / group


def launch(info, home, folder, address, offline, media_url=""):
    role = info["instance"]
    server = role == "server"
    module = Path(info["module"])
    smoke = role.startswith("smoke-")
    run = module / "run"
    if run.resolve() != run:
        raise ValueError(f"Unexpected link: {run}")
    run.mkdir(exist_ok=True)
    command = wrapper(module, "runServer" if server else "runClient", offline)
    command.extend(["--no-daemon", "-I", str(ROOT / "tests" / "launch.gradle")])
    env = gradle_env(home)
    env.update(CHATIMAGE_DRIVER="", CHATIMAGE_GAME_DIR=str(run), CHATIMAGE_MEDIA=media_url,
               CHATIMAGE_EVIDENCE=str(folder))
    if smoke:
        env["CHATIMAGE_DRIVER"] = str(driver_path(info["target"], role))
        command.append("-Dorg.gradle.jvmargs=-Xmx1536m")
        (run / "options.txt").write_text(
            "onboardAccessibility:false\npauseOnLostFocus:false\nrenderDistance:3\nsimulationDistance:5\n"
            "guiScale:2\nmaxFps:40\nsoundCategory_master:0.0\n", encoding="ascii")
    mc = tuple(map(int, info["minecraft_version"].split(".")))
    env.update(CHATIMAGE_RUN=folder.name, CHATIMAGE_ROLE=role,
               CHATIMAGE_PLAYER="ChatImageB" if role == "client-b" else "ChatImageA",
               CHATIMAGE_JOIN=address or "", CHATIMAGE_QUICKPLAY=str(int(mc >= (1, 20))))
    log = folder / (role + ".log")
    with log.open("wb") as stream:
        child = subprocess.Popen(command, cwd=module, env=env, stdin=subprocess.PIPE,
                                 stdout=stream, stderr=subprocess.STDOUT)
    print(f"{role}: {log}", flush=True)
    return child


def shutdown(child, server, token):
    if child.poll() is not None:
        return
    ps = processes()
    try:
        tree = ps.Process(child.pid).children(recursive=True)
    except ps.NoSuchProcess:
        return
    games = []
    for p in tree:
        try:
            if f"-Dchatimage.test.run={token}" in p.cmdline():
                games.append(p)
        except (ps.NoSuchProcess, ps.AccessDenied):
            pass
    if server:
        try:
            child.stdin.write(b"stop\n")
            child.stdin.flush()
        except OSError:
            pass
    else:
        for game in games:
            if game.is_running():
                if os.name == "nt":
                    subprocess.run(["taskkill", "/PID", str(game.pid)], capture_output=True)
                else:
                    game.terminate()
    try:
        child.wait(timeout=35 if games else 2)
    except subprocess.TimeoutExpired:
        if any(game.is_running() for game in games):
            # Keep ownership of the live world. Never force-kill its JVM.
            print("Waiting for the test game to exit normally.", flush=True)
            child.wait()
        else:
            for proc in reversed(tree):
                try:
                    proc.terminate()
                except ps.NoSuchProcess:
                    pass
            if child.poll() is None:
                child.terminate()
            child.wait(timeout=10)


def supervise(args, markers, home, java, folder):
    ps = processes()
    me = ps.Process()
    network = args.action == "network"
    roles = ("server", "client-a", "client-b") if network else (args.instance,)
    state = dict(id=folder.name, target=args.target, pid=me.pid, created=me.create_time(),
                 roles=roles, directory=str(folder), instances={}, ready=[])
    children = {}

    def phase(value):
        state["phase"] = value
        write_json(folder / "state.json", state)

    phase("preparing")
    result = 1
    try:
        with ExitStack() as locks:
            address = None
            for role in roles:
                locks.enter_context(reserve(args.target, role))
                if role == "server":
                    address = server_settings(args.target, args.port)
            state["address"] = address
            for role in roles:
                if (folder / "stop").exists():
                    result = 0
                    return result
                info = prepare(args.target, markers, role, java)
                state["instances"][role] = info
                write_json(folder / (role + ".json"), info)
            if len({info["input_sha256"] for info in state["instances"].values()}) != 1:
                raise ValueError("Inputs changed while preparing instances. Retry.")
            try:
                started = {}
                offsets = {}
                phase("starting")
                while True:
                    if (folder / "stop").exists():
                        result = 0
                        break
                    for role in roles:
                        if role not in children:
                            if network and role != "server" and "server" not in state["ready"]:
                                continue
                            children[role] = launch(state["instances"][role], home, folder, address, args.offline)
                            started[role] = time.monotonic()
                            offsets[role] = 0
                        child = children[role]
                        if child.poll() is not None:
                            result = child.returncode
                            if role not in state["ready"]:
                                result = result or 1
                            state["exited"] = {role: child.returncode}
                            return result
                        if role in state["ready"]:
                            continue
                        with (folder / (role + ".log")).open("rb") as stream:
                            stream.seek(offsets[role])
                            data = stream.read()
                            offsets[role] = max(0, stream.tell() - 256)
                        pattern = (rb"Done \([\d.,]+s\)!" if role == "server" else
                                   rb"OpenAL initialized|Sound engine started|Created: .*textures/atlas|Created: .*atlas")
                        if re.search(pattern, data, re.I):
                            state["ready"].append(role)
                            phase("running" if len(state["ready"]) == len(roles) else "starting")
                        elif time.monotonic() - started[role] > args.timeout:
                            raise ValueError(f"{role} startup timed out. See {folder}")
                    time.sleep(.5)
            finally:
                phase("stopping")
                for role, child in reversed(list(children.items())):
                    shutdown(child, role == "server", folder.name)
                    child.stdin.close()
        return result
    except KeyboardInterrupt:
        result = 130
        return result
    except Exception as exc:
        state["error"] = str(exc)
        raise
    finally:
        phase("finished" if result == 0 else "failed")


def start(args, markers, home, java):
    processes()
    if args.job and not re.fullmatch(r"\d{8}-\d{6}-[a-f0-9]{8}", args.job):
        raise ValueError("Invalid job ID")
    folder = JOBS / (args.job or unique_id())
    if folder.resolve() != folder:
        raise ValueError("Unexpected link in jobs directory")
    if not args.job:
        folder.mkdir(parents=True)
    print(f"Job {folder.name} | {folder}", flush=True)
    if args.detach and not args.job:
        command = [sys.executable, str(ROOT / "tests" / "mc.py"), *sys.argv[1:], "--job", folder.name]
        opts = {"creationflags": subprocess.CREATE_NO_WINDOW} if os.name == "nt" else {"start_new_session": True}
        with (folder / "launcher.log").open("wb") as stream:
            worker = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=stream,
                                      stderr=subprocess.STDOUT, **opts)
        for _ in range(200):
            if worker.poll() is not None:
                print((folder / "launcher.log").read_text(errors="replace"))
                return worker.returncode
            if (folder / "state.json").exists():
                state = read_state(folder / "state.json")
                if state["phase"] in ("starting", "running"):
                    return 0
            time.sleep(.1)
        print("Still preparing. Use status to check progress.")
        return 0
    return supervise(args, markers, home, java, folder)
