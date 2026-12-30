"""Pin the exact byte stream checked while mc.py still owns the build lock."""
import hashlib
import io
import json
from pathlib import Path
import stat
import zipfile

import mc_project
import verify_v2_jars as verify
from mc_env import projects
from verify_v2_jars import require


def digest(data):
    return hashlib.sha256(data).hexdigest()


def fingerprint(value):
    return digest(json.dumps(value, sort_keys=True, separators=(",", ":")).encode())


def freeze(folder, target, row, markers):
    from plan import jar_constraints
    path, release = verify.artifact(target, dict(row, ok=True), markers)
    core = verify.MAVEN.read_bytes()
    with zipfile.ZipFile(io.BytesIO(core)) as archive:
        reference = verify.core_files(archive)
    data = path.read_bytes()
    packaging = verify.inspect_jar(target, data, release, reference)
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        constraints = jar_constraints(archive, target.split("-")[0])
    destination = folder / "jars" / path.name
    destination.parent.mkdir(exist_ok=True)
    with destination.open("xb") as stream:
        stream.write(data)
    destination.chmod(stat.S_IREAD)
    return dict(file=path.name, release=release, target=target, build_mc=row["minecraft_version"],
                mod_version=row["mod_version"], code_version=row["code_version"],
                commit=row["base_commit"], input_sha256=row["input_sha256"], size=len(data),
                sha256=digest(data), core_sha256=digest(core), packaging=packaging, constraints=constraints,
                core_source=f"mavenLocal:io.github.kituin:ChatImageCode:{verify.CODE_VERSION}")


def manifest(folder, rows):
    entries = {name: row["artifact"] if row.get("ok") else
               {"error": f"{row['stage']} failed", "build_mc": row.get("minecraft_version")}
               for name, row in sorted(rows.items())}
    path = folder / "artifacts.json"
    mc_project.write_json(path, {"format": 1, "targets": entries, "sha256": fingerprint(entries)})
    path.chmod(stat.S_IREAD)


def snapshot(folder, target, entry, markers, core_hash):
    require(entry["target"] == target and entry["mod_version"] == verify.VERSION
            and entry["code_version"] == verify.CODE_VERSION, "stale target or version")
    require(entry["core_sha256"] == core_hash, "reference core changed")
    require(mc_project.fingerprint_inputs(target, markers) == entry["input_sha256"], "stale source inputs")
    path = folder / "jars" / entry["file"]
    require(path.name == entry["file"] == f"ChatImage-{entry['release']}.jar"
            and path.resolve() == path and path.parent == folder / "jars", "invalid snapshot path")
    data = path.read_bytes()
    require(entry["size"] == len(data) and entry["sha256"] == digest(data), "artifact digest mismatch")
    return path, data


def load(path):
    """Check existing snapshots only. Never substitute jars from a later build."""
    from plan import jar_constraints
    if path is None:
        return {}
    doc = mc_project.read_state(path)
    require(isinstance(doc, dict) and doc.get("format") == 1 and isinstance(doc.get("targets"), dict)
            and fingerprint(doc["targets"]) == doc.get("sha256"), "invalid or stale artifacts.json")
    targets = projects()
    require(not doc["targets"].keys() - targets.keys(), "artifacts from unknown targets")
    core_hash = digest(verify.MAVEN.read_bytes()) if verify.MAVEN.is_file() else None
    entries = {}
    for name, row in doc["targets"].items():
        require(isinstance(row, dict), "invalid artifact entry")
        entries[name] = dict(row)
        if row.get("error"):
            continue
        try:
            _, data = snapshot(path.parent, name, row, targets[name], core_hash)
            with zipfile.ZipFile(io.BytesIO(data)) as archive:
                constraints = jar_constraints(archive, name.split("-")[0])
                require(row.get("constraints", constraints) == constraints, "JAR constraint drift")
                entries[name]["constraints"] = constraints
        except (ValueError, KeyError, TypeError, OSError, zipfile.BadZipFile) as exc:
            entries[name]["error"] = f"invalid snapshot for {name}: {exc}"
    return entries
