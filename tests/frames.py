"""Verify stamped previews captured by the game. Legacy center-only checks are diagnostic."""
import argparse
import csv
import hashlib
import json
from math import ceil, floor
from pathlib import Path
import re
from statistics import median

from PIL import Image, ImageStat
from fixtures import ASSETS, COLORS, FRAME_MS, GENERATOR, MEDIA, WEBP, fixture_marker


def pixel(image, x, y):
    return image.getpixel((int(x * image.width), int(y * image.height)))[:3]


def close(rgb, target, tolerance=45):
    return max(abs(a - b) for a, b in zip(rgb, target)) <= tolerance


def decode_stamp(image):
    """Read a scaled preview, rejecting ambiguous cells and invalid frame checksums."""
    bits = 0
    for row in (0, 1, 11):
        for col in range(16):
            rgb = pixel(image, (col + .5) / 16, (row + .5) / 12)
            if max(rgb) > 55 and min(rgb) < 200:
                return None, None
            bits = (bits << 1) | int(min(rgb) >= 200)
    index = (bits >> 4) & 15
    if (bits >> 8) & 255 != 0xA5 or index + (bits & 15) != 15:
        return None, None
    return f"{bits >> 16:08x}", index


def chart_checks(image, marker, away=None):
    corners = [pixel(image, x, y) for y in (.25, .75) for x in (.25, .75)]
    center = pixel(image, .5, .5)
    gutter = pixel(image, .5, .25)
    transparent = max(center) < 65 and close(center, gutter, 12)
    if away is not None:
        # A health heart can be behind the hole while a chat glyph is behind
        # the gutter. Compare each to its own background under the vanilla
        # 0xF0100010 tooltip instead of assuming identical HUD pixels.
        def through_tooltip(y):
            background = pixel(away, .5, y)
            return tuple(round((16 * base + value) / 17) for base, value in zip((16, 0, 16), background))

        if not close(through_tooltip(.5), through_tooltip(.25), 12):
            transparent = close(center, through_tooltip(.5), 3) and close(gutter, through_tooltip(.25), 3)
    return dict(identity=decode_stamp(image) == (marker, 0),
                quadrants=all(map(close, corners, COLORS)),
                ring=all(close(pixel(image, x, .5), (255, 255, 255)) for x in (.42, .58)),
                transparent=transparent)


def gif_frame(image, marker, count):
    found, index = decode_stamp(image)
    if index is not None and found == marker and index < count and close(pixel(image, .5, .5), COLORS[index % 4]):
        return index
    return None


def analyze_playback(samples, count, delay_ms=FRAME_MS):
    """Samples are (monotonic nanoseconds, frame number or None), local to one renderer."""
    if not samples or count not in (4, 16) or delay_ms <= 0:
        raise ValueError("Missing playback samples or invalid GIF specification")
    first = samples[0][0]
    previous = last = None
    transitions = longest = held = 0
    gaps, changes = [], []
    for pos, (now, index) in enumerate(samples):
        if last is not None:
            if now <= last:
                raise ValueError(f"Non-increasing capture timestamp at sample {pos}")
            if now - last > delay_ms * 1_000_000:
                gaps.append(dict(sample=pos, gap_ms=(now - last) / 1e6))
                transitions = 0
        last = now
        if pos and index == previous:
            if index is not None:
                held = max(held, now - since)
            continue
        since = now
        if previous is not None and index == (previous + 1) % count:
            transitions += 1
            longest = max(longest, transitions)
        else:
            transitions = 0
        previous = index
        changes.append(dict(sample=pos, ms=(now - first) / 1e6, index=index))
    duration = (last - first) / 1e6
    stall = held > 4 * delay_ms * 1_000_000
    cycles = longest // count
    return dict(frames=len(samples), ordered_cycles=cycles, changes=changes, duration_ms=duration,
                longest_hold_ms=held / 1e6, possible_stall=stall, sampling_gaps=gaps,
                cycle_evidence=cycles >= 2 and duration >= 2 * count * delay_ms and not (gaps or stall))


def captures(folder):
    rows = {}
    previous = None
    with (folder / "frames.csv").open(encoding="utf-8", newline="") as stream:
        for name, time, hit, width, height, scale, *coords in csv.reader(stream):
            now, hit, width, height = map(int, (time, hit, width, height))
            left, top, w, h, gw, gh, x, y = map(int, coords)
            if (name in rows or not re.fullmatch(r"[a-z0-9-]+", name)
                    or (previous is not None and previous >= now) or hit > now
                    or min(left, top) < 0 or min(w, h) <= 0 or left + w > gw or top + h > gh
                    or not (0 <= x < gw and 0 <= y < gh) or not (0 < float(scale) <= 64)
                    or (ceil(width / float(scale)), ceil(height / float(scale))) != (gw, gh)):
                raise ValueError(f"Invalid framebuffer geometry, name or timestamp for {name}")
            previous = now
            rows[name] = dict(time_ns=now, hit_ns=hit, window=(width, height), scale=float(scale),
                              box=(left, top, w, h, gw, gh), pointer=(x, y))
    return rows


def preview(folder, name, row, cropped):
    width, height = row["window"]
    x, y, w, h, gw, gh = row["box"]
    left, right = [floor(u * width / gw + .5) for u in (x, x + w)]
    top, bottom = [floor(v * height / gh + .5) for v in (y, y + h)]
    with Image.open(folder / (name + ".png")) as image:
        if image.size != ((right - left, bottom - top) if cropped else row["window"]):
            raise ValueError(f"Unexpected framebuffer size at {name}")
        region = image if cropped else image.crop((left, top, right, bottom))
        return region.convert("RGB")


def verify_media(folder, *, assets=None, sources=None, manifest=None):
    """For multiplayer, supply the sender's manifest and sources here, never to the viewer."""
    if manifest is None:
        manifest = json.loads((folder / "fixtures.json").read_text(encoding="utf-8"))
    if manifest["generator"] != GENERATOR:
        raise ValueError("Unsupported media generator")
    if assets is None:
        assets = MEDIA + WEBP if any(name in manifest["files"] for name in WEBP) else MEDIA
    prefixes = {"chart.png": "", "loop.gif": "gif-", "chunks.gif": "chunks-",
                "chart.WeBp": "webp-", "loop.webp": "webp-loop-"}
    if not assets or len(set(assets)) != len(assets) or set(assets).difference(prefixes):
        raise ValueError("Select distinct known media assets")
    rows = captures(folder)
    expected = []
    results = {}
    for asset in assets:
        prefix = prefixes[asset]
        spec = manifest["files"][asset]
        count = ASSETS[asset]
        marker = fixture_marker(manifest["seed"], manifest["role"], manifest["case_id"], manifest["message"], asset)
        if sources is None:
            file = folder / spec["file"]
            if file.resolve().parent != folder.resolve():
                raise ValueError(f"Unexpected source path for {asset}")
            source = file.read_bytes()
        else:
            source = sources[asset]
        if (spec["marker"] != marker or spec["frames"] != count or len(source) != spec["size"]
                or spec["durations_ms"] != [FRAME_MS if count > 1 else 0] * count
                or (spec["width"], spec["height"]) != ((240, 120) if count == 1 else (128, 96))
                or hashlib.sha256(source).hexdigest() != spec["sha256"]):
            raise ValueError(f"Wrong fixture metadata or SHA-256 for {asset}")
        names = [prefix + "chart"] if count == 1 else [name for name in rows if re.fullmatch(prefix + r"\d+", name)]
        if not names or (count > 1 and names != [f"{prefix}{i:03d}" for i in range(len(names))]):
            raise ValueError(f"Missing or misordered capture for {asset}")
        away, back = prefix + "away", prefix + "return"
        expected.extend([*names, away, back])
        if any(name not in rows for name in (names[0], away, back)):
            raise ValueError(f"Missing hover, away or return capture for {asset}")
        start = rows[names[0]]
        width, height = start["box"][2:4]
        checks = dict(aspect=abs(width - height * spec["width"] / spec["height"]) < 2,
                      hover=start["pointer"] != (0, 0) and rows[away]["pointer"] == (0, 0)
                      and rows[back]["pointer"] == start["pointer"]
                      and rows[back]["hit_ns"] > rows[away]["time_ns"])
        for key in ("box", "window", "scale"):
            if any(rows[name][key] != start[key] for name in [*names, away, back]):
                raise ValueError(f"Inconsistent {key} for {asset}")
        if any(rows[name]["pointer"] != start["pointer"] or rows[name]["hit_ns"] != start["hit_ns"]
               for name in names):
            raise ValueError(f"Pointer moved during {asset}")
        absent = preview(folder, away, rows[away], False)
        restored = preview(folder, back, rows[back], False)
        checks["hidden"] = decode_stamp(absent) == (None, None)
        result = dict(checks=checks, marker=marker, box=start["box"],
                      first_visible_ms=(start["time_ns"] - start["hit_ns"]) / 1e6)
        if count == 1:
            initial = preview(folder, names[0], start, False)
            checks.update(chart_checks(initial, marker, absent))
            checks["return"] = all(chart_checks(restored, marker, absent).values())
            checks["hidden"] &= not chart_checks(absent, marker)["quadrants"]
        else:
            samples = [(rows[name]["time_ns"], gif_frame(preview(folder, name, rows[name], i > 0), marker, count))
                       for i, name in enumerate(names)]
            result.update(analyze_playback(samples, count))
            checks.update(first=samples[0][1] is not None, last=samples[-1][1] is not None,
                          cycles=result["cycle_evidence"],
                          tail=result["duration_ms"] >= (2 * count + 4) * FRAME_MS,
                          restored=gif_frame(restored, marker, count) is not None)
        result["passed"] = all(checks.values())
        results[asset] = result
    if list(rows) != expected:
        raise ValueError("Unexpected media capture sequence")
    return dict(passed=all(item["passed"] for item in results.values()), assets=results)


def analyze(samples):
    sequence = []
    previous = None
    streak = best = matched = count = 0
    for rgb in samples:
        count += 1
        current = next((i for i, target in enumerate(COLORS)
                        if max(abs(a - b) for a, b in zip(rgb, target)) <= 45), None)
        if current is not None:
            matched += 1
        if current == previous:
            continue
        if previous is not None and current == (previous + 1) % len(COLORS):
            streak += 1
            best = max(streak, best)
        else:
            streak = 0
        previous = current
        sequence.append({"frame": count, "color": "RGBY"[current] if current is not None else "?"})
    # The last color may remain on screen after the first two successful loops.
    spans = [b["frame"] - a["frame"] for a, b in zip(sequence, sequence[1:])
             if a["color"] != "?"]
    tail = count - sequence[-1]["frame"] + 1 if sequence else count
    longest = max([tail, *spans])
    stalled = bool(spans and longest > 4 * median(spans))
    return {"frames": count, "matched": matched, "ordered_cycles": best // len(COLORS),
            "tail_frames": tail, "longest_hold_frames": longest,
            "possible_stall": stalled, "changes": sequence,
            "cycle_evidence": best >= 2 * len(COLORS)}


def samples(paths, box):
    size = None
    for path in paths:
        with Image.open(path) as frame:
            if size and frame.size != size:
                raise ValueError("Inconsistent frame size")
            size = frame.size
            if box:
                if box[0] < 0 or box[1] < 0 or box[2] > size[0] or box[3] > size[1]:
                    raise ValueError("Sample box outside frame")
                frame = frame.crop(box)
            yield ImageStat.Stat(frame.convert("RGB")).median


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="Chronological PNG frames captured by the game")
    parser.add_argument("--media", action="store_true", help="Verify the driver's stamped captures and timestamps")
    parser.add_argument("--box", type=int, nargs=4, metavar=("LEFT", "TOP", "WIDTH", "HEIGHT"))
    args = parser.parse_args()
    if args.media:
        if args.box:
            parser.error("Media captures already contain measured boxes")
        try:
            result = verify_media(args.folder)
        except (OSError, KeyError, ValueError, TypeError) as exc:
            parser.error(str(exc))
        print(json.dumps(result))
        raise SystemExit(0 if result["passed"] else 1)
    box = None
    if args.box:
        x, y, w, h = args.box
        if min(w, h) < 1:
            parser.error("Empty box")
        box = (x, y, x+w, y+h)
    paths = sorted(args.folder.glob("*.png"),
                   key=lambda p: [int(s) if s.isdigit() else s for s in re.split(r"(\d+)", p.name)])
    if not paths:
        parser.error("No PNG frames")
    result = analyze(samples(paths, box))
    print(json.dumps(result))
    raise SystemExit(0 if result["cycle_evidence"] and not result["possible_stall"] else 1)


if __name__ == "__main__":
    main()
