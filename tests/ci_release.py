"""Resolve ChatImage's release matrix from generated projects and check Maven coordinates."""
import json
import os
import re
import sys
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from mc_env import ROOT, mod_targets, projects, required_jdk

MAVEN = "https://maven.kituin.fun/releases/io/github/kituin"
MC = r"\d+\.\d+(?:\.\d+)?"
VERSION = r"\d+(?:\.\d+)+(?:[.-][a-zA-Z0-9.-]+)?"


def read_version(name="version.txt"):
    value = (ROOT / name).read_text(encoding="utf-8-sig").strip()
    if not re.fullmatch(VERSION, value):
        raise ValueError(f"Invalid version in {name}")
    return value


def output(name, value):
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as stream:
        print(f"{name}={value}", file=stream)


def game_versions(spec):
    """support_version.txt uses individual IDs, inclusive patch ranges and explicit lists."""
    if re.fullmatch(MC, spec):
        return [spec]
    if not re.fullmatch(rf"\[{MC}(?:,\s*{MC})*\]", spec):
        raise ValueError(f"Invalid game versions: {spec}")
    versions = [v.strip() for v in spec[1:-1].split(",")]
    if len(versions) != 2:
        return versions
    start, end = [list(map(int, v.split("."))) for v in versions]
    first, last = (v[2] if len(v) == 3 else 0 for v in (start, end))
    if start[:2] != end[:2] or first > last:
        raise ValueError(f"Expected an ascending patch range: {spec}")
    base = f"{start[0]}.{start[1]}"
    return [base if n == 0 else f"{base}.{n}" for n in range(first, last + 1)]


def bukkit_row(mod):
    # The Bukkit API baseline determines the filename, not the supported Minecraft versions.
    target, = [name for name in projects() if name.startswith("bukkit-")]
    baseline = target.split("-", 1)[1]
    games = game_versions((ROOT / "bukkit" / target / "support_version.txt").read_text(encoding="utf-8-sig").strip())
    if baseline not in games or len(set(games)) != len(games):
        raise ValueError(f"Invalid Bukkit support list for {target}")
    version = f"{mod}+{baseline}+bukkit"
    return dict(target=target, loader="bukkit", java=str(required_jdk(target)), mod=mod,
                version=version, file=f"ChatImage-{version}.jar",
                loaders=["bukkit", "spigot", "paper"], games=games)


def matrix(configs, *, include_bukkit=False):
    mod = read_version()
    rows = []
    for config in configs:
        loader, mc = config["mc-loader"], config["mc-version"]
        target = f"{loader}-{mc}"
        if loader not in ("fabric", "forge", "neoforge") or not re.fullmatch(MC, mc):
            raise ValueError(f"Invalid mod target: {target}")
        properties = ROOT / loader / target / "gradle.properties"
        fields = dict(re.findall(r"(?m)^(\w+)[ \t]*=[ \t]*(\S+)", properties.read_text(encoding="utf-8-sig")))
        actual = fields["minecraft_version_name" if loader == "forge" else "minecraft_version"]
        if (not re.fullmatch(MC, actual) or fields["maven_group"] != "io.github.kituin"
                or fields["mod_name"] != "ChatImage"):
            raise ValueError(f"Unexpected publication coordinates for {target}")
        version = f"{mod}+{actual}+{loader}"
        rows.append(dict(target=target, loader=loader, java=str(required_jdk(target)), mod=mod,
                         version=version, file=f"ChatImage-{version}.jar",
                         loaders=config["publish-loaders"].split(),
                         games=game_versions(config["publish-version"])))
    if not rows or len({row["file"] for row in rows}) != len(rows):
        raise ValueError("Empty matrix or duplicate release filenames")
    if sorted(row["target"] for row in rows) != sorted(mod_targets(projects())):
        raise ValueError("Release matrix does not match the declared mod targets")
    if include_bukkit:
        rows.append(bukkit_row(mod))
    return {"include": rows}


def maven_exists(artifact, version):
    base = f"{MAVEN}/{artifact}/{version}/{artifact}-{version}"
    results = []
    for ext in ("pom", "jar"):
        try:
            with urlopen(Request(f"{base}.{ext}", method="HEAD"), timeout=30) as response:
                if response.status != 200:
                    raise ValueError(f"Unexpected HTTP {response.status} for {base}.{ext}")
                results.append(True)
        except HTTPError as error:
            if error.code != 404:
                raise
            results.append(False)
    if results[0] != results[1]:
        raise ValueError(f"Incomplete Maven publication (POM/JAR mismatch): {base}")
    return results[0]


if __name__ == "__main__":
    if sys.argv[1:] == ["matrix"]:
        plan = matrix(json.loads(os.environ["TARGETS"])["config"],
                      include_bukkit=os.environ.get("INCLUDE_BUKKIT") == "true")
        core = read_version("code_version.txt")
        if not maven_exists("ChatImageCode", core):
            sys.exit(f"Missing ChatImageCode {core} at {MAVEN}/ChatImageCode/{core}/. Publish the core first.")
        output("matrix", json.dumps(plan, separators=(",", ":")))
    elif sys.argv[1:] == ["maven"]:
        version = os.environ["VERSION"]
        if not re.fullmatch(rf"{VERSION}\+{MC}\+(fabric|forge|neoforge)", version):
            sys.exit("Invalid Maven version")
        exists = maven_exists("ChatImage", version)
        print(f"{version}: {'already published, skipping' if exists else 'new Maven coordinate'}")
        output("exists", json.dumps(exists))
    else:
        sys.exit("Usage: ci_release.py matrix|maven")
