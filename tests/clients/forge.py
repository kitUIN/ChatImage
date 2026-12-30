"""Isolated Windows x64 clients using installed Forge and cached Minecraft resources."""
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
from urllib.request import urlopen
import zipfile

from artifacts import digest, fingerprint
from clients import forge_driver
from mc_env import EXE, LOCAL, gradle_env
from mc_project import CACHE_SCENARIOS, read_state, write_json
from servers.forge import DIST, ensure_installer, libraries_hash
from verify_v2_jars import require


SCENARIOS = ("boot", "world", "chat", "commands", "media", "gif", "history", "attachment")
CLIENT = "client-" + DIST[6:]
GROUPS = (("boot", "world", "chat", "commands"), ("media", "gif"))


def sessions(cases, mode=None):
    """Partition in plan order. Unknown cases and stateful checks always get their own JVM."""
    require(mode in (None, "fast", "full", "release"), "Invalid client test mode")
    groups = {}
    for case in cases:
        key = case
        if mode in ("fast", "full"):
            key = next((g for g in GROUPS if case in g), case)
        group = groups.setdefault(key, [])
        require(case not in group, "Duplicate client case")
        group.append(case)
    return list(groups.values())


def driver_case(cases):
    """Choose the driver which actually executes every selected assertion."""
    require(cases and all(c in SCENARIOS for c in cases)
            and len(sessions(cases, "full")) == 1, "Incompatible client cases")
    if "chat" in cases and "commands" in cases:
        return "chat-commands"
    return max(cases, key=SCENARIOS.index)


def supports(task, *, node=None):
    # A coordinator without a display may delegate to a Windows worker.
    # Always check the actual host again on admission and at launch.
    windows = os.name == "nt" if not node or not node.get("os") else node["os"].casefold() == "windows"
    arch = node.get("arch") if node else None
    return (task["loader"] == "forge" and task["runtime_mc"] == "1.20.1"
            and task["loader_version"] == "47.4.32" and task["java"] == 17
            and task["profile"] == "minimal" and windows and (arch or platform.machine()).lower() in ("amd64", "x86_64"))


def install(home, installer, version, client, log, offline):
    root = installer.parent / CLIENT
    require(root.resolve() == root, "Unexpected client distribution link")
    if not root.exists():
        if offline:
            raise FileNotFoundError("Missing installed Forge client in offline mode")
        base = root / "versions/1.20.1"
        base.mkdir(parents=True)
        shutil.copyfile(version, base / "1.20.1.json")
        shutil.copyfile(client, base / "1.20.1.jar")
        write_json(root / "launcher_profiles.json", {"profiles": {}})
        with log.open("wb") as out:
            subprocess.run([home / "bin" / ("java" + EXE), "-jar", installer, "--installClient", CLIENT],
                           cwd=root.parent, env=gradle_env(home), stdout=out, stderr=subprocess.STDOUT,
                           timeout=900, check=True)
    return root / "libraries"


def classpath(cache, libs, metadata, forge):
    """Resolve only the official release graph. Never inherit a Gradle classpath."""
    paths = {}
    for spec in [*forge["libraries"], *metadata["libraries"]]:
        if "rules" in spec and not spec["name"].endswith(":natives-windows"):
            continue
        artifact = spec["downloads"]["artifact"]
        path = libs / artifact["path"]
        if not path.is_file():
            group, name, version, *_ = spec["name"].split(":")
            folder = cache / "modules-2/files-2.1" / group / name / version
            path = next(folder.glob("*/" + path.name), path)
        if not path.is_file():
            raise FileNotFoundError(f"Missing library {spec['name']}")
        require(hashlib.sha1(path.read_bytes()).hexdigest() == artifact["sha1"], f"Drift in {path.name}")
        paths[artifact["path"]] = path
    return paths


def resources(cache, root, metadata, offline):
    # Gradle may reuse an index ID across launches with different content.
    # Copy only cache objects named in the exact version's index. Never edit the shared cache.
    spec = metadata["assetIndex"]
    require(spec["id"] == "5" and spec["url"].startswith("https://piston-meta.mojang.com/"),
            "Unexpected asset index")
    index = root / "indexes/5.json"
    if not index.exists():
        data = (cache / "indexes/5.json").read_bytes()
        if hashlib.sha1(data).hexdigest() != spec["sha1"]:
            if offline:
                raise FileNotFoundError("Missing pinned Minecraft asset index in offline mode")
            with urlopen(spec["url"], timeout=30) as stream:
                data = stream.read()
        require(hashlib.sha1(data).hexdigest() == spec["sha1"], "Asset index drift")
        index.parent.mkdir(exist_ok=True, parents=True)
        index.write_bytes(data)
    require(hashlib.sha1(index.read_bytes()).hexdigest() == spec["sha1"], "Asset index drift")
    for entry in json.loads(index.read_bytes())["objects"].values():
        key = entry["hash"]
        require(len(key) == 40 and all(c in "0123456789abcdef" for c in key), "Invalid asset key")
        relative = Path("objects") / key[:2] / key
        dest = root / relative
        if not dest.exists():
            dest.parent.mkdir(exist_ok=True, parents=True)
            shutil.copyfile(cache / relative, dest)
        require(hashlib.sha1(dest.read_bytes()).hexdigest() == key, "Cached Minecraft asset drift")
    return index


def runtime(home, installer, output, offline):
    cache = Path(os.getenv("GRADLE_USER_HOME", Path.home() / ".gradle")) / "caches"
    vanilla = cache / "forge_gradle/minecraft_repo/versions/1.20.1"
    version, client = vanilla / "version.json", vanilla / "client.jar"
    metadata = json.loads(version.read_bytes())
    require(metadata["id"] == "1.20.1", "Minecraft version drift")
    require(hashlib.sha1(client.read_bytes()).hexdigest() == metadata["downloads"]["client"]["sha1"],
            "Minecraft client drift")
    with zipfile.ZipFile(installer) as archive:
        forge = json.loads(archive.read("version.json"))
    libs = install(home, installer, version, client, output / "install.log", offline)
    paths = classpath(cache, libs, metadata, forge)
    assets = libs.parent / "assets"
    index = resources(cache / "forge_gradle/assets", assets, metadata, offline)
    dependencies = dict(libraries=libraries_hash(libs), version=digest(version.read_bytes()),
                        client=digest(client.read_bytes()), assets=digest(index.read_bytes()),
                        classpath=fingerprint({n: digest(p.read_bytes()) for n, p in paths.items()}))
    variables = {"library_directory": libs.as_posix(), "version_name": "1.20.1",
                 "classpath_separator": os.pathsep}
    arguments = [arg.replace("$", "").format(**variables) for arg in forge["arguments"]["jvm"]]
    arguments += ["-cp", os.pathsep.join(p.as_posix() for p in paths.values()),
                  forge["mainClass"], *forge["arguments"]["game"], "--assetsDir", assets.as_posix(),
                  "--assetIndex", metadata["assets"], "--version", "1.20.1"]
    return dependencies, arguments


def prepare(task, jar, home, folder, offline):
    require(supports(task), "Unsupported client runtime")
    require(digest(jar.read_bytes()) == task["sha256"], "Client release digest mismatch")
    with forge_driver.lock("forge-install"):
        installer = ensure_installer(task["client_sha256"], offline)
        deps, args = runtime(home, installer, folder, offline)
    write_json(folder / "client-dependencies.json", deps)
    require(deps == task["dependencies"], "Client runtime drift")
    module = LOCAL / "forge-1.20/build/forge/forge-1.20"
    driver = forge_driver.build(module, jar, jdk=home, offline=offline, expected=task["driver_sha256"])
    require(digest(driver.read_bytes()) == task["driver_sha256"], "Standalone driver digest mismatch")
    return driver, args


def _title_screen(image):
    # This runner fixes the vanilla resource pack and GUI scale 2. Check the
    # first two wide menu buttons away from their localized labels. The hovered
    # button can have a white border, the other one should have a black border.
    width, height = image.size
    gw, gh = (width + 1) // 2, (height + 1) // 2
    if gw < 320 or gh < 240:
        return False
    dark = 0
    for row in (0, 1):
        top = gh // 4 + 48 + 24 * row
        for offset in (-90, -65, 65, 90):
            x = int((gw // 2 + offset + .5) * width / gw)
            for y in (top, top + 19):
                border = image.getpixel((x, int((y + .5) * height / gh)))
                if max(border) < 48:
                    dark += 1
                elif min(border) < 210:
                    return False
            inside = image.getpixel((x, int((top + 5) * height / gh)))
            if min(inside) < 60 or max(inside) > 210 or max(inside) - min(inside) > 90:
                return False
    return dark >= 8


def validate_steps(folder, scenario, log):
    """Recheck the initial screens and chat from a live run or an immutable evidence bundle."""
    from PIL import Image
    require(scenario in SCENARIOS and scenario not in CACHE_SCENARIOS, "Unexpected client steps")
    run = folder.name
    lines = log.splitlines()
    steps = [(i, line) for i, line in enumerate(lines)
             if line.startswith(("CHATIMAGE_BOOT ", "CHATIMAGE_WORLD ", "CHATIMAGE_CHAT "))]
    expected = [("boot", f"CHATIMAGE_BOOT {run} rendered")]
    if scenario != "boot":
        expected.append(("world", f"CHATIMAGE_WORLD {run} editable"))
    if scenario not in ("boot", "world"):
        expected.append(("chat", f"CHATIMAGE_CHAT {run} editable sent=1 uploads=0"))
    require([line for _, line in steps] == [text for _, text in expected], "Missing or invalid client steps")
    complete = f"CHATIMAGE_TEST {run} complete"
    require(lines.count(complete) == 1 and lines.index(complete) > steps[-1][0]
            and f"CHATIMAGE_TEST {run} failed" not in lines, "Client did not complete cleanly")
    if len(expected) == 3:
        marker = f"chatimage-check-{run}"
        echoes = [i for i, line in enumerate(lines) if "[CHAT]" in line and marker in line]
        require(len(echoes) == 1 and steps[1][0] < echoes[0] < steps[2][0]
                and lines[echoes[0]].endswith(f"[CHAT] <ChatImageTest> {marker}"), "Missing or duplicate chat echo")
        help_lines = [i for i, line in enumerate(lines) if "[CHAT] /chatimage help " in line
                      and all("/chatimage " + arg in line for arg in ("send <name> <url>", "url <url>", "reload"))]
        require(len(help_lines) == 1 and steps[2][0] < help_lines[0] < lines.index(complete),
                "Missing or mistimed help response")

    seen = set()
    for case, _ in expected:
        path = folder / (case + ".png")
        try:
            with Image.open(path, formats=("PNG",)) as frame:
                frame.verify()
            with Image.open(path, formats=("PNG",)) as frame:
                require(frame.width >= 640 and frame.height >= 480 and frame.n_frames == 1,
                        f"Invalid {case} framebuffer size")
                require("A" not in frame.getbands() or frame.getchannel("A").getextrema()[1] > 0,
                        f"Transparent {case} framebuffer")
                image = frame.convert("RGB")
        except (OSError, SyntaxError, Image.DecompressionBombError) as exc:
            raise ValueError(f"Missing or malformed {case} framebuffer") from exc
        require(any(low != high for low, high in image.getextrema()), f"Blank {case} framebuffer")
        require(_title_screen(image) == (case == "boot"), f"Unexpected title menu state in {case} framebuffer")
        seen.add(digest(image.tobytes()))
    require(len(seen) == len(expected), "Reused client framebuffer")


def game_directory(task, jar, driver, run):
    require(run.resolve() == run and not run.exists(), "Expected a fresh client instance")
    game = run / "run"
    mods = game / "mods"
    mods.mkdir(parents=True, exist_ok=False)
    (game / "tmp").mkdir()
    (game / "config").mkdir()
    for source, key in ((jar, "sha256"), (driver, "driver_sha256")):
        dest = mods / source.name
        shutil.copyfile(source, dest)
        require(digest(dest.read_bytes()) == task[key], f"Installed {source.name} digest mismatch")
    (game / "options.txt").write_text(
        "onboardAccessibility:false\npauseOnLostFocus:false\nrenderDistance:3\nsimulationDistance:5\n"
        "guiScale:2\nmaxFps:40\nsoundCategory_master:0.0\nskipMultiplayerWarning:true\n", encoding="ascii")
    return game


def game_command(home, arguments, game, run_id, name):
    # Local test identities only. No launcher session is read or passed into the JVM.
    return [home / "bin" / ("java" + EXE), "-Xmx2048m", "-Djava.io.tmpdir=" + str(game / "tmp"),
            "-Dforge.logging.console.level=debug", "-Dchatimage.test.run=" + run_id, *arguments,
            "--gameDir", str(game), "--username", name, "--accessToken", "0",
            "--width", "854", "--height", "480"]


def play(task, home, jar, driver, arguments, scenario, run, folder, timeout=420, *, cases=None):
    from mc_cache import cache_scenario
    import mc_smoke
    cases = list(cases) if cases is not None else [scenario]
    require(cases and scenario == cases[0], "Unexpected client evidence anchor")
    selected = driver_case(cases)
    role = "smoke-" + selected
    game = game_directory(task, jar, driver, run)
    info = {"module": str(run), "instance": role}
    media = selected in ("media", "gif", "commands", "chat-commands")
    samples = (cache_scenario(selected, info, folder) if selected in CACHE_SCENARIOS
               else mc_smoke.media_server(folder, media, case_id=selected))
    cmd = game_command(home, arguments, game, folder.name, "ChatImageTest")
    env = gradle_env(home)
    path = folder / (role + ".log")
    with samples as url, path.open("wb") as out:
        env.update(CHATIMAGE_ROLE=role, CHATIMAGE_EVIDENCE=str(folder), CHATIMAGE_MEDIA=url,
                   CHATIMAGE_EXPECTED_SHA256=task["sha256"])
        child = subprocess.Popen(cmd, cwd=game, env=env, stdin=subprocess.DEVNULL,
                                 stdout=out, stderr=subprocess.STDOUT)
        try:
            code = child.wait(timeout=timeout)
        finally:
            if child.poll() is None:
                (folder / "stop").touch()
                try:
                    child.wait(timeout=20)
                except subprocess.TimeoutExpired:
                    child.kill()
                    child.wait(timeout=15)
    require(not code and not any((game / "crash-reports").glob("*")), f"Client exited {code} or crashed")
    actual = dict(exit_code=code, sha256=task["sha256"], jar=jar.name, driver_sha256=task["driver_sha256"],
                  runtime=runtime_marker(task, folder.name), topology="singleplayer",
                  session_cases=cases, driver_case=selected, anchor=scenario)
    verify_session(task, folder, actual, cases, save=True)
    return actual


def runtime_marker(task, run_id):
    return f"CHATIMAGE_RELEASE {run_id} {task['sha256']} {task['runtime_mc']} {task['loader_version']} {task['java']}"


def verify_session(task, folder, actual, cases, *, save=False):
    """Validate common evidence once for both a live run and a read-only merge."""
    from mc_cache import attachment_result, history_result
    from mc_smoke import command_result
    from frames import verify_media
    selected = driver_case(cases)
    run_id = folder.name
    require(actual["anchor"] == cases[0] and actual["session_cases"] == list(cases)
            and actual["driver_case"] == selected and actual["exit_code"] == 0
            and actual["topology"] == "singleplayer" and actual["sha256"] == task["sha256"]
            and actual["driver_sha256"] == task["driver_sha256"], "Wrong client session or driver")
    path = folder / f"smoke-{selected}.log"
    log = path.read_text(encoding="utf8", errors="replace")
    marker = runtime_marker(task, run_id)
    require(actual["runtime"] == marker and log.count(marker) == 1, "Missing or duplicate release runtime evidence")

    def result(name, data):
        file = folder / f"{name}.json"
        if save:
            write_json(file, data)
        else:
            require(fingerprint(read_state(file)) == fingerprint(data), f"Changed {name} observations")
        require(data["passed"], f"{name} evidence failed")

    if selected in CACHE_SCENARIOS:
        result(selected, history_result(folder, 0, log) if selected == "history"
               else attachment_result(folder, 0, path, log))
        return
    validate_steps(folder, "commands" if selected == "chat-commands" else selected, log)
    if "chat" in cases:
        stages = [f"CHATIMAGE_TEST {run_id} {s}" for s in (
            "nested nsfw reflow history tooltip passed", "selection draft settings passed", "complete")]
        if selected == "chat-commands":
            stages[:0] = [f"CHATIMAGE_TEST {run_id} stage 9",
                          f"CHATIMAGE_RESET {run_id} commands complete, input clean"]
        lines = log.splitlines()
        require(all(lines.count(stage) == 1 for stage in stages)
                and list(map(lines.index, stages)) == sorted(map(lines.index, stages)),
                "Missing or out-of-order chat checks or input reset")
        for name in ("selection", "long-command", "settings", "settings-edited", "reloaded"):
            require((folder / f"{name}.png").stat().st_size > 0, f"Missing {name} evidence")
    if selected in ("commands", "chat-commands", "media", "gif"):
        manifest = read_state(folder / "fixtures.json")
        require(manifest["case_id"] == selected and manifest["seed"] == run_id[-8:],
                "Fixtures belong to another session")
        result("media", verify_media(folder))
    if "commands" in cases:
        prefix = re.search(r"http://127\.0\.0\.1:\d+/" + re.escape(run_id[-8:]) + "-", log)
        require(prefix and command_result(folder, log, prefix[0], save=save)
                and read_state(folder / "commands.json")["passed"], "Command evidence failed")
