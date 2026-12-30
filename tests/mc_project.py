"""Generate a single isolated project, keeping its runtime and incremental cache."""
from contextlib import contextmanager, ExitStack
from pathlib import Path
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
import uuid

from mc_env import BUILD_LOADERS, LOCAL, ROOT, VERSIONS, WRAPPER, files, git

CACHE_SCENARIOS = ("history", "attachment")
SCENARIOS = ("chat", "media", *CACHE_SCENARIOS)
INSTANCES = ("client-a", "client-b", "server", *("smoke-" + name for name in SCENARIOS), "build")


def workspace_path(target, instance):
    loader, _, version = target.partition("-")
    if loader not in BUILD_LOADERS or not re.fullmatch(r"\d+(?:\.\d+)*", version) or instance not in INSTANCES:
        raise ValueError("Invalid test workspace")
    workspace = LOCAL / target / instance
    if workspace.resolve() != workspace:
        raise ValueError(f"Unexpected link in test workspace: {workspace}")
    return workspace


def retry_state_io(operation):
    # Windows can briefly deny opens or replacements while status and stop
    # read the same job state that the supervisor is replacing.
    for attempt in range(6):
        try:
            return operation()
        except PermissionError as exc:
            # CRT file opens may expose only errno 13, without a winerror.
            if os.name != "nt" or getattr(exc, "winerror", None) not in (None, 5, 32) or attempt == 5:
                raise
            time.sleep(0.01 * 2**attempt)


def read_state(path):
    return json.loads(retry_state_io(lambda: path.read_text(encoding="utf-8")))


def write_json(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    retry_state_io(lambda: tmp.replace(path))


def unique_id():
    return time.strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:8]


@contextmanager
def reserve(target, instance):
    # OS locks release on process exit, including crashes.
    path = workspace_path(target, instance).with_suffix(".lock")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a+b") as handle:
        try:
            if os.name == "nt":
                import msvcrt
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            raise ValueError(f"{target} {instance} is busy. Stop it before reusing it.") from exc
        yield


def reset(target, instances):
    with ExitStack() as locks:
        for instance in instances:
            locks.enter_context(reserve(target, instance))
        backup = LOCAL / "backups" / unique_id() / target
        if backup.resolve() != backup:
            raise ValueError("Unexpected link in backup directory")
        moved = []
        for instance in instances:
            module = workspace_path(target, instance) / target.split("-")[0] / target
            for name in ("run", "runs"):
                source = module / name
                if source.is_dir():
                    if source.resolve() != source:
                        raise ValueError(f"Unexpected link: {source}")
                    dest = backup / instance / name
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    source.rename(dest)
                    moved.append(str(dest))
        return moved


def inputs(target, markers):
    loader = target.split("-")[0]
    paths = files("--cached", "--others", "--exclude-standard", "--",
                  "origin", f"{loader}/origin", *VERSIONS,
                  ".idea/ModAliasState.xml", ".idea/ModMultiLoaders.xml",
                  "tool/ModMultiVersionTool*.jar")
    for name in sorted(paths | markers):
        if {".gradle", "run", "runs", "logs", "saves", "out", "build"} & set(name.split("/")):
            continue
        path = ROOT / name
        if path.is_file():
            if path.is_symlink() or not path.resolve().is_relative_to(ROOT):
                raise SystemExit(f"Unexpected source link: {path}")
            yield name


def sync_project(stage, workspace, relative):
    # Update only files produced by the generator. Keep Gradle's incremental
    # outputs, game configuration, worlds and logs across source edits.
    manifest = workspace / "generated.txt"
    previous = set(manifest.read_text(encoding="utf-8").splitlines()) if manifest.exists() else set()
    generated = {p.relative_to(stage).as_posix() for p in (stage / relative).rglob("*") if p.is_file()}
    generated.update(VERSIONS)
    if (stage / "origin/LICENSE").is_file():
        generated.add("origin/LICENSE")
    # Older manifests also tracked external source trees. Retire those entries
    # without touching files outside the generated module or reading them again.
    previous = {name for name in previous if not name.startswith(("version-overlays/", "origin/src/main/resources/"))}
    # Delete stale outputs first, including case-only renames on Windows.
    for name in sorted(previous | generated, key=generated.__contains__):
        dest = workspace / name
        allowed = name in VERSIONS or name == "origin/LICENSE" or name.startswith(relative.as_posix() + "/")
        if not allowed or ".." in Path(name).parts or dest.resolve() != dest:
            raise SystemExit(f"Unexpected generated path: {dest}")
        if name not in generated:
            dest.unlink(missing_ok=True)
        elif not dest.is_file() or (stage / name).read_bytes() != dest.read_bytes():
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(stage / name, dest)
    manifest.write_text("".join(name + "\n" for name in sorted(generated)), encoding="utf-8")
    (workspace / relative / "gradlew").chmod(0o755)


def fingerprint_inputs(target, markers, stage=None):
    """Hash exactly the files copied for generation. Verification omits the copy."""
    fingerprint = hashlib.sha256()
    for name in inputs(target, markers):
        data = (ROOT / name).read_bytes()
        if stage is not None:
            dest = stage / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
        fingerprint.update(name.encode() + b"\0" + hashlib.sha256(data).digest())
    return fingerprint.hexdigest()


def prepare(target, markers, instance, java):
    workspace = workspace_path(target, instance)
    relative = Path(target.split("-")[0]) / target
    workspace.mkdir(parents=True, exist_ok=True)
    log = workspace / "generate.log"
    with tempfile.TemporaryDirectory(dir=LOCAL) as tmp:
        stage = Path(tmp)
        fingerprint = fingerprint_inputs(target, markers, stage)
        jars = list((stage / "tool").glob("ModMultiVersionTool*.jar"))
        if len(jars) != 1:
            raise SystemExit("Expected exactly one tool/ModMultiVersionTool*.jar")
        with log.open("wb") as output:
            result = subprocess.run([java, "-jar", str(jars[0])], cwd=stage,
                                    stdout=output, stderr=subprocess.STDOUT, timeout=180)
        required = ("build.gradle", "gradle.properties", "gradlew", "gradlew.bat", *WRAPPER)
        missing = [name for name in required if not (stage / relative / name).is_file()]
        if result.returncode or missing:
            raise SystemExit(f"Generator exited {result.returncode}, missing {missing}. See {log}")
        props = (stage / relative / "gradle.properties").read_text(encoding="utf-8-sig")
        version = re.search(r"(?m)^minecraft_version[ \t]*=[ \t]*(\S+)", props)
        if not version:
            raise SystemExit(f"No active minecraft_version. See {log}")
        sync_project(stage, workspace, relative)
    fields = dict(re.findall(r"(?m)^(\w+)[ \t]*=[ \t]*(\S+)", props))
    info = {k: fields[k] for k in ("minecraft_version", "targetJavaVersion", "loader_version",
                                    "fabric_version", "forge_version", "neo_version") if k in fields}
    info.update(target=target, instance=instance, module=str(workspace / relative),
                input_sha256=fingerprint, source="worktree",
                base_commit=git("rev-parse", "HEAD").decode().strip(),
                mod_version=(workspace / "version.txt").read_text().strip(),
                code_version=(workspace / "code_version.txt").read_text().strip())
    write_json(workspace / "session.json", info)
    return info
