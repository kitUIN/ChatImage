"""Build a separate, reobfuscated Forge test mod against a frozen ChatImage release."""
import argparse
from contextlib import contextmanager, nullcontext
import errno
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import time
from zipfile import BadZipFile, ZipFile

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from mc_env import LOCAL, ROOT, WRAPPER, gradle_env, gradle_home, installed_jdks
from mc_project import read_state, reserve, retry_state_io, unique_id, write_json
from mc_run import wrapper

DRIVERS = ROOT / "tests/drivers"
NAME = "chatimage-test-forge-1.20.1.jar"
PACKAGE = "chatimage/tests/"
SUBSCRIBERS = ("forge-1.20/ChatImageSmoke.java", "forge-1.20-cache/ChatImageCacheSmoke.java")


@contextmanager
def lock(name, *, timeout=960):
    """Wait for a shared installation or driver writer. OS locks survive neither exit nor a crash."""
    if not re.fullmatch(r"[a-zA-Z0-9_-]+", name):
        raise ValueError("Invalid preparation lock")
    file = LOCAL / "locks" / (name + ".lock")
    # On Windows resolving a path while a concurrent writer creates its
    # missing ancestors can return the extended-path prefix spuriously.
    LOCAL.mkdir(parents=True, exist_ok=True)
    if LOCAL.resolve() != LOCAL:
        raise ValueError("Unexpected local cache link")
    file.parent.mkdir(exist_ok=True)
    if file.parent.resolve() != file.parent or file.is_symlink() or (file.exists() and file.resolve() != file):
        raise ValueError("Unexpected preparation lock link")
    deadline = time.monotonic() + timeout
    with file.open("a+b") as handle:
        while True:
            try:
                if os.name == "nt":
                    import msvcrt
                    handle.seek(0)
                    msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except OSError as exc:
                if exc.errno not in (errno.EACCES, errno.EAGAIN, errno.EDEADLK):
                    raise
                if time.monotonic() >= deadline:
                    raise TimeoutError(f"Timed out waiting for {name}") from exc
                time.sleep(.1)
        yield


def verify_driver(path):
    """Allow only our entry point, smoke drivers and Forge metadata."""
    required = {"META-INF/mods.toml", "pack.mcmeta", *(PACKAGE + name + ".class" for name in
                ("ChatImageTest", "ChatImageSmoke", "ChatImageCacheSmoke", "ChatImageNetwork", "ChatImageWire"))}
    with ZipFile(path) as jar:
        entries = [f.filename for f in jar.infolist() if not f.is_dir()]
        if len(entries) != len(set(entries)) or required.difference(entries):
            raise ValueError("Missing or duplicate standalone driver entries")
        for name in entries:
            if name not in {"META-INF/MANIFEST.MF", "META-INF/mods.toml", "pack.mcmeta", "chatimage-input.mixins.json"} and not re.fullmatch(
                    PACKAGE + r"(?:input/ChatImageInput(?:Vanilla|Awt)|ChatImage(?:Test|Smoke|CacheSmoke|Network|"
                              r"Wire|Trace|Capture|Visual|Input|InputPlugin|InputWire|Fault|FaultServer))(?:\$[\w$]+)?\.class", name):
                raise ValueError(f"Unexpected dependency in standalone driver: {name}")
        if b"smoke-rejoin" in jar.read(PACKAGE + "ChatImageTest.class"):
            extensions = {"chatimage-input.mixins.json", *(PACKAGE + name + ".class" for name in (
                "ChatImageVisual", "ChatImageInput", "ChatImageInputWire", "ChatImageInputPlugin",
                "input/ChatImageInputAwt", "input/ChatImageInputVanilla", "ChatImageFault", "ChatImageFaultServer"))}
            if extensions.difference(entries):
                raise ValueError("Incomplete Forge acceptance driver")
        # A Java compile alone produces a readable, but unusable, development JAR.
        for driver in ("ChatImageSmoke", "ChatImageCacheSmoke"):
            data = jar.read(PACKAGE + driver + ".class")
            if b"m_91087_" not in data:  # Minecraft.getInstance()
                raise ValueError(f"{driver} was not remapped to Forge runtime names")


def prepare_sources(folder, module, release):
    properties = (module / "gradle.properties").read_text(encoding="utf-8-sig")
    if not re.search(r"(?m)^minecraft_version\s*=\s*1\.20\.1\s*$", properties):
        raise ValueError("A generated Forge 1.20.1 module is required")
    shutil.copytree(DRIVERS / "forge-release", folder)
    for name in ("settings.gradle", "gradle.properties"):
        shutil.copyfile(module / name, folder / name)
    sources = folder / "src/main/java" / PACKAGE
    for name in SUBSCRIBERS:
        path = DRIVERS / name
        source = path.read_text(encoding="utf-8")
        # In development the mod owns the subscriber. In the standalone mod
        # ChatImageTest registers one scenario explicitly after checking the JAR.
        annotation = '@Mod.EventBusSubscriber(modid = "chatimage", value = Dist.CLIENT)'
        if source.count(annotation) != 1:
            raise ValueError(f"Unexpected subscriber declaration in {path.name}")
        (sources / path.name).write_text(source.replace(annotation, ""), encoding="utf-8")
    inputs = folder / "input"
    inputs.mkdir()
    shutil.copyfile(release, inputs / "release.jar")
    with ZipFile(inputs / "release.jar") as jar:
        cores = [n for n in jar.namelist() if re.fullmatch(r"META-INF/jarjar/ChatImageCode-[^/]+\.jar", n)]
        if len(cores) != 1 or "io/github/kituin/chatimage/ChatImage.class" not in jar.namelist():
            raise ValueError("Expected one ChatImageCode dependency inside the ChatImage release")
        (inputs / "core.jar").write_bytes(jar.read(cores[0]))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build_inputs(module, release, home):
    """Include the compile-only release (and its embedded core), generation settings and toolchain."""
    paths = {"runtime/release": home / "release", "driver.py": Path(__file__), "input/release.jar": release}
    for name in ("settings.gradle", "gradle.properties", "gradlew.bat" if os.name == "nt" else "gradlew", *WRAPPER):
        paths["module/" + name] = module / name
    for name in SUBSCRIBERS:
        paths["src/" + name] = DRIVERS / name
    for path in (DRIVERS / "forge-release").rglob("*"):
        if path.is_file():
            paths[path.relative_to(DRIVERS).as_posix()] = path
    inputs = {name: digest(path) for name, path in paths.items()}
    return hashlib.sha256(json.dumps(inputs, sort_keys=True).encode()).hexdigest()


def _compile(module, release, home, offline):
    project = LOCAL / "drivers" / unique_id()
    prepare_sources(project, module, release)
    log = project / "build.log"
    with log.open("wb") as stream:
        code = subprocess.call(wrapper(module, "reobfJar", offline), cwd=project, env=gradle_env(home),
                               stdout=stream, stderr=subprocess.STDOUT, timeout=900)
    if code:
        raise ValueError(f"Standalone Forge driver build exited {code}. See {log}")
    return project


def build(module, release, *, offline=False, jdk=None, expected=None):
    """Reuse only verified byte-identical test drivers from a completed immutable publication."""
    module, release = Path(module).resolve(), Path(release).resolve()
    home = gradle_home("forge-1.20", jdk, installed_jdks())
    key = build_inputs(module, release, home)
    cache = LOCAL / "driver-cache" / key
    jar = cache / "build/libs" / NAME
    manifest = cache / "driver.json"
    with lock("driver-" + key):
        cache.parent.mkdir(exist_ok=True)
        if jar.resolve() != jar or manifest.resolve() != manifest:
            raise ValueError("Unexpected driver cache link")
        if not cache.exists():
            # Only a cache miss reads the mutable generated project to compile the driver.
            managed = module == LOCAL / "forge-1.20/build/forge/forge-1.20"
            with reserve("forge-1.20", "build") if managed else nullcontext():
                project = _compile(module, release, home, offline)
            source = project / "build/libs" / NAME
            verify_driver(source)
            sha = digest(source)
            if expected is not None and sha != expected:
                raise ValueError(f"Standalone driver digest mismatch. Built {sha}")
            if build_inputs(module, release, home) != key or digest(project / "input/release.jar") != digest(release):
                raise ValueError("Driver inputs changed during compilation")
            # Keep Gradle's mutable working files and diagnostic log outside the shared cache.
            stage = project / "verified"
            output = stage / "build/libs" / NAME
            output.parent.mkdir(parents=True)
            shutil.copyfile(source, output)
            write_json(stage / "driver.json", dict(file=NAME, input_sha256=key, sha256=sha,
                       release_sha256=digest(release), core_sha256=digest(project / "input/core.jar")))
            output.chmod(stat.S_IREAD)
            (stage / "driver.json").chmod(stat.S_IREAD)
            # A Windows indexer can briefly hold the freshly written JAR or
            # its parent directory. Keep the lock and retry the atomic publish,
            # without invoking Gradle again or exposing a partially copied cache.
            retry_state_io(lambda: stage.rename(cache))
        entry = read_state(manifest)
        if (entry["input_sha256"] != key or entry["file"] != NAME or entry["release_sha256"] != digest(release)
                or entry["sha256"] != digest(jar) or expected is not None and entry["sha256"] != expected):
            raise ValueError("Cached driver input or SHA-256 mismatch")
        verify_driver(jar)
        return jar


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("module", type=Path, help="Generated Forge 1.20.1 project (wrapper and mappings)")
    cli.add_argument("release", type=Path, help="Frozen ChatImage JAR")
    cli.add_argument("--offline", action="store_true")
    cli.add_argument("--jdk")
    try:
        jar = build(**vars(cli.parse_args()))
        print(json.dumps(dict(jar=str(jar), manifest=str(jar.parents[2] / "driver.json"))))
    except (OSError, ValueError, BadZipFile, subprocess.SubprocessError) as exc:
        cli.error(str(exc))
