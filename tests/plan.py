"""Expand release artifacts into an offline, deterministic L2/L3/L4 matrix."""
from collections import Counter, defaultdict
import hashlib
import io
import json
from pathlib import Path
import re
import zipfile

from mc_catalog import (PREVIEW, SERVERS, differences, index, load_catalog, normalize,
                        numeric, prerelease, sha256, sourced)
from mc_env import LOADERS, ROOT, mod_targets, projects, version_key


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def expand(spec, releases):
    """mc-publish closed intervals and ChatImage's explicit 3+ item lists."""
    spec = spec.strip()
    tokens = spec[1:-1].split(",") if spec.startswith("[") and spec.endswith("]") else [spec]
    versions = [normalize(v.strip()) for v in tokens]
    missing = set(versions) - set(releases)
    if missing:
        raise ValueError(f"Unknown release(s) in {spec}: {sorted(missing)}")
    if len(versions) != 2:
        return sorted(set(versions), key=numeric)
    start, end = map(numeric, versions)
    if start > end:
        raise ValueError(f"Reversed Minecraft release interval {spec}")
    return sorted({v for v in releases if start <= numeric(v) <= end}, key=numeric)


def jar_constraints(jar, loader):
    """Extract dependency constraints from the verified release bytes."""
    if loader == "bukkit":
        return {}  # Server plugins have no client mod loader constraints.
    if loader == "fabric":
        metadata = json.loads(jar.read("fabric.mod.json"))
        depends = dict(metadata["depends"])
        result = {"minecraft": depends.pop("minecraft"), "loader": depends.pop("fabricloader"),
                  "java": depends.pop("java", "*")}
        modules = {}
        for entry in metadata.get("jars", []):
            with zipfile.ZipFile(io.BytesIO(jar.read(entry["file"]))) as nested:
                if "fabric.mod.json" in nested.namelist():
                    mod = json.loads(nested.read("fabric.mod.json"))
                    if mod["id"] in depends:
                        modules[mod["id"]] = mod["version"]
        result.update(required=depends, bundled=modules)
        return result

    try:
        import tomllib
    except ImportError:  # Python 3.10
        import tomli as tomllib
    path = "META-INF/neoforge.mods.toml"
    if loader != "neoforge" or path not in jar.namelist():
        path = "META-INF/mods.toml"
    metadata = tomllib.loads(jar.read(path).decode("utf-8-sig"))
    deps = {d["modId"]: d["versionRange"] for d in metadata["dependencies"]["chatimage"]
            if d.get("mandatory", d.get("type", "required") == "required")}
    return {"minecraft": deps.pop("minecraft"), "loader": deps.pop(loader), "required": deps}


def _version(value):
    # Release builds compare after beta builds of the same number. The package
    # templates also use a trailing "-" for an inclusive prerelease boundary.
    match = re.fullmatch(r"(\d+(?:\.\d+)*)(?:-(?:beta|alpha)?)?(?:\+[\w.-]+)?", value)
    if not match:
        raise ValueError(f"Unsupported version {value!r}")
    parts = list(numeric(match[1]))
    while parts and not parts[-1]:
        parts.pop()
    return tuple(parts), "-" not in value.split("+")[0]


def supports(spec, version):
    """Compare only known Fabric predicates and Maven ranges. Unknown syntax blocks the row."""
    if isinstance(spec, list):
        return any(supports(item, version) for item in spec)
    if not isinstance(spec, str) or not spec.strip():
        raise ValueError(f"Invalid constraint {spec!r}")
    spec = spec.strip()
    if spec == "*":
        return True
    current = _version(version)
    if spec.startswith(("[", "(")) and spec.endswith((")", "]")):
        bounds = spec[1:-1].split(",")
        if len(bounds) == 1 and spec == f"[{bounds[0]}]":
            return current == _version(bounds[0])
        if len(bounds) == 2 and any(bounds):
            low, high = (b.strip() for b in bounds)
            return ((not low or current > _version(low) or spec[0] == "[" and current == _version(low))
                    and (not high or current < _version(high) or spec[-1] == "]" and current == _version(high)))
        raise ValueError(f"Unsupported range {spec}")
    for condition in spec.split():
        op, value = re.fullmatch(r"(>=|<=|<|>|=)?(.*)", condition).groups()
        bound = _version(value)
        if not {">=": current >= bound, "<=": current <= bound, ">": current > bound,
                "<": current < bound, "=": current == bound}[op or "="]:
            return False
    return True


def _template_versions(loader):
    """Estimate missing builds using the template's exact target branches, never generated files."""
    versions = {}
    target = None
    for line in (ROOT / loader / "origin/gradle.properties").read_text(encoding="utf-8-sig").splitlines():
        if directive := re.match(r"#\s*(?:ELSE )?IF\s+(.+)", line):
            target = directive[1].strip()
        elif re.match(r"#\s*(?:END IF|ELSE)\b", line):
            target = None
        elif target and (match := re.fullmatch(r"#\s*minecraft_version\s*=\s*([\d.]+)\s*", line)):
            versions[target] = match[1]
    return versions


def declarations(targets):
    """Mirror matrix.sh's publication fallback."""
    templates = {loader: _template_versions(loader) for loader in LOADERS}
    for target in sorted(targets, key=version_key):
        loader, suffix = target.split("-")
        path = ROOT / loader / target / "support_version.txt"
        spec = path.read_text(encoding="utf-8-sig").strip() if path.is_file() else ""
        yield target, spec or suffix, templates[loader].get(target, suffix)


def publication_mismatches(targets):
    """matrix.sh also sees unmarked directories, e.g. leftovers from another branch."""
    return sorted(path.name for loader in LOADERS for path in (ROOT / loader).iterdir()
                  if path.is_dir() and path.name != "origin" and path.name not in targets)


def candidates(targets, artifacts, releases):
    for target, spec, estimate in declarations(targets):
        loader = target.split("-")[0]
        artifact = artifacts.get(target, {})
        raw_build = artifact.get("build_mc") or artifact.get("minecraft_version") or estimate
        build = normalize(raw_build)
        constraints = artifact.get("constraints", {})
        metadata = constraints.get("minecraft", "*")
        reasons = []
        try:
            published = expand(spec, releases)
        except ValueError as exc:
            reasons.append(str(exc))
            # A missing endpoint must not erase the known declared versions.
            published = [normalize(v) for v in re.findall(r"\b\d+\.\d+(?:\.\d+)?\b", spec)]
        explicit = set()
        for value in metadata if isinstance(metadata, list) else [metadata]:
            if isinstance(value, str):
                exact = value.strip()
                exact = exact[1:-1] if exact.startswith("[") and exact.endswith("]") else exact.removeprefix("=")
                if re.fullmatch(r"\d+\.\d+(?:\.\d+)?", exact):
                    explicit.add(normalize(exact))
        if not artifact or artifact.get("error") or not sha256(artifact.get("sha256")):
            reasons.append(artifact.get("error") or "Missing verified release JAR")
        elif not {"loader", "minecraft"}.issubset(constraints):
            reasons.append("Missing JAR constraints")
        for runtime in sorted(set(published) | {build} | explicit, key=numeric):
            issues = list(reasons)
            if runtime not in releases:
                issues.append(f"Missing Minecraft release {runtime}")
            conflict = False
            try:
                if not supports(metadata, runtime):
                    conflict = True
                    issues.append(f"JAR minecraft constraint {metadata} rejects {runtime}")
            except ValueError as exc:
                issues.append(str(exc))
            if runtime in published:
                basis = "declared+build" if runtime == build else "declared"
            else:
                basis = "build-only" if runtime == build else "metadata-only"
            yield dict(target=target, loader=loader, build_mc=raw_build, runtime_mc=runtime, publish_spec=spec,
                       build_source="artifact" if artifact.get("build_mc") or artifact.get("minecraft_version")
                       else "template", basis=basis, constraints=constraints, sha256=artifact.get("sha256"),
                       jar=Path(artifact["file"]).name if artifact.get("file") else None,
                       status="FAIL" if conflict else "BLOCKED" if issues else "READY",
                       reason="; ".join(issues))


def _channel(row):
    if prerelease(row):
        return "preview"
    return str(row.get("stability", "")).lower()


def _lock_issues(build, lock, constraints, client, fallback):
    if not build:
        return ["Locked build no longer in the upstream catalog"]
    missing = []
    if not sourced(build) or (_channel(build) != "stable" and not fallback):
        missing.append("Missing release evidence (channel, source, basis, checked date)")
    if not sha256(build.get("sha256")):
        missing.append("Missing distribution SHA-256")
    java = build.get("java")
    if type(java) != int or java < 1:
        missing.append("Missing Java version")
    elif not supports(constraints.get("java", "*"), str(java)):
        missing.append(f"Java {java} rejected by JAR metadata")
    if not lock:
        return [*missing, "Missing dependency lock"]
    if lock.get("sha256") != build.get("sha256"):
        missing.append("Distribution SHA-256 differs from lock")
    deps = lock.get("dependencies")
    if not isinstance(deps, dict) or not all(name and sha256(h) for name, h in deps.items()):
        missing.append("Missing or incomplete dependency lock")
    elif "dependencies" in build and build["dependencies"] != deps:
        missing.append("Dependency SHA-256 differs from lock")
    if client and not sha256(lock.get("driver_sha256")):
        missing.append("Missing release client driver lock")
    for name, version in constraints.get("required", {}).items():
        installed = constraints.get("bundled", {}).get(name)
        if not installed and isinstance(deps, dict) and name in deps:
            installed = lock.get("versions", {}).get(name)
        if not installed or not supports(version, installed):
            missing.append(f"Missing compatible module {name} {version}")
    return missing


def _task(layer, pair, status, reason, **fields):
    task = {k: pair[k] for k in ("target", "loader", "build_mc", "runtime_mc", "sha256")}
    task.update(layer=layer, profile=None, java=None, loader_version=None, server=None,
                server_build=None, server_loader_version=None)
    task.update(fields)
    task["task_id"] = layer + "-" + digest(task)[:24]
    task.update(status=status, reason=reason)
    return task


def _branches(pair, server, entries, decision):
    client = server is None
    layer = "L2" if client else "L3"
    profile = "minimal" if client else None
    # Decide separately for each MC release and for client vs. native server.
    # A missing lock for a stable build must remain visible.
    allow_fallback = (pair["loader"] in ("forge", "neoforge") and
                      server in (None, pair["loader"]) and
                      (not decision or decision["status"] == "NO_STABLE") and
                      not any(_channel(build) == "stable" for build, _ in entries))
    offered = False
    used_fallback = False
    for build, lock in entries:
        row = build or lock
        loader_version = row["loader_version"]
        channel = _channel(row)
        fallback = allow_fallback and channel in ("latest", "preview")
        if channel in ("latest", "preview") and not fallback:
            continue
        offered = True
        used_fallback |= fallback
        problems = [pair["reason"]] if pair["reason"] else []
        applies = True
        try:
            applies = supports(pair["constraints"].get("loader", "*"), loader_version)
            problems.extend(_lock_issues(build, lock, pair["constraints"], client, fallback))
        except ValueError as exc:
            problems.append(str(exc))
        fields = dict(server=server, loader_version=loader_version, java=row.get("java"),
                      dependencies=lock.get("dependencies", {}))
        if fallback:
            fields["channel"] = channel
        if client:
            fields.update(client_build=row["build"], client_sha256=row.get("sha256"),
                          driver_sha256=lock.get("driver_sha256"))
        else:
            fields.update(server_build=row["build"], server_sha256=row.get("sha256"),
                          server_loader_version=loader_version)
        status = "FAIL" if pair["status"] == "FAIL" else "BLOCKED" if problems else "READY"
        if not applies:
            status, problems = "N/A", [f"JAR loader constraint rejects {loader_version}"]
        yield _task(layer, pair, status, "; ".join(problems), profile=profile, **fields)
        if client and pair["loader"] == "fabric":
            upstream, pinned = build.get("apis", {}), lock.get("apis", {})
            for api in sorted(upstream.keys() | pinned.keys()):
                if PREVIEW.search(api):
                    continue
                extra = list(problems)
                if not sha256(pinned.get(api)) or pinned[api] != upstream.get(api):
                    extra.append(f"Missing or changed Fabric API {api} lock")
                state = "BLOCKED" if extra and status == "READY" else status
                yield _task(layer, pair, state, "; ".join(extra), profile="with-api",
                            api_version=api, api_sha256=pinned.get(api), **fields)
    if offered:
        if decision and not (used_fallback and decision["status"] == "NO_STABLE"):
            raise ValueError(f"Conflicting branch decision for {pair['runtime_mc']} {pair['loader']} {server}")
        return
    if decision and sourced(decision):
        state = decision["status"]
        message = f"{decision['basis']} ({decision['source']}, {decision['checked']})"
    else:
        state = "BLOCKED"
        message = "Missing stable catalog evidence" if not entries else "Only prereleases; no verified branch decision"
    if pair["status"] == "FAIL":
        state = "FAIL"
    reason = "; ".join(filter(None, (pair["reason"], message)))
    yield _task(layer, pair, state, reason, server=server, profile=profile)


def _network(pair, server, client, build):
    status = "READY"
    errors = []
    for side in (server, client):
        if side["status"] != "READY":
            status = side["status"]
            errors.append(side["reason"])
    version = client["loader_version"]
    if version and version in build.get("incompatible_clients", []):
        status, errors = "N/A", ["Incompatible client according to server catalog"]
    elif version and version not in build.get("clients", []):
        errors.append("Client/server compatibility not established")
        if status == "READY":
            status = "BLOCKED"
    channels = {name: side["channel"] for name, side in (("client_channel", client), ("server_channel", server))
                if "channel" in side}
    return _task("L4", pair, status, "; ".join(dict.fromkeys(errors)), server_task_id=server["task_id"],
                 client_task_id=client["task_id"], server=server["server"], server_build=server["server_build"],
                 server_loader_version=server.get("server_loader_version"), server_java=server["java"],
                 java=client["java"], loader_version=version, profile=client["profile"],
                 api_version=client.get("api_version"), driver_sha256=client.get("driver_sha256"),
                 client_sha256=client.get("client_sha256"), dependencies=client.get("dependencies", {}), **channels)


def matrix(artifacts=None, catalog=None, *, targets=None):
    """Pure planning. Only read the checkout and local snapshots, never invoke a build or fetch a file."""
    catalog = load_catalog() if catalog is None else catalog
    full_checkout = targets is None
    targets = mod_targets(projects() if full_checkout else targets)
    if not targets:
        raise ValueError("Empty build target set")
    releases = {normalize(v) for v in (catalog["releases"] if "releases" in catalog else load_catalog()["releases"])}
    upstream, locks, gaps = (index(catalog, name) for name in ("builds", "locks", "gaps"))
    by_branch = defaultdict(list)
    for key in sorted(upstream.keys() | locks.keys()):
        by_branch[key[:3]].append((upstream.get(key, {}), locks.get(key, {})))
    rows = list(candidates(targets, artifacts or {}, releases))
    assessments, tasks = [], []
    for pair in rows:
        mc, loader = pair["runtime_mc"], pair["loader"]
        client_key = (mc, loader, "")
        clients = list(_branches(pair, None, by_branch[client_key], gaps.get(client_key)))
        tasks.extend(clients)
        official = defaultdict(list)
        for server in SERVERS:
            assessment = dict(target=pair["target"], runtime_mc=mc, server=server)
            if server in LOADERS and server != loader:
                assessments.append(dict(assessment, status="N/A", reason=f"Requires {server} JAR", task_ids=[]))
                continue
            key = (mc, loader, server)
            servers = list(_branches(pair, server, by_branch[key], gaps.get(key)))
            tasks.extend(servers)
            statuses = {job["status"] for job in servers}
            state = next(s for s in ("FAIL", "BLOCKED", "READY", "NO_STABLE", "N/A") if s in statuses)
            reason = "; ".join(dict.fromkeys(job["reason"] for job in servers if job["reason"]))
            assessments.append(dict(assessment, status=state, reason=reason, task_ids=[j["task_id"] for j in servers]))
            for job in servers:
                if job["status"] in ("N/A", "NO_STABLE"):
                    continue
                version = job["loader_version"]
                if version and server == loader:
                    official[version].append(job["task_id"])
                elif version:
                    job["control_task_ids"] = list(official[version])
                build = upstream.get((*key, version, job["server_build"]), {})
                for client in clients:
                    if client["status"] != "N/A":
                        tasks.append(_network(pair, job, client, build))
    totals = Counter(t["layer"] for t in tasks)
    counts = dict(targets=len(targets), minecraft=len({p["runtime_mc"] for p in rows}), pairs=len(rows),
                  assessments=len(assessments), L2=totals["L2"], L3=totals["L3"], L4=totals["L4"])
    return dict(candidates=rows, assessments=assessments, tasks=tasks, counts=counts,
                prereleases=[list(key) for key, record in sorted(upstream.items()) if prerelease(record)],
                publication_mismatches=publication_mismatches(targets) if full_checkout else [],
                catalog_sha256=digest(catalog), catalog_changes=differences(locks, upstream, locked=True))
