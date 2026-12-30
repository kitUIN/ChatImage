"""Run game-native checks without sending desktop input or reading the screen."""
from contextlib import contextmanager
from http.server import ThreadingHTTPServer
import subprocess
from threading import Thread

from mc_project import CACHE_SCENARIOS, prepare, reserve, write_json
from mc_run import launch, processes, shutdown


@contextmanager
def media_server(folder, enabled, *, case_id="media", webp=False):
    if not enabled:
        yield ""
        return
    from fixtures import MEDIA, WEBP, generate, handler_for
    tag = folder.name[-8:]
    files = generate(folder, tag, case_id=case_id, webp=webp)
    assets = {"/" + p.name: ("image/" + p.suffix[1:].lower(), p.read_bytes())
              for name, p in files.items() if name in MEDIA + WEBP}
    with ThreadingHTTPServer(("127.0.0.1", 0), handler_for(assets)) as http:
        worker = Thread(target=http.serve_forever, daemon=True)
        worker.start()
        try:
            yield f"http://127.0.0.1:{http.server_port}/{tag}-"
        finally:
            http.shutdown()
            worker.join()


def media_result(folder, log):
    from fixtures import MEDIA, WEBP
    from frames import verify_media
    try:
        result = verify_media(folder, assets=MEDIA + WEBP)
    except (OSError, KeyError, ValueError, TypeError) as exc:
        result = dict(passed=False, error=str(exc))
    write_json(folder / "media.json", result)
    return result["passed"]


def command_result(folder, log, url, *, save=True):
    """Check responses belonging to this run, after their respective triggers."""
    lines = log.splitlines()
    triggers = [f"CHATIMAGE_CHAT {folder.name} editable sent=1 uploads=0",
                f"CHATIMAGE_COMMAND {folder.name} send Demo",
                f"CHATIMAGE_COMMAND {folder.name} url"]
    starts = [[i for i, line in enumerate(lines) if trigger in line] for trigger in triggers]
    chat = [(i, line) for i, line in enumerate(lines) if "[CHAT]" in line]
    help_lines = [i for i, line in chat if all("/chatimage " + arg in line for arg in
                  ("help", "send <name> <url>", "url <url>", "reload"))]
    sent = [i for i, line in chat if line.endswith(f"[[CICode,name=Demo,url={url}chart.png]]")]
    default = [i for i, line in chat if line.endswith(f"[[CICode,url={url}loop.gif]]")]
    passed = (bool(url) and all(len(group) == 1 for group in (*starts, help_lines, sent, default))
              and starts[0][0] < help_lines[0] < starts[1][0] < sent[0] < starts[2][0] < default[0]
              and all(sum(url + name in line for _, line in chat) == 1 for name in ("chart.png", "loop.gif")))
    if save:
        write_json(folder / "commands.json", dict(passed=passed, triggers=starts, help=help_lines,
                                                   send=sent, url=default))
    return passed


def check_game(target, markers, scenario, folder, java, home, offline, timeout):
    if target != "forge-1.20":
        raise ValueError(f"No in-world driver for {target}. Use the default build check.")
    processes()
    role = "smoke-" + scenario
    folder.mkdir(parents=True)
    with reserve(target, role):
        info = prepare(target, markers, role, java)
        if info["minecraft_version"] != "1.20.1":
            raise ValueError("The Forge test drivers require Minecraft 1.20.1")
        write_json(folder / "session.json", info)
        if scenario in CACHE_SCENARIOS:
            from mc_cache import cache_scenario, check_cache
            fixtures = cache_scenario(scenario, info, folder)
        else:
            fixtures = media_server(folder, scenario == "media", webp=True)
        with fixtures as url:
            child = launch(info, home, folder, None, offline, url)
            try:
                code = child.wait(timeout=timeout)
            except (subprocess.TimeoutExpired, KeyboardInterrupt):
                (folder / "stop").touch()
                try:
                    child.wait(timeout=15)
                except subprocess.TimeoutExpired:
                    shutdown(child, False, folder.name)
                raise
            finally:
                child.stdin.close()
    if scenario in CACHE_SCENARIOS:
        check_cache(scenario, folder, code)
        return info
    log = (folder / (role + ".log")).read_text(errors="replace")
    if code or f"CHATIMAGE_TEST {folder.name} complete" not in log:
        raise ValueError(f"Game exited {code} without a successful test. See {folder}")
    chat = [line for line in log.splitlines() if "[CHAT]" in line]
    if sum(f"chatimage-check-{folder.name}" in line for line in chat) != 1:
        raise ValueError("Expected exactly one message in the integrated test world")
    if not any("/chatimage reload" in line for line in chat):
        raise ValueError("No /chatimage help response in the test chat")
    if scenario == "media" and not media_result(folder, log):
        raise ValueError(f"Image preview or playback failed. See {folder / 'media.json'}")
    return info
