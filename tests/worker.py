"""Read-only capability snapshots for offline scheduling. Never import sessions or credentials."""
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys

import mc_eula
from mc_env import ROOT, installed_jdks


def has_display():
    if os.name == "nt":
        import ctypes
        session = ctypes.c_ulong()
        ok = ctypes.windll.kernel32.ProcessIdToSessionId(os.getpid(), ctypes.byref(session))
        return bool(ok and session.value != 0)
    return sys.platform == "darwin" or bool(os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))


def video_memory():
    """Read a conservative one-GPU budget when the NVIDIA tool is installed."""
    tool = shutil.which("nvidia-smi")
    if not tool:
        return None
    try:
        lines = subprocess.check_output([tool, "--query-gpu=memory.free", "--format=csv,noheader,nounits"],
                                        stderr=subprocess.DEVNULL, timeout=4, text=True).splitlines()
        return max(int(line) for line in lines)
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


def local_node(*, multiplayer=False):
    """A display is only a potential slot. Admission still requires a real framebuffer check."""
    try:
        import psutil
        available = psutil.virtual_memory().available // (1024 * 1024)
    except ImportError:
        available = 0
    graphics = (2 if multiplayer else 1) if has_display() else 0
    free = video_memory() if graphics > 1 else None
    if free is not None:
        graphics = min(graphics, max(1, free // 1024))
    return dict(name="local", primary=True, os=platform.system(), arch=platform.machine(),
                java=sorted(installed_jdks()), memory_mb=available, disk_mb=shutil.disk_usage(ROOT).free // 2**20,
                graphics=graphics, video_memory_mb=free, identities=[], eula=mc_eula.accepted(),
                server_slots=1, build_slots=1)


def _alias(value):
    return isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,47}", value)


def validate_nodes(nodes):
    if not isinstance(nodes, list) or not nodes:
        raise ValueError("No nodes in capability snapshot")
    seen = set()
    result = []
    for raw in nodes:
        if not isinstance(raw, dict) or not _alias(raw.get("name")):
            raise ValueError("Expected a node alias")
        name = raw["name"]
        if name.lower() in seen:
            raise ValueError(f"Duplicate node {name}")
        seen.add(name.lower())
        node = {"name": name}
        # Copy only declared fields. Snapshot metadata must not supply an arbitrary command or credentials.
        for key in ("os", "arch"):
            if key in raw:
                node[key] = str(raw[key])
        for key in ("primary", "eula"):
            value = raw.get(key, False)
            if type(value) is not bool:
                raise ValueError(f"{name}: expected boolean {key}")
            node[key] = value
        for key in ("memory_mb", "disk_mb", "graphics", "server_slots", "build_slots"):
            value = raw.get(key, 1 if key.endswith("_slots") else 0)
            if type(value) is not int or value < 0:
                raise ValueError(f"{name}: expected nonnegative {key}")
            node[key] = value
        for key in ("java", "identities", "drivers"):
            if key == "drivers" and key not in raw:
                continue
            values = raw.get(key, [])
            if not isinstance(values, list):
                raise ValueError(f"{name}: expected array for {key}")
            if key == "java":
                valid = all(type(major) is int and major > 0 for major in values)
            elif key == "drivers":
                valid = all(isinstance(v, str) and re.fullmatch("[0-9a-f]{64}", v) for v in values)
            else:
                valid = all(_alias(v) for v in values)
            if not valid or len({str(v).lower() for v in values}) != len(values):
                raise ValueError(f"{name}: invalid or repeated {key}")
            node[key] = list(values)
        result.append(node)
    if sum(node["primary"] for node in result) > 1:
        raise ValueError("Multiple primary nodes")
    if not any(node["primary"] for node in result):
        result[0]["primary"] = True
    return result


def load_pool(path):
    snapshot = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    return validate_nodes(snapshot.get("nodes") if isinstance(snapshot, dict) else snapshot)
