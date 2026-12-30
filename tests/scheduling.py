"""Plan and dispatch real processes at session granularity, with one writer for results."""
from collections import Counter, defaultdict
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait

import coordinator
import worker


def local_capacity(paired, jobs, graphics=None):
    node = worker.local_node(multiplayer=paired or jobs > 1 or bool(graphics and graphics > 1))
    if node["graphics"] and graphics is not None:
        node["graphics"] = graphics
    if node["graphics"] > 1:
        free = node.get("video_memory_mb")
        if free is not None:
            node["graphics"] = min(node["graphics"], max(1, free // 1024))
    return node


def groups(task, mode):
    from clients.forge import sessions
    cases = task["cases"]
    if task["layer"] == "L2":
        return sessions(cases, mode)
    if task["layer"] == "L3":
        return [cases]
    # N steps are a single test with live barriers. Every recovery scenario
    # needs a fresh world, including in fast mode.
    network = [case for case in cases if case.startswith("N")]
    return ([network] if network else []) + [[c] for c in cases if c.startswith("R")]


def plan_sessions(tasks, nodes, allocation, args, live):
    """Expand a task into the smallest independently placeable groups."""
    primary = next(n["name"] for n in nodes if n.get("primary"))
    planned, active = [], []
    for task in tasks:
        key = task["task_id"]
        for cases in task["sessions"]:
            unit = dict(task, task_id=key + "/" + cases[0], cases=cases)
            if task["layer"] == "L4":
                unit["server_task_id"] += "/S01"
            runnable = (task["status"] == "READY" and not set(cases).issubset(task["exempt"])
                        and not set(cases).intersection(task["driver_gaps"]))
            planned.append((task, unit, runnable))
            if runnable:
                active.append(unit)
    slots = coordinator.assign(active, nodes, placement=args.placement, jobs=args.jobs, whole_node=live)
    result = []
    for task, unit, runnable in planned:
        key = task["task_id"]
        place = slots.get(unit["task_id"], allocation[key])
        node = next(iter(place["roles"].values()), primary)
        result.append(dict(task_id=key, cases=unit["cases"], node=node, ready=runnable and
                           place["status"] == "READY", **place))
    return result


def parallel(sessions, capacities, jobs, run, save):
    """Respect per-node budgets on actual completion, never on predicted end times.

    'run' receives a session and its prerequisite verdict. Only the coordinator
    calls 'save', which persists the rows before any dependent can start.
    """
    pending = sorted(sessions, key=lambda s: (s.get("start") or 0, s["task_id"][:2] != "L3"))
    used = defaultdict(Counter)
    active, verdicts = {}, {}
    occupied = set()
    limits = {node["name"]: dict(node, jobs=jobs) for node in capacities}
    with ThreadPoolExecutor(max_workers=max(1, min(len(pending), len(limits) * jobs))) as executor:
        while pending or active:
            for session in list(pending):
                node, prerequisite = session["node"], session.get("requires")
                if prerequisite and prerequisite not in verdicts:
                    continue
                demand = session["resources"][node] if session["ready"] else {"jobs": 1}
                identities = coordinator.identity_keys(session.get("identities", {}), session.get("identity_node"))
                if identities & occupied:
                    continue
                if any(used[node][k] + v > limits[node][k] for k, v in demand.items()):
                    continue
                occupied.update(identities)
                used[node].update(demand)
                pending.remove(session)
                future = executor.submit(run, session, verdicts.get(prerequisite, True))
                active[future] = (node, demand, identities)
            if not active:
                raise ValueError("Unschedulable session or missing server prerequisite")
            done, _ = wait(active, return_when=FIRST_COMPLETED)
            for future in done:
                node, demand, identities = active.pop(future)
                occupied.difference_update(identities)
                used[node].subtract(demand)
                rows = future.result()
                save(rows)
                for row in rows:
                    if row["case_id"] == "S02":
                        verdicts[row["task_id"]] = row["status"] == "PASS"
