"""Pull a signed test session from a private mounted share. No guest commands or login sessions."""
import hashlib
from concurrent.futures import ThreadPoolExecutor
import hmac
import json
import math
import multiprocessing
import os
from pathlib import Path, PurePosixPath
import re
import secrets
import shutil
import sys
import threading
import time
from uuid import uuid4
import zipfile

import artifacts
from mc_env import LOCAL
from mc_project import read_state, retry_state_io, unique_id, write_json
import report
from verify_v2_jars import require
import worker


MAX_JSON = 16 << 20
MAX_JAR = 128 << 20
MAX_BUNDLE = 1 << 30
LAYERS = {"L2", "L3", "L4"}


def register(commands):
    cmd = commands.add_parser("node-info", help="Print local capabilities for a node pool snapshot")
    cmd.add_argument("--name", required=True)
    cmd = commands.add_parser("pool-key", help="Create a new local node pairing key (never on a shared volume)")
    cmd.add_argument("--output", type=Path, required=True)
    cmd = commands.add_parser("worker", help="Claim assigned sessions from a trusted, encrypted file share")
    cmd.add_argument("--config", type=Path, required=True)
    cmd.add_argument("--once", action="store_true", help="Exit after completing one assignment")
    cmd.add_argument("--timeout", type=float, default=0, help="Seconds to wait for new work, 0 waits indefinitely")
    cmd.add_argument("--jobs", type=int, default=1, help="Maximum concurrent sessions on this node")


def _alias(value):
    require(isinstance(value, str) and re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,46}", value),
            "Invalid pool or node name")
    return value


def _config(pool):
    return LOCAL / "pools" / (_alias(pool) + ".json")


def enabled(pool):
    if not pool:
        return False
    path = _config(pool)
    config = read_state(path) if path.is_file() else None
    return isinstance(config, dict) and bool(config.get("share"))


def _path(base, value):
    require(isinstance(value, str) and value.strip(), "Expected local path in node configuration")
    return (base / value).resolve()


def _connection(config, settings, pool, node, key_file):
    share = _path(config.parent, settings.get("share"))
    require(share.is_dir(), "Mount the private node share before using this pool")
    secret = _path(config.parent, key_file)
    require(not secret.is_relative_to(share), "Pairing keys must stay outside the shared directory")
    key = secret.read_bytes()
    require(len(key) == 32, "Expected a 32-byte node pairing key")
    queue = share / "chatimage-v1" / _alias(pool) / _alias(node)
    require(queue == queue.resolve(), "Unexpected link in node queue")
    queue.mkdir(parents=True, exist_ok=True)
    return queue, key


def _seconds(value, field):
    require(type(value) in (float, int) and math.isfinite(value) and 1 <= value <= 86400,
            f"Invalid {field} in pool configuration")
    return value


def _sign(key, data):
    encoded = json.dumps(data, separators=(",", ":"), sort_keys=True, allow_nan=False).encode()
    return hmac.new(key, encoded, hashlib.sha256).hexdigest()


def _send(ticket, key, kind, **payload):
    data = {"ticket": ticket.name, "kind": kind, "body": payload}
    raw = json.dumps({"data": data, "signature": _sign(key, data)}, allow_nan=False).encode()
    require(len(raw) <= MAX_JSON, "Oversized pool message")
    dest = ticket / (kind + ".json")
    tmp = ticket / (uuid4().hex + ".tmp")
    with tmp.open("xb") as out:
        out.write(raw)
    retry_state_io(lambda: tmp.replace(dest))


def _receive(ticket, key, kind):
    path = ticket / (kind + ".json")
    if not path.is_file():
        return None
    require(path.resolve() == path and path.stat().st_size <= MAX_JSON, "Invalid pool message path or size")
    envelope = read_state(path)
    data = envelope["data"]
    require(hmac.compare_digest(envelope["signature"], _sign(key, data)) and data["ticket"] == ticket.name
            and data["kind"] == kind and isinstance(data["body"], dict), "Wrong pool signature, ticket or message")
    return data["body"]


def _hash(path):
    h = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _copy(path, dest, size, sha256, limit):
    require(path.resolve() == path and path.is_file() and type(size) is int and 0 < size <= limit
            and path.stat().st_size == size, "Invalid shared file size or path")
    require(dest.resolve() == dest, "Unexpected destination link")
    dest.parent.mkdir(parents=True, exist_ok=True)
    with path.open("rb") as stream, dest.open("xb") as output:
        shutil.copyfileobj(stream, output, 1 << 20)
    require(dest.stat().st_size == size and _hash(dest) == sha256, "Pool file digest mismatch")


def _relative(name):
    path = PurePosixPath(name)
    require(path.parts and not path.is_absolute() and name == path.as_posix()
            and all(part not in (".", "..") and not part.endswith((" ", ".")) and
                    not re.search(r'[\\:*?"<>|\x00-\x1f]', part) and
                    not re.match(r"^(?:CON|PRN|AUX|NUL|(?:COM|LPT)\d)(?:\.|$)", part, re.I)
                    for part in path.parts), "Invalid evidence path")
    return path


def _rows(job, rows):
    require(isinstance(rows, list) and len(rows) == len(job["cases"])
            and {row["case_id"] for row in rows} == set(job["cases"]), "Missing or duplicate worker result")
    for row in rows:
        require(row["task_id"] == job["task_id"] and row["plan_id"] == job["batch"]["plan_id"]
                and row["attempt"] == job["attempt"] and row.get("node") == job["node"],
                "Wrong node, plan, attempt or task in worker result")
        yield row, Path("evidence", row["task_id"], row["case_id"], str(row["attempt"]))


def _verify(job, rows, root):
    for row, relative in _rows(job, rows):
        directory = root / relative
        require(directory.resolve() == directory and report.inventory(directory) == row["files"]
                and read_state(directory / "result.json") == row
                and read_state(directory / "session.json")["node"] == job["node"],
                "Worker evidence inventory or node mismatch")
    batch = job["batch"]
    report.merge(batch, [(root, dict(plan_id=batch["plan_id"], results=rows))], partial=True)


def _pack(job, rows, root, ticket):
    _verify(job, rows, root)
    payload = ticket / "evidence.zip"
    size = 0
    with zipfile.ZipFile(payload, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=1) as zipped:
        for row, relative in _rows(job, rows):
            for name in [*row["files"], "result.json"]:
                path = relative / _relative(name)
                size += (root / path).stat().st_size
                require(size <= MAX_BUNDLE, "Oversized worker evidence")
                zipped.write(root / path, path.as_posix())
    return dict(results=rows, size=payload.stat().st_size, sha256=_hash(payload))


def _collect(ticket, response, job, folder):
    """Validate all names, file digests and adapter evidence in isolation before publishing."""
    rows = response["results"]
    targets = [relative for _, relative in _rows(job, rows)]
    stage = folder / (".import-" + ticket.name[:12])
    stage.mkdir()
    payload = stage / "evidence.zip"
    _copy(ticket / payload.name, payload, response["size"], response["sha256"], MAX_BUNDLE)
    expected = {(rel / _relative(name)).as_posix() for row, rel in _rows(job, rows)
                for name in [*row["files"], "result.json"]}
    with zipfile.ZipFile(payload) as archive:
        require(len(archive.infolist()) == len(expected) and set(archive.namelist()) == expected
                and sum(item.file_size for item in archive.infolist()) <= MAX_BUNDLE, "Invalid worker archive")
        for name in sorted(expected):
            path = stage / _relative(name)
            require(path.resolve() == path, "Unexpected link under evidence directory")
            path.parent.mkdir(exist_ok=True, parents=True)
            with archive.open(name) as fp, path.open("xb") as out:
                shutil.copyfileobj(fp, out, 1 << 20)
    _verify(job, rows, stage)
    for relative in targets:
        dest = folder / relative
        require(dest.resolve() == dest and not dest.exists(), "Conflicting evidence attempt")
    for relative in targets:
        dest = folder / relative
        dest.parent.mkdir(exist_ok=True, parents=True)
        (stage / relative).rename(dest)
    payload.unlink()
    return rows


def _task(job):
    batch, key, cases = job["batch"], job["task_id"], job["cases"]
    frozen = batch["frozen"]
    require(artifacts.fingerprint(frozen) == batch["plan_id"] and frozen["placement"] == "local"
            and re.fullmatch(r"L[234]-[0-9a-f]+", key) and key in batch["assigned"],
            "Invalid plan, task or split deployment")
    task, = [task for task in frozen["tasks"] if task["task_id"] == key]
    require(type(job["attempt"]) is int and job["attempt"] > 0 and type(job["offline"]) is bool
            and cases and len(set(cases)) == len(cases) and cases in task["sessions"]
            and all(c in task["cases"] and re.fullmatch(r"[A-Za-z0-9-]+", c) for c in cases)
            and any(g["task_id"] == key and g["cases"] == cases and g["node"] == job["node"] and g["ready"] is True
                    for g in batch["sessions"]), "Unassigned or invalid session")
    return task


def dispatch(pool, node, batch, task, cases, attempt, folder, source, offline):
    """Run one preassigned, complete session on a named worker. Never fall back to local execution."""
    config = _config(pool)
    settings = read_state(config)
    queue, key = _connection(config, settings, pool, node, settings.get("keys", {}).get(node))
    lease = _seconds(settings.get("lease_s", 30), "lease_s")
    timeout = _seconds(settings.get("timeout_s", 1800), "timeout_s")
    claim = _seconds(settings.get("claim_s", 60), "claim_s")
    job = dict(node=node, pool=pool, batch=batch, task_id=task["task_id"], cases=list(cases),
               attempt=attempt, offline=offline, lease_s=lease)
    require(_task(job) == task, "Task differs from frozen input")
    entry = batch["frozen"]["artifacts"][task["target"]]
    require(source and entry["sha256"] == task["sha256"] and len(_relative(entry["file"]).parts) == 1,
            "Missing frozen JAR for node")
    ticket = queue / uuid4().hex
    ticket.mkdir()
    try:
        _copy(source.parent / "jars" / entry["file"], ticket / "release.jar",
              entry["size"], entry["sha256"], MAX_JAR)
        _send(ticket, key, "request", **job)
        return _await_reply(ticket, key, job, folder, claim, timeout)
    except (KeyError, TypeError, IndexError, zipfile.BadZipFile) as exc:
        raise ValueError("Malformed worker message or evidence") from exc
    finally:
        _send(ticket, key, "closed")


def _await_reply(ticket, key, job, folder, claim, timeout):
    lease = job["lease_s"]
    started = last = time.monotonic()
    challenge = None
    sent = heard = 0
    next_beat = 0
    while True:
        now = time.monotonic()
        remote = _receive(ticket, key, "worker")
        if challenge is None and remote:
            challenge = remote["nonce"]
            require(re.fullmatch("[a-f0-9]{32}", challenge), "Invalid node challenge")
        if challenge is None:
            require(now - started < claim, f"{job['node']} did not claim the session within {claim}s")
        else:
            require(now - started < timeout, f"Worker timeout on {job['node']}")
            require(now - last < lease or not heard, f"Lost worker lease on {job['node']}")
            require(remote and remote["nonce"] == challenge, "Worker lease mismatch")
            if remote["beat"] > heard:
                last, heard = now, remote["beat"]
            if now >= next_beat:
                sent += 1
                _send(ticket, key, "grant", nonce=challenge, beat=sent)
                next_beat = now + lease / 4
            reply = _receive(ticket, key, "reply")
            if reply:
                require(reply["nonce"] == challenge, "Expired worker result")
                if "error" in reply:
                    raise ValueError(f"{job['node']}: {reply['error']}")
                return _collect(ticket, reply, job, folder)
        time.sleep(min(.2, lease / 8))


def _stage(job, config, ticket, root):
    """No coordinator-supplied commands, paths, Java arguments or download endpoints."""
    import acceptance
    import coordinator
    import plan
    import verify_v2_jars as verifier

    task = _task(job)
    frozen = job["batch"]["frozen"]
    target = task["target"]
    require(job["node"] == config["name"] and job["pool"] == config["pool"], "Wrong node or pool")
    require(target in config["targets"] and task["layer"] in config["layers"], "Session outside worker allowlist")
    if "plan_ids" in config:
        require(job["batch"]["plan_id"] in config["plan_ids"], "Unapproved plan")
    require(frozen["runner"] == acceptance.runner_fingerprint(), "Test runner or driver sources differ")
    catalog = plan.load_catalog(config.get("catalog"))
    require(frozen["catalog"] == catalog, "Local release catalog or dependency lock differs")
    table = acceptance.case_table("client" if task["layer"] == "L2" else "server")
    require(all(c in table and frozen["cases"][c] == table[c] for c in job["cases"]), "Case specification drift")
    require(task["layer"] == "L2" or task.get("authentication") == "offline",
            "Only isolated loopback server sessions can run in this pool")
    entry = frozen["artifacts"][target]
    require(entry["sha256"] == task["sha256"] and len(_relative(entry["file"]).parts) == 1,
            "Artifact does not match plan")
    if "artifacts" in config:
        local = artifacts.load(Path(config["artifacts"])).get(target, {})
        require(not local.get("error") and local.get("sha256") == task["sha256"],
                "Release not approved by local artifact manifest")
    source = root / "artifacts.json"
    _copy(ticket / "release.jar", root / "jars" / entry["file"], entry["size"], entry["sha256"], MAX_JAR)
    manifest = {target: entry}
    write_json(source, dict(format=1, targets=manifest, sha256=artifacts.fingerprint(manifest)))
    # Independently recompute worktree and Maven core hashes, JAR metadata and loader compatibility.
    entries = artifacts.load(source)
    require(not entries[target].get("error"), entries[target].get("error", "Invalid artifact"))
    # Re-open the received bytes on this machine. In particular check every bundled
    # core entry against the worker's own local Maven copy before loading any mod.
    with zipfile.ZipFile(verifier.MAVEN) as core:
        reference = verifier.core_files(core)
    data = (root / "jars" / entry["file"]).read_bytes()
    require(artifacts.digest(data) == entry["sha256"]
            and verifier.inspect_jar(target, data, entry["release"], reference) == entry["packaging"],
            "Worker release content check failed")
    actual = plan.matrix(entries, catalog, targets=[target])["tasks"]
    verify = [task]
    if task["layer"] == "L4":
        server, = [item for item in frozen["tasks"] if item["task_id"] == task["server_task_id"]]
        require(server.get("authentication") == "offline", "Invalid network server mode")
        verify.append(server)
    for item in verify:
        matches = [row for row in actual if row["task_id"] == item["task_id"]]
        require(len(matches) == 1 and matches[0]["status"] == "READY"
                and all(item.get(k) == v for k, v in matches[0].items()), "Unrecognized runtime or dependency drift")
    node = worker.local_node(multiplayer=task["layer"] == "L4")
    current = coordinator.assign([task], [node])[task["task_id"]]
    require(current["status"] == "READY", current["reason"])
    return task, source


def _run_session(job, config, ticket, root):
    from release_run import run_group
    task, source = _stage(job, config, ticket, root)
    return run_group(job["batch"], task, job["cases"], job["attempt"], root, source,
                     job["offline"] or config.get("offline", False), node=job["node"])


def _run_owned(job, config, ticket, root, cancel, execute):
    """Spawned with local code only. The pairing key remains in the supervising process."""
    import _thread

    def interrupt():
        cancel.wait()
        _thread.interrupt_main()

    threading.Thread(target=interrupt, daemon=True).start()
    try:
        rows = execute(job, config, ticket, root)
        reply = _pack(job, rows, root, ticket)
    except Exception as exc:
        # Never forward subprocess command lines or a traceback to the share.
        message = str(exc) if isinstance(exc, ValueError) else "See worker error log"
        reply = {"error": f"{type(exc).__name__}: " + message.replace(str(Path.home()), "<home>")
                 .replace(str(LOCAL), "<local>")[:400]}
        (root / "error.log").write_text(f"{type(exc).__name__}: {exc}\n", encoding="utf8")
    write_json(root / "reply.json", reply)


def _stop_owned(process, cancel):
    """Give the ordinary client/server finally blocks time to stop before reaping the owned tree."""
    if process.exitcode is None:
        import psutil
        try:
            children = psutil.Process(process.pid).children(recursive=True)
        except psutil.NoSuchProcess:
            children = []
        cancel.set()
        process.join(35)
        for child in reversed(children):
            try:
                if child.is_running():
                    child.terminate()
            except psutil.NoSuchProcess:
                pass
        if process.is_alive():
            process.terminate()
            process.join(5)
        _, alive = psutil.wait_procs(children, timeout=5)
        if alive or process.is_alive():
            raise RuntimeError("Worker cleanup unconfirmed. Check isolated instance")
    process.join()
    process.close()


def _handle(ticket, key, job, config, execute):
    # Atomic directory creation elects one consumer, even if two worker processes race.
    try:
        (ticket / "claimed").mkdir()
    except FileExistsError:
        return False
    lease = _seconds(job["lease_s"], "lease_s")
    nonce = uuid4().hex
    sent = heard = next_beat = 0
    last = time.monotonic()
    child = None
    try:
        while True:
            if _receive(ticket, key, "closed") is not None:
                return False
            now = time.monotonic()
            require(now - last < lease, "Coordinator lease expired")
            if now >= next_beat:
                sent += 1
                _send(ticket, key, "worker", nonce=nonce, beat=sent)
                next_beat = now + lease / 4
            grant = _receive(ticket, key, "grant")
            if grant:
                require(grant["nonce"] == nonce, "Stale coordinator grant")
                if grant["beat"] > heard:
                    heard, last = grant["beat"], now
                if child is None:
                    # A replayed request without a fresh grant cannot start anything.
                    root = LOCAL / "pool-runs" / unique_id()
                    require(root.resolve() == root, "Unexpected link in worker output")
                    root.mkdir(parents=True)
                    write_json(root / "assignment.json", dict(plan_id=job["batch"]["plan_id"],
                               task_id=job["task_id"], cases=job["cases"], attempt=job["attempt"],
                               node=job["node"], ticket=ticket.name))
                    ctx = multiprocessing.get_context("spawn")
                    cancel = ctx.Event()
                    child = ctx.Process(target=_run_owned, args=(job, config, ticket, root, cancel, execute))
                    child.start()
                    print(f"Started {job['node']} {job['task_id']} {job['cases']} in {root}", flush=True)
                if child.exitcode is not None:
                    if child.exitcode or not (root / "reply.json").is_file():
                        reply = dict(error=f"Worker session exited {child.exitcode} without an intact result")
                    else:
                        reply = read_state(root / "reply.json")
                    _send(ticket, key, "reply", nonce=nonce, **reply)
                    print(f"Returned {job['task_id']}: {reply.get('error', 'evidence ready')}", flush=True)
                    return True
            time.sleep(min(.2, lease / 8))
    finally:
        if child is not None and child.pid:
            _stop_owned(child, cancel)


def _pending(queue, key, rejected):
    for ticket in sorted(queue.iterdir()):
        if ticket in rejected or not re.fullmatch(r"[a-f0-9]{32}", ticket.name) or not ticket.is_dir():
            continue
        try:
            require(ticket.resolve() == ticket, "Unexpected link in worker queue")
            if (ticket / "claimed").exists() or (ticket / "closed.json").exists():
                continue
            job = _receive(ticket, key, "request")
        except (KeyError, TypeError, ValueError, IndexError):
            # Never accept this ticket even if somebody subsequently changes its contents.
            rejected.add(ticket)
            print(f"Rejected invalid pool request {ticket.name}", file=sys.stderr, flush=True)
            continue
        if job:
            yield ticket, job


def serve(path, *, once=False, timeout=0, jobs=1, execute=_run_session):
    require(type(jobs) is int and 1 <= jobs <= 32 and math.isfinite(timeout) and timeout >= 0,
            "Invalid --jobs or --timeout")
    path = path.resolve()
    settings = read_state(path)
    pool, node = _alias(settings["pool"]), _alias(settings["name"])
    queue, key = _connection(path, settings, pool, node, settings["key"])
    config = {k: settings[k] for k in ("pool", "name", "targets", "layers", "plan_ids", "offline") if k in settings}
    for field in ("artifacts", "catalog"):
        if field in settings:
            config[field] = str(_path(path.parent, settings[field]))
    require(all(isinstance(config.get(k), list) and config[k] for k in ("targets", "layers"))
            and set(config["layers"]) <= LAYERS and type(config.get("offline", False)) is bool,
            "Set a local allowlist of targets and layers")
    if "plan_ids" in config:
        require(isinstance(config["plan_ids"], list) and all(re.fullmatch("[a-f0-9]{64}", p)
                for p in config["plan_ids"]), "Invalid approved plan list")
    jobs = 1 if once else jobs
    pending = {}
    rejected = set()
    idle = time.monotonic()
    print(f"Worker ready: {pool}/{node}", flush=True)
    with ThreadPoolExecutor(max_workers=jobs) as threads:
        while True:
            for ticket, task in list(pending.items()):
                if task.done():
                    del pending[ticket]
                    try:
                        if task.result() and once:
                            return 0
                    except (KeyError, TypeError, ValueError, IndexError) as exc:
                        print(f"Rejected lease {ticket.name}: {type(exc).__name__}", file=sys.stderr, flush=True)
                        if once:
                            return 1
                    idle = time.monotonic()
            if len(pending) < jobs:
                for ticket, job in _pending(queue, key, rejected):
                    if ticket not in pending:
                        pending[ticket] = threads.submit(_handle, ticket, key, job, config, execute)
                    if len(pending) >= jobs:
                        break
            if not pending and timeout and time.monotonic() - idle >= timeout:
                return 1 if once else 0
            time.sleep(.15)


def main(args):
    if args.action == "node-info":
        node = worker.local_node(multiplayer=True)
        node.update(name=_alias(args.name), primary=False)
        print(json.dumps(node, indent=2))
        return 0
    if args.action == "pool-key":
        path = args.output.resolve()
        path.parent.mkdir(parents=True, exist_ok=True)
        with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as secret:
            secret.write(secrets.token_bytes(32))
        print("Created a local pairing key. Keep it outside the share.")
        return 0
    try:
        return serve(args.config, once=args.once, timeout=args.timeout, jobs=args.jobs)
    except (KeyError, TypeError, IndexError) as exc:
        raise ValueError("Invalid worker configuration or message") from exc
