"""Local fixtures and framebuffer checks for the Forge history and attachment driver."""
from contextlib import contextmanager
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import random
import re
from threading import Lock, Thread

from PIL import Image, ImageDraw, ImageStat

from fixtures import COLORS
from mc_project import read_state, write_json
from transfer import summarize

KEY = r"ci://[a-f0-9]{32}\.png"
STEPS = ("first", "second", "restored")


@contextmanager
def cache_scenario(scenario, info, folder):
    if scenario not in ("history", "attachment") or info["instance"] != "smoke-" + scenario:
        raise ValueError("Cache checks require their own smoke instance")
    config = dict(limitWidth=120, limitHeight=60, cachePath=f"{scenario}-cache-{folder.name}",
                  diskCacheEnabled=True, maxMemoryMB=0, maxDiskCacheMB=8)
    if scenario == "history":
        config.update(maxTextureMemoryMB=0)
    path = Path(info["module"]) / "run" / "config" / "chatimageconfig.json"
    if path.resolve() != path:
        raise ValueError("Unexpected link in isolated configuration path")
    path.parent.mkdir(parents=True, exist_ok=True)
    write_json(path, config)
    write_json(folder / "config.json", config)
    if scenario == "history":
        with one_shot_media(folder) as base:
            yield base
    else:
        make_attachment(folder)
        yield ""


def make_image(folder, name):
    picture = Image.new("RGB", (120, 60))
    draw = ImageDraw.Draw(picture)
    for i, color in enumerate(COLORS if name == "A" else COLORS[::-1]):
        x, y = (i % 2) * 60, (i // 2) * 30
        draw.rectangle((x, y, x + 59, y + 29), fill=color)
    path = folder / ("source-" + name + ".png")
    picture.save(path)
    return path.read_bytes()


@contextmanager
def one_shot_media(folder):
    requests = []
    write_json(folder / "requests.json", requests)
    tag = folder.name[-8:]
    assets = {f"/{tag}-{name}.png": (name, make_image(folder, name)) for name in ("A", "B")}
    lock = Lock()

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            with lock:
                asset = assets.pop(self.path, None)
                requests.append(asset[0] if asset else "repeated-or-unexpected")
                write_json(folder / "requests.json", requests)
            if not asset:
                self.send_error(410)
                return
            body = asset[1]
            self.send_response(200)
            self.send_header("Content-Type", "image/png")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as http:
        thread = Thread(target=http.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{http.server_port}/{tag}-"
        finally:
            http.shutdown()
            thread.join()


def make_attachment(folder):
    tag = folder.name[-8:]
    path = folder / f"input {tag}, upload.png"
    # Random edges force multiple packets. Solid centres stay stable under scaling.
    noise = random.Random(int(tag, 16)).randbytes(240 * 120 * 3)
    picture = Image.frombytes("RGB", (240, 120), noise)
    draw = ImageDraw.Draw(picture)
    for i, color in enumerate(COLORS):
        x, y = 60 + (i % 2) * 120, 30 + (i // 2) * 60
        draw.rectangle((x-27, y-17, x+27, y+17), fill=color)
    with path.open("xb") as stream:
        picture.save(stream, "PNG")
    if path.stat().st_size <= 30000:
        raise ValueError("Attachment too small for a multi-packet test")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    (folder / "source.sha256").write_text(digest, encoding="ascii")


def image_evidence(folder, name, box):
    expected = COLORS[::-1] if name == "second" else COLORS
    left, top, w, h, width, height = box
    samples = []
    with Image.open(folder / f"{name}.png") as screen:
        for i in range(4):
            x = round((left + w * (.25 + .5 * (i % 2))) * screen.width / width)
            y = round((top + h * (.25 + .5 * (i // 2))) * screen.height / height)
            samples.append(ImageStat.Stat(screen.crop((x-4, y-4, x+4, y+4)).convert("RGB")).median)
    return dict(samples=samples, box=box,
                pixels_match=all(max(abs(a-b) for a, b in zip(sample, color)) < 45
                                 for sample, color in zip(samples, expected)))


def history_result(folder, code, log):
    requests = read_state(folder / "requests.json")
    frames = {}
    pattern = (r"HISTORY_FRAME (first|second|restored) (\S+) (\d+) (true|false) (\d+) "
               r"(-?\d+) (-?\d+) (\d+) (\d+) (\d+) (\d+)")
    for step, texture, gl, evicted, count, *coords in re.findall(pattern, log):
        frames[step] = dict(texture=texture, gl_id=int(gl), first_texture_evicted=evicted == "true",
                            disk_files=int(count), **image_evidence(folder, step, list(map(int, coords))))
    checks = {
        "successful_exit": code == 0 and f"HISTORY_END {folder.name} complete" in log,
        "zero_budgets": "HISTORY_CONFIG texture=0 memory=0 disk=8" in log,
        "only_one_get_each": requests == ["A", "B"],
        "actual_previews": tuple(frames) == STEPS and all(
            f["pixels_match"] and f["gl_id"] > 0 for f in frames.values()),
        "three_distinct_texture_locations": len({f["texture"] for f in frames.values()}) == 3,
        "old_texture_removed": all(frames.get(s, {}).get("first_texture_evicted")
                                   for s in ("second", "restored")),
        "disk_backing": all(frames.get(s, {}).get("disk_files", 0) >= n for s, n in zip(STEPS, (1, 2, 2))),
    }
    return dict(passed=all(checks.values()), checks=checks, frames=frames,
                requests=requests, exit_code=code)


def attachment_result(folder, code, path, log):
    sha = (folder / "source.sha256").read_text(encoding="ascii").strip()
    source = folder / f"input {folder.name[-8:]}, upload.png"
    lines = log.splitlines()
    keys = re.findall(r"ATTACHMENT_SUBMITTED (" + KEY + ")", log)
    key = keys[0] if len(keys) == 1 else None
    tag = folder.name[-8:]
    chat = [line.split("[CHAT]", 1)[1].strip() for line in lines
            if "[CHAT]" in line and f"Attachment-{tag}" in line]
    expected = f"[[CICode,url={key},name=Attachment-{tag}]]"
    safe = bool(key and len(chat) == 1 and chat[0].endswith(expected)
                and not re.search(r"file:|(?<![A-Za-z])[A-Za-z]:[\\/]|%2C|%20|upload\.png", chat[0], re.I))
    cached = re.findall(r"ATTACHMENT_VERIFIED (" + KEY + r") (\d+)", log)
    size = int(cached[0][1]) if len(cached) == 1 else 0
    saved = folder / "preserved-source.png"
    moved = (not source.exists() and saved.is_file() and saved.stat().st_size == size
             and hashlib.sha256(saved.read_bytes()).hexdigest() == sha)
    frames = {}
    pattern = (r"ATTACHMENT_FRAME (uploaded|downloaded) (\S+) (\d+) "
               r"(-?\d+) (-?\d+) (\d+) (\d+) (\d+) (\d+)")
    for step, texture, gl, *coords in re.findall(pattern, log):
        frames[step] = dict(texture=texture, gl_id=int(gl),
                            **image_evidence(folder, step, list(map(int, coords))))
    if "uploaded" in frames and (folder / "cleared.png").is_file():
        frames["cleared"] = image_evidence(folder, "cleared", frames["uploaded"]["box"])

    # Both directions are observed in a single log by design. This is an
    # integrated-server check, not evidence from a second client.
    filename = key.rsplit("/", 1)[-1] if key else "absent"
    upload, up_keys = summarize(path, filename, "up")
    download, down_keys = summarize(path, filename, "down")
    chunks = upload["total"]
    submissions = [n for n, line in enumerate(lines, 1) if f"ATTACHMENT_SUBMITTED {key}" in line]
    cleared = [n for n, line in enumerate(lines, 1) if f"ATTACHMENT_CLEARED {key}" in line]
    hover = [n for n, line in enumerate(lines, 1) if f"ATTACHMENT_REHOVER {key}" in line]
    requests = download["request_lines"]
    checks = {
        "completed": code == 0 and f"ATTACHMENT_END {folder.name} complete" in log,
        "chat_has_only_opaque_attachment": safe,
        "stored_before_submit": (upload["merged_once"] and len(submissions) == 1
                                 and upload["merge_lines"][0] < submissions[0]),
        "download_matches_original_bytes": (size > 30000 and cached[0][0] == key
                                            and size == upload["original_bytes"] == download["original_bytes"]),
        "all_blocks_both_directions": (up_keys == down_keys == {filename[:8]}
            and upload["complete"] and download["complete"]
            and min(upload["total"], download["total"]) >= 2
            and upload["duplicates"] == 0 and download["duplicates"] == 0),
        "request_only_after_clear_and_hover": (len(cleared) == len(hover) == len(requests) == 1
            and upload["last_chunk_line"] < cleared[0] < hover[0] < requests[0] < download["last_chunk_line"]),
        "merged_once": download["merged_once"],
        "source_relocated": moved,
        "same_preview_after_download": (all(frames.get(f, {}).get("pixels_match") for f in ("uploaded", "downloaded"))
            and frames.get("cleared", {}).get("pixels_match") is False),
        "new_texture": (all(frames.get(f, {}).get("gl_id", 0) > 0 for f in ("uploaded", "downloaded"))
            and frames["uploaded"]["texture"] != frames["downloaded"]["texture"]),
    }
    return dict(topology="single client + integrated server", passed=all(checks.values()),
                  checks=checks, key=key, chat_payload=expected if safe else None, source_sha256=sha,
                  source_bytes=size, server_blocks=chunks, client_blocks=download["total"],
                  upload=upload, download=download,
                  frames=frames, exit_code=code)


def check_cache(scenario, folder, code):
    path = folder / f"smoke-{scenario}.log"
    log = path.read_text(encoding="utf-8", errors="replace")
    report = (history_result(folder, code, log) if scenario == "history"
              else attachment_result(folder, code, path, log))
    result = folder / f"{scenario}.json"
    write_json(result, report)
    if not report["passed"]:
        failed = ", ".join(key for key, passed in report["checks"].items() if not passed)
        raise ValueError(f"{scenario} failed ({failed}). See {result}")
