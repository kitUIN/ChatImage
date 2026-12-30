"""Discover installed JDKs and map changed inputs to ChatImage build targets."""
from pathlib import Path
import os
import re
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]
LOCAL = ROOT / "tests" / ".local"
LOADERS = ("fabric", "forge", "neoforge")
# Bukkit produces a server plugin and has no mod development runtime.
BUILD_LOADERS = (*LOADERS, "bukkit")
VERSIONS = ("version.txt", "code_version.txt")
WRAPPER = ("gradle/wrapper/gradle-wrapper.jar", "gradle/wrapper/gradle-wrapper.properties")
MARKERS = (".placeholder", "support_version.txt", *WRAPPER)
EXE = ".exe" if os.name == "nt" else ""


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def files(*options):
    return {os.fsdecode(p) for p in git("ls-files", "-z", *options).split(b"\0") if p}


def version_key(target):
    loader, value = target.split("-", 1)
    return loader, tuple(map(int, value.split(".")))


def mod_targets(targets):
    return [target for target in targets if target.split("-")[0] in LOADERS]


def projects():
    # An untracked generated wrapper can outlive its target after switching branches.
    markers = [f"{loader}/*/{file}" for loader in BUILD_LOADERS for file in MARKERS[:2]]
    paths = files("--cached", "--", *BUILD_LOADERS)
    paths.update(files("--others", "--exclude-standard", "--", *markers))
    targets = {}
    for name in paths:
        parts = name.split("/", 2)
        if len(parts) != 3 or parts[2] not in MARKERS or not (ROOT / name).is_file():
            continue
        loader, target, _ = parts
        if re.fullmatch(loader + r"-\d+(?:\.\d+)*", target):
            targets.setdefault(target, set()).add(name)
    # Include wrappers for new Forge declarations without treating stale wrappers as new projects.
    for path in files("--others", "--exclude-standard", "--", *(f"forge/forge-*/{w}" for w in WRAPPER)):
        target = path.split("/")[1]
        if target in targets:
            targets[target].add(path)
    return dict(sorted(targets.items(), key=lambda item: version_key(item[0])))


def changed_files(base):
    sha = git("rev-parse", "--verify", "--end-of-options", base + "^{commit}").decode().strip()
    ancestor = git("merge-base", sha, "HEAD").decode().strip()
    changes = git("diff", "--name-only", "--no-renames", "-z", ancestor, "--")
    # Generated Gradle projects in the checkout contain many untracked files.
    # Only new templates, markers and tools can enter a generated test project.
    roots = ["origin", "tool", ".idea/ModMultiLoaders.xml"]
    for loader in BUILD_LOADERS:
        roots.extend([loader + "/origin", loader + "/*/.placeholder", loader + "/*/support_version.txt"])
    return {os.fsdecode(p) for p in changes.split(b"\0") if p} | files(
        "--others", "--exclude-standard", "--", *roots)


def template_variant(path):
    """Return the generated class and version family for paired Java templates."""
    match = re.fullmatch(r"(?:(fabric|neoforge)/)?origin/src/main/java/.*/(\w+?)(Legacy|26|26_4)\.java", path)
    return match.groups() if match else None


def affected(targets, changes):
    selected = set()
    for path in changes:
        variant = template_variant(path)
        if variant:
            loader, _, family = variant
            for target in targets:
                platform, version = version_key(target)
                if loader and loader != platform:
                    continue
                if family == "Legacy":
                    if version < (26, 1):
                        selected.add(target)
                elif platform in ("fabric", "neoforge") and version >= (26, 4 if family == "26_4" else 1):
                    selected.add(target)
            continue
        if (path in (*VERSIONS, "init.sh", "init.ps1", "jdk_rules.sh", "matrix.sh", "matrix.ps1",
                     ".idea/ModAliasState.xml", ".idea/ModMultiLoaders.xml")
                or path.startswith(("origin/", "tool/ModMultiVersionTool"))):
            return list(targets)
        for loader in BUILD_LOADERS:
            if path.startswith(loader + "/origin/") or path == f".github/workflows/test_{loader}.yml":
                selected.update(t for t in targets if t.startswith(loader + "-"))
            elif path.startswith(loader + "/"):
                target = path.split("/")[1]
                if target in targets:
                    selected.add(target)
    return [t for t in targets if t in selected]


def required_jdk(target):
    loader, version = version_key(target)
    workflow = ROOT / ".github" / "workflows" / f"test_{loader}.yml"
    rules = re.findall(r'(?m)^\s*JAVA_(\d+)_RULE:\s*["\x27]([^"\x27]+)', workflow.read_text(encoding="utf-8"))
    for major, entries in sorted(rules, key=lambda x: int(x[0]), reverse=True):
        for entry in entries.split(","):
            rule = re.fullmatch(r"(>=|=)(\w+)-([\d.]+)", entry.strip())
            if not rule or rule[2] != loader:
                continue
            boundary = tuple(map(int, rule[3].split(".")))
            if version == boundary or (rule[1] == ">=" and version >= boundary):
                return int(major)
    raise ValueError(f"No JDK rule for {target} in {workflow}")


def jdk_version(home):
    if not all((home / "bin" / (name + EXE)).is_file() for name in ("java", "javac")):
        return None
    release = home / "release"
    if release.is_file():
        match = re.search(r'(?m)^JAVA_VERSION="(?:1\.)?(\d+)', release.read_text(errors="replace"))
        if match:
            return int(match[1])
    return None


def installed_jdks():
    candidates = []
    for name, value in sorted(os.environ.items()):
        if value and re.fullmatch(r"(?:JAVA_\d+_(?:HOME|X64)|JDK_?\d+_HOME|JAVA_HOME)", name):
            candidates.append(Path(value))
    java = shutil.which("java")
    if java:
        candidates.append(Path(java).resolve().parents[1])
    roots = [Path.home() / ".jdks", Path.home() / ".sdkman/candidates/java",
             Path("/usr/lib/jvm"), Path("/Library/Java/JavaVirtualMachines"),
             Path(os.getenv("GRADLE_USER_HOME", Path.home() / ".gradle")) / "jdks"]
    if os.name == "nt":
        roots.extend(Path(os.environ["ProgramFiles"]) / s
                     for s in ("Java", "Eclipse Adoptium", "Zulu", "Microsoft"))
    for root in roots:
        if root.is_dir():
            candidates.extend(sorted(root.glob("*")))
            candidates.extend(sorted(root.glob("*/Contents/Home")))
    result = {}
    for home in candidates:
        major = jdk_version(home)
        if major:
            result.setdefault(major, home.resolve())
    return result


def generator_java(explicit, jdks):
    if explicit:
        path = shutil.which(explicit)
        if not path:
            raise ValueError(f"Generator Java not found: {explicit}")
        return str(Path(path).resolve())
    for major in (21, *sorted(jdks, reverse=True)):
        if major in jdks and major >= 17:
            return str(jdks[major] / "bin" / ("java" + EXE))
    raise ValueError("Install JDK 21 for generation or pass --java /path/to/java")


def gradle_home(target, override, jdks):
    if override:
        home = Path(override).expanduser().resolve()
        if not jdk_version(home):
            raise ValueError(f"Invalid JDK directory: {home}")
        return home
    major = required_jdk(target)
    if major not in jdks:
        raise ValueError(f"{target} requires JDK {major}. Set JAVA_{major}_HOME or use --jdk DIR")
    return jdks[major]


def gradle_env(home):
    return dict(os.environ, JAVA_HOME=str(home), PATH=str(home / "bin") + os.pathsep + os.environ["PATH"])
