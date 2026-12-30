"""Shared CLI, case selection and immutable release test plans."""
from collections import Counter
import csv
import json
from pathlib import Path
import re
import sys

import artifacts
import coordinator
import incremental
from mc_env import LOCAL, ROOT
import plan
import scheduling
import worker


def register(commands):
    for kind in ("client", "server", "check"):
        combined = kind == "check"
        label = "client and server" if combined else kind
        cmd = commands.add_parser(kind if combined else kind + "-test", allow_abbrev=False,
                                  help=f"Plan or run {label} release checks")
        target = cmd.add_mutually_exclusive_group(required=True)
        target.add_argument("--target")
        target.add_argument("--all", action="store_true")
        target.add_argument("--affected", action="store_true", help="Select targets with relevant Git changes")
        cmd.add_argument("--mode", choices=("fast", "full", "release"), default="fast" if combined else None,
                         help="Git impact, all implemented checks, or strict isolated acceptance")
        cmd.add_argument("--base", default="HEAD", help="Local Git base for incremental selection")
        cmd.add_argument("--mc", type=plan.normalize)
        cmd.add_argument("--loader-version")
        cmd.add_argument("--profile", choices=("minimal", "with-api"))
        if kind != "client":
            cmd.add_argument("--server", choices=plan.SERVERS)
            cmd.add_argument("--server-build")
            cmd.add_argument("--placement", choices=("local", "split"), default="local")
        else:
            cmd.set_defaults(server=None, server_build=None, placement="local")
        cases = cmd.add_mutually_exclusive_group()
        cases.add_argument("--scenario", nargs="+")
        cases.add_argument("--suite", choices=(["boot", "smoke", "network", "full"] if combined else
                                               ["boot", "smoke" if kind == "client" else "network", "full"]))
        cmd.add_argument("--plan", action="store_true", help="Print JSON only, no downloads or writes")
        source = cmd.add_mutually_exclusive_group()
        source.add_argument("--artifacts", type=Path, help="Frozen artifacts.json from mc.py build")
        source.add_argument("--build", action="store_true", help="Build selected targets once before execution")
        cmd.add_argument("--catalog", type=Path)
        cmd.add_argument("--pool", help="Named pool configuration in tests/.local/pools/")
        cmd.add_argument("--jobs", type=int, default=2 if combined else 1, help="Maximum simultaneous sessions per node")
        cmd.add_argument("--graphics", type=int, help="Limit local concurrent graphical clients")
        cmd.add_argument("--shard", metavar="I/N", help="Run one deterministic 1-based shard of the plan")
        cmd.add_argument("--resume", type=Path, help="Retry incomplete or unsuccessful cases from a matching report")
        cmd.add_argument("--offline", action="store_true", help="Use cached Forge installations")
        cmd.set_defaults(kind=kind)


def case_table(kind):
    if kind == "check":
        return {**case_table("client"), **case_table("server")}
    path = ROOT / "docs" / f"ChatImage-{kind.title()}-Cases.csv"
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    table = {r["case_id"]: r for r in rows}
    if len(table) != len(rows) or not rows or any(not re.fullmatch(r"[\w-]+", key) for key in table):
        raise ValueError(f"Empty or duplicate cases in {path.name}")
    return table


def case_ids(args, table):
    if args.scenario:
        selected = set(args.scenario)
        if selected - table.keys():
            raise ValueError(f"Unknown cases: {sorted(selected - table.keys())}")
    elif args.mode == "full" and not args.suite:
        selected = set(table).intersection((*incremental.CLIENT, *incremental.SERVER))
    else:
        suite = args.suite or ("full" if args.mode == "release" or args.plan and args.all else
                               "smoke" if args.kind == "client" else "boot")
        selected = {k for k, row in table.items() if suite == "full" or row["suite"] in ("boot", suite)}
        if suite == "network":
            selected.discard("boot")
    if args.kind != "client":
        if any(k[0].isupper() and k != "S01" for k in selected):
            selected.update(("S01", "S02"))
        # A targeted network step needs the same connection and preceding messages.
        for name in list(selected):
            if name.startswith("N"):
                selected.update(f"N{i:02}" for i in range(1, int(name[1:])))
    return [k for k in table if k in selected]


def exemption(task, row):
    condition = row["applies_to"]
    if condition == "client_commands" and task["target"] == "forge-1.16.5":
        return "Forge 1.16.5 has no client commands"
    if condition == "live_preview" and task["runtime_mc"] not in ("1.19", "1.19.1", "1.19.2"):
        return "No legacy chat preview"
    if condition == "awt_paste" and sys.platform == "darwin":
        return "macOS text paste path"
    if condition == "hybrid" and task["server"] in ("fabric", "forge", "neoforge"):
        return "Plugins require a hybrid server"
    return ""


def select(tasks, args, cases, impact=None):
    layers = {"client": {"L2"}, "server": {"L3", "L4"}, "check": {"L2", "L3", "L4"}}[args.kind]
    selected = []
    for row in tasks:
        if row["layer"] not in layers:
            continue
        filters = {"target": args.target, "runtime_mc": args.mc}
        if row["layer"] != "L2":
            filters.update(server=args.server, server_build=args.server_build)
        if row["layer"] != "L3":
            filters.update(profile=args.profile, loader_version=args.loader_version)
        if any(value is not None and row[key] != value for key, value in filters.items()):
            continue
        names = [c for c in cases if ("L2" if c[0].islower() else "L3" if c.startswith("S") else "L4") == row["layer"]]
        if impact is not None:
            rule = impact["targets"].get(row["target"])
            if rule is None:
                continue
            if args.mode == "fast" and not (args.suite or args.scenario):
                affected = rule["client" if row["layer"] == "L2" else "server"]
                names = [c for c in names if c in affected]
        if names:
            selected.append(dict(row, cases=names, singleplayer=row["layer"] == "L2"))
    if args.kind != "client" and (args.profile or args.loader_version) and any(c.startswith(("N", "R")) for c in cases):
        linked = {t["server_task_id"] for t in selected if t["layer"] == "L4"}
        selected = [t for t in selected if t["layer"] != "L3" or t["task_id"] in linked]
    if not selected and impact is None:
        raise ValueError("No matching release tasks or cases")
    return selected


def latest_manifest():
    # Reports from development tests and evidence copies cannot become build inputs.
    snapshots = [p for p in (LOCAL / "reports").glob("*/artifacts.json") if (p.parent / "report.json").is_file()]
    return max(snapshots, key=lambda p: p.stat().st_mtime_ns, default=None)


def runner_fingerprint():
    base = ROOT / "tests"
    paths = [*base.glob("*.py"), *(base / "drivers").rglob("*"), *(base / "clients").glob("*.py"),
             *(base / "servers").glob("*.py"), base / "requirements.txt"]
    return artifacts.fingerprint({p.relative_to(base).as_posix(): artifacts.digest(p.read_bytes())
                                  for p in paths if p.is_file() and not p.name.startswith("test_")})


def shard_tasks(tasks, spec):
    if not spec:
        return [t["task_id"] for t in tasks]
    if not re.fullmatch(r"[1-9]\d*/[1-9]\d*", spec):
        raise ValueError("Use --shard I/N, starting with 1")
    index, count = map(int, spec.split("/"))
    groups = {}
    for task in tasks:
        groups.setdefault(task.get("server_task_id", task["task_id"]), []).append(task)
    if index > count or count > len(groups):
        raise ValueError("Empty or invalid shard")
    # Keep S01/S02 and dependent pairings together. Case count is a fallback when no timings exist.
    def weight(group):
        return sum(t.get("estimated_seconds") or max(1, len(t["cases"])) for t in group)

    loads = [0] * count
    output = []
    for group in sorted(groups.values(), key=weight, reverse=True):
        slot = loads.index(min(loads))
        loads[slot] += weight(group)
        if slot == index - 1:
            output.extend(t["task_id"] for t in group)
    return output


def make_plan(args, artifact_path):
    if args.jobs < 1 or (args.pool and not re.fullmatch(r"[\w-]+", args.pool)):
        raise ValueError("Expected positive jobs and a valid node pool name")
    if args.placement == "split" and not args.pool:
        raise ValueError("Split placement needs --pool and two nodes")
    if args.graphics is not None and (args.graphics < 0 or args.pool):
        raise ValueError("Use a nonnegative local --graphics limit or configure slots in the pool")
    if args.build and args.resume:
        raise ValueError("Resume uses the original artifact manifest, omit --build")
    table = case_table(args.kind)
    automatic = args.mode == "fast" and not (args.suite or args.scenario)
    cases = list(table) if automatic else case_ids(args, table)
    catalog = plan.load_catalog(args.catalog)
    entries = artifacts.load(artifact_path)
    matrix = plan.matrix(entries, catalog)
    targets = {r["target"] for r in matrix["candidates"]}
    if args.target and args.target not in targets:
        raise ValueError("Unknown mod target")
    impact = incremental.analyze([args.target] if args.target else targets, args.base) if args.affected or automatic else None
    raw = matrix.pop("tasks")
    tasks = select(raw, args, cases, impact)
    if not tasks and impact is not None:
        # Distinguish a clean checkout from a typo in the requested runtime.
        select(raw, args, cases)
    paired = any(t["layer"] == "L4" for t in tasks)
    live = False
    if args.pool:
        import node_pool
        live = node_pool.enabled(args.pool)
    if live and args.placement == "split" and not args.plan:
        raise ValueError("Offline multiplayer requires the server and both players on one worker")
    if not args.pool or (live and args.placement == "local"):
        for task in tasks:
            if task["layer"] != "L2":
                task["authentication"] = "offline"
    nodes = (worker.load_pool(LOCAL / "pools" / (args.pool + ".json")) if args.pool else
             [scheduling.local_capacity(paired, args.jobs, args.graphics)])
    if args.placement == "split" and not any(t["layer"] == "L4" for t in tasks):
        raise ValueError("Split placement requires network cases")
    from clients import forge as client
    from servers import forge as server
    starts = Counter()
    applicable = set()
    for task in tasks:
        if live and task["layer"] in ("L2", "L4"):
            task["eligible_nodes"] = [n["name"] for n in nodes if client.supports(task, node=n)]
        task["sessions"] = scheduling.groups(task, args.mode)
        task["exempt"] = {k: reason for k in task["cases"] if (reason := exemption(task, table[k]))}
        active = set(task["cases"]) - task["exempt"].keys()
        if task["status"] not in ("N/A", "NO_STABLE"):
            applicable.update(active)
        else:
            active.clear()
        if task["layer"] == "L2":
            compatible = bool(task["eligible_nodes"]) if live else client.supports(task)
            task["driver_gaps"] = sorted(active - set(client.SCENARIOS) if compatible else active)
            starts["clients"] += sum(bool(active.intersection(g)) for g in task["sessions"]) + int("settings" in active)
        elif task["layer"] == "L3":
            task["driver_gaps"] = [] if server.supports(task) else sorted(active)
            starts["servers"] += len(active)
        else:
            from multiplayer import supported_cases
            supported = set().union(*(supported_cases(task, node=n) for n in nodes)) if live else supported_cases(task)
            task["driver_gaps"] = sorted(active - supported)
            groups = len({k if k.startswith("R") else "network" for k in active})
            starts["clients"] += 2 * groups
            starts["servers"] += groups + int("R05" in active)
    if tasks and args.scenario and not applicable.intersection(args.scenario):
        raise ValueError("No applicable requested scenarios in the selection")
    if tasks and args.scenario:
        missing = set(args.scenario) - {c for t in tasks for c in t["cases"]}
        if missing:
            raise ValueError(f"No matching runtime for requested scenarios: {sorted(missing)}")
    # Volatile free resources and scheduling order do not define the task or attempt.
    environment = [{key: n.get(key) for key in ("name", "os", "arch", "java", "drivers")} for n in nodes]
    frozen = dict(format=1, kind=args.kind, mode=args.mode or "isolated", catalog=catalog, artifacts=entries,
                  runner=runner_fingerprint(), impact=impact,
                  environment=environment, placement=args.placement, tasks=tasks, cases=table,
                  timeout_s=dict(install=900, startup=240, login=120, handshake=60, action=420, shutdown=60),
                  **matrix)
    allocation = coordinator.assign(tasks, nodes, placement=args.placement, jobs=args.jobs, whole_node=live)
    sessions = scheduling.plan_sessions(tasks, nodes, allocation, args, live)
    excluded = [name for name in table if name not in cases] if args.mode == "full" and not (
        args.suite or args.scenario) else []
    return dict(plan_id=artifacts.fingerprint(frozen), frozen=frozen, allocation=allocation,
                nodes=nodes, jobs=args.jobs, sessions=sessions, live_pool=live,
                shard=args.shard, assigned=shard_tasks(tasks, args.shard),
                scope=dict(tasks=len(tasks), cases=sum(len(t["cases"]) for t in tasks),
                           sessions=len(sessions), runnable_sessions=sum(s["ready"] for s in sessions),
                           unimplemented=excluded, no_changes=not tasks,
                           statuses=dict(Counter(t["status"] for t in tasks)),
                           estimated_starts=dict(starts), median_seconds=None, p95_seconds=None,
                           account_seconds=None, disk_peak_mb=None))


def main(args, build=None):
    path = args.artifacts.resolve() if args.artifacts else None if args.build else latest_manifest()
    batch = make_plan(args, path)
    if args.plan:
        print(json.dumps(batch, indent=2))
        return 0
    if batch["scope"]["no_changes"]:
        print("NO_CHANGES: no game checks are affected. Nothing was executed.")
        return 0
    if args.build:
        names = sorted({t["target"] for t in batch["frozen"]["tasks"] if t["task_id"] in batch["assigned"]})
        path = build(args, names)
        batch = make_plan(args, path)
    from release_run import execute
    return execute(batch, args, path)
