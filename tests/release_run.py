"""Isolated release execution. An unavailable adapter or prerequisite cannot yield PASS."""
from threading import Lock
from pathlib import Path
import shutil
import subprocess
import time
import zipfile

import artifacts
from clients import forge as client
import coordinator
import multiplayer
from mc_env import LOCAL, installed_jdks
from mc_project import read_state, unique_id, write_json
import node_pool
import scheduling
import report
from servers import forge as server
from verify_v2_jars import require
from worker import local_node
from clients.forge_driver import lock


ERRORS = (OSError, subprocess.SubprocessError, ValueError, KeyError, ImportError, zipfile.BadZipFile)


def reason(exc):
    if isinstance(exc, subprocess.TimeoutExpired):
        return f"Timeout after {exc.timeout}s"
    return str(exc).replace(str(Path.home()), "<home>").replace(str(LOCAL), "<local>")


class Prepared:
    """Single-flight immutable inputs. Each launched game still owns its own writable files."""

    def __init__(self):
        self.clients = {}
        self.client_lock = Lock()

    def client(self, task, jar, home, evidence, offline):
        key = artifacts.fingerprint({name: task[name] for name in
                                     ("target", "runtime_mc", "java", "sha256", "driver_sha256",
                                      "client_sha256", "loader_version", "profile", "dependencies")})
        with self.client_lock:
            if key not in self.clients:
                self.clients[key] = client.prepare(task, jar, home, evidence, offline)
            else:
                write_json(evidence / "client-dependencies.json", task["dependencies"])
            return self.clients[key]


def server_inputs(task, home, log, offline):
    with lock("forge-install"):
        return server.prepare(task, home, log, offline)


def server_step(state, case, task, home, jar, run, evidence, offline):
    if case == "S01":
        state["libraries"] = server_inputs(task, home, evidence / "install.log", offline)
        state["marker"] = server.new_marker()
        state["port"] = server.create(run, state["libraries"], jar, task)
    try:
        return server.boot(run, state["port"], home, task, evidence / "server", state["marker"],
                           restart=case == "S02")
    except ERRORS:
        # An empty control is diagnostic only. Never overwrite the original failure.
        if case == "S01":
            try:
                control = run.with_name(run.name + "-control")
                port = server.create(control, state["libraries"], None, task)
                server.boot(control, port, home, task, evidence / "control", server.new_marker(), control=True)
            except ERRORS as exc:
                write_json(evidence / "control-error.json", {"error": reason(exc)})
        raise


def run_case(state, task, case, evidence, batch_folder, entry, source, offline, identity):
    home = installed_jdks().get(task["java"])
    if not home:
        raise FileNotFoundError(f"Missing JDK {task['java']}")
    jar = source.parent / "jars" / entry["file"]
    require(artifacts.digest(jar.read_bytes()) == task["sha256"], "Frozen release digest mismatch")
    if task["layer"] == "L3":
        run = LOCAL / "server-runs" / batch_folder.name / state["id"]
        return server_step(state, case, task, home, jar, run, evidence, offline)
    if "driver" not in state:
        state["driver"], state["arguments"] = state["prepared"].client(task, jar, home, evidence, offline)
    if task["layer"] == "L4":
        # All requested N cases share one login and evidence chain. Recovery starts fresh.
        first = "N01" if case in multiplayer.NETWORK else case
        if first not in state:
            sv = state["server_task"]
            libraries = server_inputs(sv, home, evidence / "server-install.log", offline)
            through = max(c for c in task["cases"] if c[0] == case[0]) if first == "N01" else case
            session = multiplayer.Session(evidence / "network", identity, task, through)
            try:
                verified = session.run(task, sv, home, jar, state["driver"], state["arguments"], libraries)
            except ERRORS as exc:
                raise ValueError(f"{session.case} step {session.step}: {reason(exc)}") from exc
            state[first] = dict(exit_code=0, sha256=task["sha256"], authentication="offline",
                                lease_id=session.session["lease_id"], anchor=first, through=through,
                                verified=artifacts.fingerprint(verified))
        return state[first]
    if "observation" in state:
        return state["observation"]
    run = LOCAL / "client-runs" / batch_folder.name / state["id"]
    captures = evidence / "client" / state["id"]
    captures.mkdir(parents=True)
    state["observation"] = client.play(task, home, jar, state["driver"], state["arguments"],
                                       case, run, captures, cases=state["cases"])
    return state["observation"]


def run_group(batch, task, cases, attempt, folder, source, offline, *, node="local",
              prepared=None, unavailable=None):
    """Execute an indivisible client session, server lifecycle or multiplayer session."""
    require(cases in task["sessions"] and attempt > 0, "Unexpected session selection")
    frozen = batch["frozen"]
    layer = task["layer"]
    roles = {"L2": ["A"], "L3": ["server"], "L4": ["server", "A", "B"]}[layer]
    state = dict(id=unique_id(), cases=cases, prepared=prepared or Prepared())
    if layer == "L4":
        state["server_task"] = next(t for t in frozen["tasks"] if t["task_id"] == task["server_task_id"])
    if not unavailable and task["status"] == "READY" and not set(cases).intersection(task["driver_gaps"]):
        current = coordinator.assign([task], [local_node(multiplayer=layer == "L4")])[task["task_id"]]
        if current["status"] != "READY":
            unavailable = ("BLOCKED", current["reason"])
    rows = []
    for case in cases:
        fallback = layer == "L2" and rows and rows[0]["status"] == "FAIL"
        if fallback:
            # An interrupted shared process cannot attest any later case.
            # Retry the remainder separately without discarding the failure.
            state = dict(id=unique_id(), cases=[case], prepared=state["prepared"])
        evidence = folder / "evidence" / task["task_id"] / case / str(attempt)
        evidence.mkdir(parents=True)
        identity = dict(plan_id=batch["plan_id"], task_id=task["task_id"], case_id=case,
                        session_id=state["id"], attempt=attempt, node=node)
        write_json(evidence / "session.json", dict(identity, task=task, roles=dict.fromkeys(roles, "local"),
                                                  session_cases=state["cases"]))
        start = time.monotonic()
        if case in task["exempt"]:
            status, message = "N/A", task["exempt"][case]
        elif task["status"] != "READY":
            status, message = task["status"], task["reason"]
        elif case in task["driver_gaps"]:
            status, message = "BLOCKED", "No adapter for this runtime and case"
        elif unavailable:
            status, message = unavailable
        elif rows and rows[0]["status"] != "PASS" and not fallback:
            status, message = "NOT_RUN", f"Requires successful {cases[0]} in this session"
        else:
            try:
                data = run_case(state, task, case, evidence, folder, frozen["artifacts"][task["target"]],
                                source, offline, identity)
                write_json(evidence / "observed.json", data)
                status, message = "PASS", "All adapter assertions passed and the process exited cleanly"
            except ERRORS as exc:
                started = any((evidence / d).exists() for d in ("server", "client", "network"))
                missing = isinstance(exc, (FileNotFoundError, ImportError)) and not started
                status, message = ("BLOCKED" if missing else "FAIL"), reason(exc)
        row = dict(identity, status=status, expected=frozen["cases"][case]["acceptance"], observed=message,
                   elapsed_seconds=round(time.monotonic() - start, 3), files=report.inventory(evidence))
        write_json(evidence / "result.json", row)
        rows.append(row)
    if layer == "L3" and rows and all(row["status"] == "PASS" for row in rows):
        server.clean_temporary_files(LOCAL / "server-runs" / folder.name / state["id"])
    return rows


def restore(batch, prior, folder, result):
    """Verify before copying any attempt. Never alter a prior batch."""
    previous = read_state(prior)
    report.merge(batch, [(prior.parent, previous)], partial=True)
    latest = {}
    for row in previous["results"]:
        key = row["task_id"], row["case_id"]
        if key[0] not in batch["assigned"]:
            continue
        path = Path("evidence") / key[0] / key[1] / str(row["attempt"])
        original = prior.parent / path
        require(original == original.resolve() and report.inventory(original) == row["files"],
                "Missing or changed retry evidence")
        require(read_state(original / "result.json") == row, "Mismatched prior result")
        shutil.copytree(original, folder / path)
        result["results"].append(row)
        if row["attempt"] > latest.get(key, {}).get("attempt", 0):
            latest[key] = row
    return latest


def execute(batch, args, source):
    frozen = batch["frozen"]
    folder = LOCAL / "reports" / unique_id()
    folder.mkdir(parents=True, exist_ok=False)
    require(folder.resolve() == folder, "Unexpected report directory link")
    if source:
        shutil.copyfile(source, folder / "artifacts.json")
    else:
        artifacts.manifest(folder, {})
    write_json(folder / f"{args.kind}-plan.json", batch)
    result = dict(plan_id=batch["plan_id"], results=[])
    prior = restore(batch, args.resume.resolve(), folder, result) if args.resume else {}
    report_path = folder / f"{args.kind}-report.json"
    print("Report:", report_path, flush=True)
    tasks = {t["task_id"]: t for t in frozen["tasks"]}
    primary = next(n["name"] for n in batch["nodes"] if n["primary"])
    prepared = Prepared()
    pending = []
    for session in batch["sessions"]:
        key = session["task_id"]
        if key not in batch["assigned"]:
            continue
        task = tasks[key]
        previous = [prior.get((key, case), {}) for case in session["cases"]]
        if all(row.get("status") in ("PASS", "N/A", "NO_STABLE") for row in previous):
            continue
        item = dict(session, attempt=max(row.get("attempt", 0) for row in previous) + 1)
        if task["layer"] == "L4":
            server_key = task["server_task_id"]
            if not all(prior.get((server_key, c), {}).get("status") == "PASS" for c in ("S01", "S02")):
                item["requires"] = server_key
        pending.append(item)

    def run(session, prerequisite):
        task = tasks[session["task_id"]]
        cases = session["cases"]
        node = session["node"]
        attempt = session["attempt"]
        blocked = None
        if not prerequisite:
            blocked = ("NOT_RUN", "Requires successful S01 and S02")
        elif session["status"] != "READY":
            blocked = ("BLOCKED", session["reason"])
        elif args.pool and not batch["live_pool"]:
            blocked = ("BLOCKED", "Pool has no live execution channel")
        if not blocked and session["ready"]:
            print(f"Start {task['target']} {task['runtime_mc']} {' '.join(cases)} on {node}", flush=True)
            if node != primary:
                try:
                    return node_pool.dispatch(args.pool, node, batch, task, cases, attempt, folder, source, args.offline)
                except ERRORS as exc:
                    blocked = ("FAIL", f"Worker {node}: {reason(exc)}")
        return run_group(batch, task, cases, attempt, folder, source, args.offline, node=node,
                         prepared=prepared, unavailable=blocked)

    def save(rows):
        for row in rows:
            task = tasks[row["task_id"]]
            print(task["target"], task["runtime_mc"], row["case_id"], row["status"], row["observed"], flush=True)
        result["results"].extend(rows)
        if any(r["status"] in ("PASS", "FAIL") for r in rows):
            write_json(report_path, result)

    started = time.monotonic()
    scheduling.parallel(pending, batch["nodes"], args.jobs, run, save)
    result["wall_seconds"] = round(time.monotonic() - started, 3)
    write_json(report_path, result)
    summary = report.finish(folder, batch, result)
    print("Summary:", folder / "summary.md", summary["counts"])
    return int(not summary["shard_passed" if args.shard else "selected_passed"])
