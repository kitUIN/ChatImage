"""Simulate per-node resource reservations without starting processes or opening sockets."""
from collections import Counter, defaultdict
from copy import deepcopy
import hashlib
from itertools import product
from math import isfinite
from pathlib import PurePosixPath
import time
import uuid

from worker import validate_nodes


# Planning budgets in MiB, overridable by task. They are not performance samples.
BUDGETS = {"build": (3072, 3072), "client": (2048, 2048), "server": (1536, 1024)}
SINGLE = {"L1": "build", "L2": "A", "L3": "server"}
LOCAL_PLAYERS = {"A": "ChatImageA", "B": "ChatImageB"}


def _placements(layer, nodes, placement):
    if layer in SINGLE:
        for name in nodes:
            yield {SINGLE[layer]: name}
    elif layer == "L4":
        primary = next(name for name, n in nodes.items() if n["primary"])
        for name in nodes:
            if placement == "split":
                if name != primary:
                    yield {"server": primary, "A": primary, "B": name}
            else:
                yield {"server": name, "A": name, "B": name}
    else:
        raise ValueError(f"Unknown task layer {layer}")


def _requirements(task, nodes, roles):
    """Check the entire shape before reserving any account or slot."""
    demands = defaultdict(Counter)
    issues = []
    for role, name in roles.items():
        node = nodes[name]
        kind = "client" if role in ("A", "B") else role
        java = task.get("server_java", task.get("java")) if role == "server" else task.get("java")
        if java and java not in node["java"]:
            issues.append(f"{role} on {name}: missing Java {java}")
        if role == "server" and not node["eula"]:
            issues.append(f"server on {name}: no EULA consent")
        if kind == "client":
            if not node["identities"] and not _singleplayer(task) and not _offline_pair(task):
                issues.append(f"{role} on {name}: no authorized identity")
            driver = task.get("driver_sha256")
            if driver and "drivers" in node and driver not in node["drivers"]:
                issues.append(f"{role} on {name}: missing client driver")
        demand = demands[name]
        demand["jobs"] = 1  # A server and two clients are one L4 job.
        demand["graphics" if kind == "client" else f"{kind}_slots"] += 1
        for field, default in zip(("memory_mb", "disk_mb"), BUDGETS[kind]):
            amount = task.get(f"{kind}_{field}", default)
            if type(amount) is not int or amount < 0:
                raise ValueError(f"Invalid {kind}_{field} budget")
            demand[field] += amount
        for field, count in demand.items():
            if field != "jobs" and count > node[field]:
                issues.append(f"{role} on {name}: needs {count} {field}, available {node[field]}")
    return demands, issues


def _singleplayer(task):
    return task["layer"] == "L2" and task.get("singleplayer") is True


def _offline_pair(task):
    return task["layer"] == "L4" and task.get("authentication") == "offline"


def identity_keys(identities, identity_node=None):
    """Loopback names are exclusive on their host. Account aliases are exclusive pool-wide."""
    scope = identity_node.casefold() if identity_node is not None else None
    return {(scope, name.casefold()) for name in identities.values()}


def _identities(task, nodes, roles, busy):
    if _singleplayer(task):
        return {}
    if _offline_pair(task):
        keys = identity_keys(LOCAL_PLAYERS, roles["server"])
        return LOCAL_PLAYERS.copy() if keys.isdisjoint(busy) else None
    clients = [role for role in ("A", "B") if role in roles]
    pools = [nodes[roles[role]]["identities"] for role in clients]
    for names in product(*pools):
        identities = dict(zip(clients, names))
        keys = identity_keys(identities)
        if len(keys) == len(clients) and keys.isdisjoint(busy):
            return identities
    return None


def _choices(task, nodes, placement, *, whole_node=False):
    if _offline_pair(task) and (placement != "local" or (not whole_node and set(nodes) != {"local"})):
        return [], "Offline test identities require local loopback"
    choices, failures = [], []
    for roles in _placements(task["layer"], nodes, placement):
        if whole_node and "eligible_nodes" in task and not set(roles.values()).issubset(task["eligible_nodes"]):
            failures.append(f"No compatible driver on {next(iter(roles.values()))}")
            continue
        demands, issues = _requirements(task, nodes, roles)
        if not issues and _identities(task, nodes, roles, set()) is None:
            issues.append("A and B require distinct authorized identities")
        if issues:
            failures.extend(issues)
        else:
            choices.append((roles, demands))
    return choices, "; ".join(dict.fromkeys(failures)) or "B needs a separate worker for split placement"


def _duration(task):
    value = task.get("estimated_seconds")
    if value is None:
        return 1
    if type(value) not in (int, float) or not isfinite(value) or value <= 0:
        raise ValueError("Expected a positive duration estimate")
    return value


def assign(tasks, nodes, *, placement="local", jobs=1, whole_node=False):
    """Longest predicted jobs first, with atomic resource and identity reservations.

    start/end are scheduling units, not measured times. A task lacking historical
    estimates gets weight 1. This evaluates only capacity, independently of the
    artifact/catalog status and any future runtime checks.
    """
    if type(jobs) is not int or jobs < 1 or placement not in ("local", "split"):
        raise ValueError("Expected positive jobs and local or split placement")
    nodes = {n["name"]: dict(n, jobs=jobs) for n in validate_nodes(nodes)}
    tasks = list(tasks)
    if len({t["task_id"] for t in tasks}) != len(tasks):
        raise ValueError("Duplicate task_id in assignment")
    result, pending = {}, {}
    used = defaultdict(Counter)
    occupied, completed = set(), set()
    workload = Counter()
    active = []
    now = 0

    def block(key, reason):
        result[key] = dict(roles={}, identities={}, status="BLOCKED", reason=reason, start=None, end=None)

    # An eligible group reserves its two clients before dispatching more independent
    # work on the same nodes. L3 can therefore drain into L4 even on a busy pool.
    prerequisites = {t["server_task_id"] for t in tasks if "server_task_id" in t}

    def priority(task):
        group = 0 if task["layer"] == "L4" else 1 if task["task_id"] in prerequisites else 2
        return group, -_duration(task), task["task_id"]

    for task in sorted(tasks, key=priority):
        key = task["task_id"]
        choices, reason = _choices(task, nodes, placement, whole_node=whole_node)
        if choices:
            pending[key] = (task, choices)
        else:
            block(key, reason)

    while pending:
        draining = set()
        for key, (task, choices) in list(pending.items()):
            server = task.get("server_task_id")
            if server in pending or server in result and server not in completed:
                if server in result and result[server]["status"] == "BLOCKED":
                    block(key, f"server task {server} blocked: {result[server]['reason']}")
                    del pending[key]
                continue
            # Prefer less-loaded workers on ties, making parallel plans reproducible.
            for roles, demands in sorted(choices, key=lambda c: sum(workload[n] for n in c[1])):
                if draining.intersection(demands):
                    continue
                if any(used[n][resource] + amount > nodes[n][resource]
                       for n, demand in demands.items() for resource, amount in demand.items()):
                    continue
                identities = _identities(task, nodes, roles, occupied)
                if identities is None:
                    continue
                end = now + _duration(task)
                for name, demand in demands.items():
                    used[name].update(demand)
                    workload[name] += end - now
                identity_node = roles["server"] if _offline_pair(task) else None
                keys = identity_keys(identities, identity_node)
                occupied.update(keys)
                active.append((end, key, demands, keys))
                result[key] = dict(roles=roles, identities=identities, identity_node=identity_node,
                                   status="READY", reason="",
                                   start=now, end=end, estimated_seconds=task.get("estimated_seconds"),
                                   resources={n: dict(d) for n, d in demands.items()})
                del pending[key]
                break
            else:
                if task["layer"] == "L4":
                    draining.update(choices[0][1])

        if pending and not active:
            raise ValueError("Invalid or cyclic server task dependency")
        if active:
            now = min(record[0] for record in active)
            remaining = []
            for record in active:
                end, key, demands, keys = record
                if end != now:
                    remaining.append(record)
                    continue
                completed.add(key)
                occupied.difference_update(keys)
                for name, demand in demands.items():
                    used[name].subtract(demand)
            active = remaining
    return result


class LeaseBook:
    """Single coordinator's attempt state. Nodes only report their own roles.

    The caller supervises processes and verifies role-specific assertions. COMPLETE
    means all roles returned evidence and were released, never a game verdict.
    """

    def __init__(self, ttl, clock=time.monotonic):
        if not isfinite(ttl) or ttl <= 0:
            raise ValueError("Lease duration must be positive")
        self.ttl, self.clock = ttl, clock
        self._leases = {}
        self.late = []

    def issue(self, plan_id, task_id, attempt, assignment):
        self.expire()
        if assignment.get("status") != "READY" or not assignment.get("roles"):
            raise ValueError("A complete reservation is required")
        if type(attempt) is not int or attempt < 1:
            raise ValueError("Invalid attempt")
        owners = assignment["roles"]
        identity_node = assignment.get("identity_node")
        if identity_node is not None and (set(owners) != {"server", "A", "B"}
                                          or set(owners.values()) != {identity_node}
                                          or assignment["identities"] != LOCAL_PLAYERS):
            raise ValueError("Offline identities require all roles on the same node")
        keys = identity_keys(assignment["identities"], identity_node)
        for row in self._leases.values():
            same = (plan_id, task_id) == (row["plan_id"], row["task_id"])
            if same and attempt <= row["attempt"]:
                raise ValueError("Attempt already issued")
            if row["state"] == "COMPLETE" or row["released"] == row["roles"].keys():
                continue
            # A failed reservation remains quarantined until *all* its roles
            # acknowledge cleanup, including a disconnected worker.
            if (same or keys.intersection(identity_keys(row["identities"], row["identity_node"]))
                    or row["state"] == "FAILED" and set(owners.values()).intersection(row["roles"].values())):
                raise ValueError("Previous reservation has not been released")
        lease = uuid.uuid4().hex
        self._leases[lease] = dict(plan_id=plan_id, task_id=task_id, attempt=attempt, state="ACTIVE",
                                   roles=dict(owners), identities=dict(assignment["identities"]),
                                   identity_node=identity_node,
                                   deadlines=dict.fromkeys(owners.values(), self.clock() + self.ttl),
                                   released=set(), evidence={}, reason="")
        return lease

    def expire(self):
        now = self.clock()
        for row in self._leases.values():
            if row["state"] != "ACTIVE":
                continue
            waiting = {node for role, node in row["roles"].items() if role not in row["released"]}
            lost = sorted(n for n in waiting if row["deadlines"][n] <= now)
            if lost:
                row.update(state="FAILED", reason=f"Expired lease on {', '.join(lost)}")

    def _owned(self, lease, node, role=None):
        self.expire()
        row = self._leases.get(lease)
        if not row or node not in row["deadlines"] or role is not None and row["roles"].get(role) != node:
            raise ValueError("Unknown lease, node or role")
        return row

    def renew(self, lease, node):
        row = self._owned(lease, node)
        if row["state"] != "ACTIVE":
            return False
        row["deadlines"][node] = self.clock() + self.ttl
        return True

    def evidence(self, lease, node, role, relative, data, size, sha256):
        row = self._owned(lease, node, role)
        path = PurePosixPath(relative)
        if (not path.parts or path.as_posix() != relative or path.is_absolute() or ".." in path.parts
                or "\\" in relative or ":" in relative):
            raise ValueError("Invalid evidence path")
        if len(data) != size or hashlib.sha256(data).hexdigest() != sha256:
            raise ValueError("Evidence length or SHA-256 mismatch")
        record = dict(size=size, sha256=sha256)
        if row["state"] != "ACTIVE" or role in row["released"]:
            self.late.append(dict(lease=lease, role=role, path=relative, **record))
            return False
        files = row["evidence"].setdefault(role, {})
        if files.setdefault(relative, record) != record:
            row.update(state="FAILED", reason=f"Conflicting evidence from {role}")
            return False
        return True

    def finish(self, lease, node, role, *, complete, exit_code, released):
        """Acknowledge release only after process, port and identity cleanup."""
        row = self._owned(lease, node, role)
        if type(complete) is not bool or type(released) is not bool or type(exit_code) is not int:
            raise ValueError("Malformed role exit record")
        if role in row["released"]:
            return
        if row["state"] == "ACTIVE":
            if not complete or exit_code != 0:
                row.update(state="FAILED", reason=f"{role} unexpected exit {exit_code}")
            elif role not in row["evidence"]:
                row.update(state="FAILED", reason=f"Missing evidence from {role}")
            elif not released:
                row.update(state="FAILED", reason=f"{role} cleanup not confirmed")
        if released:
            row["released"].add(role)
        if row["state"] == "ACTIVE" and row["released"] == row["roles"].keys():
            row["state"] = "COMPLETE"

    def snapshot(self, lease):
        self.expire()
        row = deepcopy(self._leases[lease])
        row["released"] = sorted(row["released"])
        return row
