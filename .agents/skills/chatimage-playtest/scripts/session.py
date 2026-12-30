"""Prepare an isolated ChatImage module without touching generated projects or saves."""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import zipfile

LOADERS = ("fabric", "forge", "neoforge")
MARKERS = {".placeholder", "support_version.txt", "gradle/wrapper/gradle-wrapper.jar",
           "gradle/wrapper/gradle-wrapper.properties"}
ROOT_FILES = {"version.txt", "code_version.txt", ".idea/ModAliasState.xml",
              ".idea/ModMultiLoaders.xml", "init.sh", "init.ps1", "jdk_rules.sh",
              "matrix.sh", "matrix.ps1"}


def git(*args):
    return subprocess.check_output(["git", *args])


def target_for(name):
    parts = name.split("/", 2)
    if len(parts) == 3 and parts[0] in LOADERS and parts[2] in MARKERS:
        if re.fullmatch(parts[0] + r"-\d[\w.-]*", parts[1]):
            return parts[1]


def input_file(name, target, historical=False):
    if name in ROOT_FILES or target_for(name) == target:
        return True
    if re.fullmatch(r"tool/ModMultiVersionTool[^/]*\.jar|\.github/workflows/test_\w+\.yml", name):
        return True
    loader = target.split("-")[0]
    # A historical snapshot may predate the 26.x template migration.
    roots = ("origin/", f"{loader}/origin/")
    if historical:
        roots += ("version-overlays/",)
    return (name.startswith(roots)
            and not {".gradle", "build", "run", "out", "saves", "logs"}.intersection(name.split("/")))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", nargs="?", help="e.g. forge-1.20. Omit to list targets.")
    parser.add_argument("--ref", help="Git commit or ref. Default: working tree including new sources.")
    parser.add_argument("--parent", type=Path, help="Parent for a fresh temporary session outside the repo")
    parser.add_argument("--java", default="java", help="Java executable for ModMultiVersionTool")
    args = parser.parse_args()
    repo = Path(os.fsdecode(git("rev-parse", "--show-toplevel")).strip()).resolve()
    os.chdir(repo)
    sha = git("rev-parse", "--verify", "--end-of-options", (args.ref or "HEAD")+"^{commit}").decode().strip()
    archive = None
    if args.ref:
        archive = zipfile.ZipFile(io.BytesIO(git("archive", "--format=zip", sha)))
        files = {f.filename for f in archive.infolist() if not f.is_dir()}
    else:
        tracked = git("ls-files", "-z", "--cached").split(b"\0")
        new = git("ls-files", "-z", "--others", "--exclude-standard").split(b"\0")
        # Generated wrappers can outlive their target after switching branches.
        paths = tracked + [n for n in new if b"/gradle/wrapper/" not in n
                           or b"/origin/" in n]
        files = {os.fsdecode(n) for n in paths if n and Path(os.fsdecode(n)).is_file()}

    def read(name):
        if archive:
            return archive.read(name)
        path = Path(name)
        if path.is_symlink() or not path.resolve().is_relative_to(repo):
            raise SystemExit(f"Unexpected source link: {name}")
        return path.read_bytes()

    targets = {t for n in files if (t := target_for(n))}
    if not targets:
        parser.error("No ChatImage module markers found in this revision")
    if not args.target:
        for target in sorted(targets, key=lambda s: (s.split("-")[0], list(map(int, re.findall(r"\d+", s))))):
            loader, version = target.split("-", 1)
            support = f"{loader}/{target}/support_version.txt"
            label = read(support).decode("utf-8-sig").strip() if support in files else ""
            print(f"{target}\t{label or version}")
        return
    if args.target not in targets:
        parser.error("Unknown module. Run without a target to list this revision's build directories.")
    parent = (args.parent or Path(tempfile.gettempdir())).resolve()
    if not parent.is_dir() or parent.is_relative_to(repo):
        parser.error("--parent must be an existing directory outside the project")
    session = Path(tempfile.mkdtemp(prefix="ci-game-", dir=parent))
    evidence = session / "evidence"
    evidence.mkdir()
    source = session / "source"
    fingerprint = hashlib.sha256()
    for name in sorted(n for n in files if input_file(n, args.target, historical=bool(args.ref))):
        dest = (source / name).resolve()
        if not dest.is_relative_to(source) or "\\" in name or ":" in name:
            raise SystemExit(f"Unexpected source path: {name}")
        dest.parent.mkdir(parents=True, exist_ok=True)
        data = read(name)
        dest.write_bytes(data)
        fingerprint.update(name.encode() + b"\0" + hashlib.sha256(data).digest())

    jars = list((source / "tool").glob("ModMultiVersionTool*.jar"))
    if len(jars) != 1:
        raise SystemExit(f"Expected one generation tool, found {len(jars)} in {source}")
    log = evidence / "generate.log"
    with log.open("wb") as stream:
        result = subprocess.run([args.java, "-jar", str(jars[0])], cwd=source, stdout=stream,
                                stderr=subprocess.STDOUT, timeout=180)
    module = source / args.target.split("-")[0] / args.target
    required = ["build.gradle", "gradle.properties", "gradlew", "gradlew.bat",
                "gradle/wrapper/gradle-wrapper.jar", "gradle/wrapper/gradle-wrapper.properties"]
    missing = [name for name in required if not (module / name).is_file()]
    if result.returncode or missing:
        raise SystemExit(f"Generation failed ({result.returncode}), missing {missing}. See {log}")
    (module / "gradlew").chmod(0o755)
    props = dict(re.findall(r"(?m)^(\w+)[ \t]*=[ \t]*(\S+)",
                            (module / "gradle.properties").read_text(encoding="utf-8-sig")))
    if not props.get("minecraft_version"):
        raise SystemExit(f"No active minecraft_version. See {log}")
    keys = ("minecraft_version", "minecraft_version_name", "targetJavaVersion", "loader_version",
            "fabric_version", "forge_version", "neo_version")
    info = {"module": str(module), "evidence": str(evidence), "target": args.target,
            "source": "commit" if args.ref else "worktree", "base_commit": sha,
            "input_sha256": fingerprint.hexdigest(), "mod_version": (source / "version.txt").read_text().strip(),
            "code_version": (source / "code_version.txt").read_text().strip(),
            **{k: props[k] for k in keys if k in props}}
    payload = json.dumps(info, indent=2, ensure_ascii=False)
    (session / "session.json").write_text(payload + "\n", encoding="utf-8")
    # Escape non-ASCII on the pipe so PowerShell's code page cannot alter paths.
    print(json.dumps(info, indent=2))


if __name__ == "__main__":
    main()
