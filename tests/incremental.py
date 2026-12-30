"""Map Git inputs to the game checks to run in fast mode. No workspace writes."""
from collections import defaultdict
import csv
from pathlib import PurePosixPath
import re

from clients.forge import SCENARIOS
import mc_env
from multiplayer import NETWORK


# Order follows the drivers. Actual availability of each runtime and its dependencies
# is still checked by the normal release planner.
CLIENT = tuple(SCENARIOS)
SERVER = ("S01", "S02", *NETWORK, "R01")
CASES = {"client": "docs/ChatImage-Client-Cases.csv", "server": "docs/ChatImage-Server-Cases.csv"}
MEDIA = ("media", "gif")
CACHE = (*MEDIA, "attachment", "history")
RULES = {
    "translations": (("boot", "chat"), ()),
    "assets": (("boot",), ()),
    "settings": (("boot", "chat", "media"), ()),
    "media": (MEDIA, ()),
    "input": (("chat", "attachment"), ()),
    "commands": (("chat", "commands", "media", "attachment"), ()),
    "messages": (("chat", "commands", *MEDIA, "attachment"), SERVER),
    "cache": (CACHE, SERVER),
    "protocol": (("world", "chat", "attachment", "history"), SERVER),
    "client-driver": (CLIENT, ()),
    "cache-driver": (("attachment", "history"), ()),
    "frame-evidence": (MEDIA, SERVER),
    "server-driver": ((), SERVER),
    "all": (CLIENT, SERVER),
}

# Tests and evidence are not build inputs. Include only the harness files that
# change an actual release run and leave ordinary unit tests to check_runner.py.
HARNESS = {
    CASES["client"]: "client-driver",
    CASES["server"]: "server-driver",
    "tests/catalog.json": "all",
    "tests/fixtures.py": "frame-evidence",
    "tests/frames.py": "frame-evidence",
    "tests/mc_cache.py": "cache-driver",
    "tests/mc_smoke.py": "client-driver",
    "tests/multiplayer.py": "server-driver",
    "tests/network_evidence.py": "server-driver",
    "tests/v2_events.py": "server-driver",
    "tests/transfer.py": "protocol",
}


def changed_files(base):
    """Keep staged/unstaged changes, both sides of renames, and new nonignored inputs."""
    extras = [*HARNESS, "tests/clients", "tests/servers", "tests/drivers/forge-*",
              ".idea/ModAliasState.xml", ".github/workflows/test_*.yml",
              *(f"forge/forge-*/{name}" for name in mc_env.WRAPPER)]
    return mc_env.changed_files(base) | mc_env.files("--others", "--exclude-standard", "--", *extras)


def _rule(path):
    """Narrow only known inputs. Unknown code, packaging and generation changes run everything."""
    name = path.name.lower()
    dirs = path.parts[:-1]
    if "resources" in dirs:
        if "lang" in dirs and name.endswith(".json"):
            return "translations"
        if name.endswith(".gif"):
            return "media"
        if "assets" in dirs or name == "logo.png":
            return "assets"
    if path.suffix != ".java":
        return "all"
    if {"network", "protocol", "transport"} & set(dirs) or name in {
            "channelregistrationmixin.java", "outgoingchatmixin.java", "chatdraft.java", "draftcontroller.java"}:
        return "protocol"
    if ({"cache", "storage"} & set(dirs) or "cache" in name or "storage" in name
            or name in {"textureupload.java", "texturemanageraccessor.java", "dynamictexture.java",
                        "nativeimagebackedtexture.java"}):
        return "cache"
    if "gif" in name or "preview" in dirs or name in {
            "drawcontextmixin.java", "guigraphicsmixin.java", "previewclicks.java", "chatimagestyle.java"}:
        return "media"
    if "paste" in dirs or name in {"clipboardmixin.java", "filedragmixin.java", "editboxaccessor.java",
                                   "commandsuggestionmixin.java", "awthackmixin.java"}:
        return "input"
    if "command" in dirs:
        return "commands"
    if "message" in dirs or name == "chatcomponentmixin.java":
        return "messages"
    if {"gui", "settings", "widget"} & set(dirs) or name == "keybindings.java":
        return "settings"
    return "all"


def _impact(name, targets):
    path = PurePosixPath(name)
    if {".gradle", "run", "runs", "logs", "saves", "out", "build", ".local", "__pycache__"} & set(path.parts):
        return (), None
    if path.suffix.lower() == ".md" or path.name in {".gitignore", "LICENSE"}:
        return (), None
    if name in HARNESS:
        return targets, HARNESS[name]
    if name.startswith(("tests/clients/", "tests/servers/", "tests/drivers/forge-")):
        # The installed Forge driver and its network observer are built together.
        rule = "all"
        if name.startswith("tests/servers/") or path.name in {"ChatImageNetwork.java", "ChatImageWire.java"}:
            rule = "server-driver"
        elif path.name == "ChatImageCacheSmoke.java":
            rule = "cache-driver"
        elif path.name == "ChatImageSmoke.java":
            rule = "client-driver"
        return [t for t in targets if t == "forge-1.20"], rule
    if len(path.parts) > 2 and path.parts[0] in mc_env.LOADERS and path.parts[1] != "origin":
        # Generated code is disposable. Only declarations and target wrappers are inputs.
        if "/".join(path.parts[2:]) not in mc_env.MARKERS:
            return (), None
    if name.startswith("version-overlays/"):
        directory = path.parts[1]
        # affected() intentionally rebuilds all for an unknown overlay. A known
        # overlay outside a user-supplied target subset must not trigger that fallback.
        if re.fullmatch(r"fabric-26\.(?:x|\d+)|neoforge-26\.1", directory):
            return [t for t in targets if directory in mc_env.overlays(t)], _rule(path)
    return mc_env.affected(targets, {name}), _rule(path)


def analyze(targets=None, base="HEAD", changes=None):
    """Return deterministic JSON data; an empty 'targets' means no game workloads."""
    targets = mc_env.mod_targets(mc_env.projects() if targets is None else targets)
    targets = sorted(set(targets), key=mc_env.version_key)
    if changes is None:
        changes = changed_files(base)
    paths = sorted({PurePosixPath(str(p).replace("\\", "/")).as_posix() for p in changes})
    selections = defaultdict(lambda: defaultdict(list))
    ignored = []
    for path in paths:
        matches, rule = _impact(path, targets)
        if not matches:
            ignored.append(path)
        for target in matches:
            selections[target][rule].append(path)

    impacts = {}
    for target in targets:
        if target not in selections:
            continue
        by_rule = selections[target]
        impacts[target] = {
            "client": [c for c in CLIENT if any(c in RULES[k][0] for k in by_rule)],
            "server": [c for c in SERVER if any(c in RULES[k][1] for k in by_rule)],
            # Keep the full paths once in changes. A shared edit may affect
            # dozens of targets, so include only a representative path here.
            "reasons": [{"rule": k, "count": len(names), "example": names[0]}
                        for k, names in sorted(by_rule.items())],
        }
    unavailable = {}
    for kind, implemented in (("client", CLIENT), ("server", SERVER)):
        with (mc_env.ROOT / CASES[kind]).open(encoding="utf-8-sig", newline="") as stream:
            unavailable[kind] = [r["case_id"] for r in csv.DictReader(stream) if r["case_id"] not in implemented]
    return dict(base=base, changes=paths, targets=impacts, ignored=ignored, unavailable=unavailable)
