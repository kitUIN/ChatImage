"""Synthetic renderer inputs exercise the verifier only. They never stand in for a game run."""
import csv
import hashlib
from importlib.util import find_spec
import json
from pathlib import Path
import tempfile
import unittest

if find_spec("PIL"):
    from PIL import Image
    from fixtures import ASSETS, generate
    from frames import analyze_playback, chart_checks, decode_stamp, gif_frame, verify_media


@unittest.skipUnless(find_spec("PIL"), "Install Pillow to test the media verifier")
class MarkerTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.files = generate(self.folder, "one", seed="seed", message=2)
        self.manifest = json.loads((self.folder / "fixtures.json").read_text())

    def test_replay_and_direction(self):
        replay = generate(self.folder, "two", seed="seed", message=2)
        for name, file in self.files.items():
            self.assertEqual(file.read_bytes(), replay[name].read_bytes())
            spec = self.manifest["files"][name]
            self.assertEqual(hashlib.sha256(file.read_bytes()).hexdigest(), spec["sha256"])
            if not ASSETS[name]:
                continue
            with Image.open(file) as image:
                self.assertEqual((spec["width"], spec["height"]), image.size)
                self.assertEqual(spec["frames"], image.n_frames)
                for index in range(image.n_frames):
                    image.seek(index)
                    self.assertEqual(image.info.get("duration", 0), spec["durations_ms"][index])
                    self.assertEqual((spec["marker"], index), decode_stamp(image.convert("RGB")))
        self.assertGreater(self.files["chunks.gif"].stat().st_size, 49152)
        self.assertNotEqual(self.files["chart.png"].read_bytes(), self.files["测试 空格.png"].read_bytes())
        for changed in (dict(seed="new"), dict(role="B"), dict(case_id="N05"), dict(message=3)):
            generate(self.folder, "other", **(dict(seed="seed", message=2) | changed))
            other = json.loads((self.folder / "fixtures.json").read_text())
            for name in ("chart.png", "loop.gif", "chunks.gif"):
                for key in ("marker", "sha256"):
                    self.assertNotEqual(other["files"][name][key], self.manifest["files"][name][key])
            with Image.open(self.files["chunks.gif"]) as previous:
                self.assertIsNone(gif_frame(previous.convert("RGB"), other["files"]["chunks.gif"]["marker"], 16))

    def test_playback(self):
        def evaluate(indices, gap=0):
            return analyze_playback([(i * 300_000_000 + (gap if i > 3 else 0), n)
                                     for i, n in enumerate(indices)], 16)

        normal = [(i + 11) % 16 for i in range(33)]
        self.assertTrue(evaluate(normal)["cycle_evidence"])
        early = [i % 4 for i in range(52)]
        for broken in (early, [1] * 65, normal[:-1], normal[:15] + normal[16:],
                       normal[:8] + [None] + normal[9:], normal[:8] + [10, 9] + normal[10:]):
            self.assertFalse(evaluate(broken)["cycle_evidence"])
        stalled = evaluate(normal + [normal[-1]] * 6)
        self.assertTrue(stalled["possible_stall"])
        self.assertFalse(stalled["cycle_evidence"])
        interrupted = evaluate(normal, 600_000_000)
        self.assertTrue(interrupted["sampling_gaps"])
        self.assertFalse(interrupted["cycle_evidence"])
        with self.assertRaises(ValueError):
            analyze_playback([(1, 0), (1, 1)], 4)

    def test_chart(self):
        marker = self.manifest["files"]["chart.png"]["marker"]
        with Image.open(self.files["chart.png"]) as chart:
            image = chart.convert("RGB")
        self.assertTrue(all(chart_checks(image, marker).values()))
        self.assertFalse(chart_checks(image, "wrong")["identity"])
        image.putpixel((120, 30), (19, 3, 16))
        self.assertFalse(chart_checks(image, marker)["transparent"])
        image.putpixel((120, 60), (255, 255, 255))
        self.assertFalse(chart_checks(image, marker)["transparent"])

    def test_transparent_chart_over_health_and_chat(self):
        marker = self.manifest["files"]["chart.png"]["marker"]
        with Image.open(self.files["chart.png"]) as chart:
            image = chart.convert("RGB")
        away = Image.new("RGB", image.size)
        away.putpixel((120, 60), (255, 19, 19))
        away.putpixel((120, 30), (251, 251, 251))
        image.putpixel((120, 60), (30, 1, 16))
        image.putpixel((120, 30), (30, 15, 30))
        self.assertTrue(chart_checks(image, marker, away)["transparent"])
        image.putpixel((120, 60), (30, 15, 30))
        self.assertFalse(chart_checks(image, marker, away)["transparent"])

    def simulate(self, scale, interval, webp=False):
        # Construct fake capture data to test both full-frame and cropped storage.
        w, h = 280 * scale, 160 * scale
        clock = 0
        with (self.folder / "frames.csv").open("w", newline="") as stream:
            writer = csv.writer(stream)
            assets = [("chart.png", ""), ("loop.gif", "gif-"), ("chunks.gif", "chunks-")]
            if webp:
                assets.extend([("chart.WeBp", "webp-"), ("loop.webp", "webp-loop-")])
            for name, prefix in assets:
                count = ASSETS[name]
                height = 62 if count == 1 else 93
                hit = clock
                total_ms = 1 if count == 1 else 2 * count * 300 + 1800
                names = [prefix + "chart"] if count == 1 else [
                    prefix + f"{i:03d}" for i in range(total_ms // interval + 1)]
                with Image.open(self.files[name]) as asset:
                    for i, capture in enumerate([*names, prefix + "away", prefix + "return"]):
                        clock += interval * 1_000_000
                        away = capture.endswith("away")
                        if capture.endswith("return"):
                            hit = clock - 1
                        writer.writerow([capture, clock, hit, w, h, scale, 8, 8, 125, height, 280, 160,
                                         0 if away else 2, 0 if away else 80])
                        asset.seek((i * interval // 300 + 3) % count)
                        region = asset.convert("RGBA").resize((125 * scale, height * scale), Image.Resampling.NEAREST)
                        if 0 < i < len(names):
                            output = region
                        else:
                            output = Image.new("RGB", (w, h), (19, 3, 16))
                            if not away:
                                output.paste(region, (8 * scale, 8 * scale), region)
                        output.save(self.folder / (capture + ".png"))

    def test_driver_format_with_scaled_crops(self):
        for scale, interval in ((1, 150), (2, 100)):
            self.simulate(scale, interval)
            result = verify_media(self.folder)
            self.assertTrue(result["passed"], result)
        (self.folder / "chunks-002.png").unlink()
        with self.assertRaises(FileNotFoundError):
            verify_media(self.folder)
        self.files["loop.gif"].write_bytes(b"wrong data")
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            verify_media(self.folder)

    def test_webp_media_driver(self):
        from mc_smoke import media_result
        self.files = generate(self.folder, "five", seed="seed", webp=True)
        self.simulate(1, 150, webp=True)
        result = verify_media(self.folder)
        self.assertTrue(result["passed"], result)
        self.assertTrue(result["assets"]["chart.WeBp"]["checks"]["transparent"])
        self.assertGreaterEqual(result["assets"]["loop.webp"]["ordered_cycles"], 2)
        self.assertTrue(media_result(self.folder, ""))
        (self.folder / "webp-loop-002.png").unlink()
        self.assertFalse(media_result(self.folder, ""))

    def test_viewer_has_no_sender_files(self):
        self.simulate(1, 150)
        viewer = self.folder / "viewer"
        viewer.mkdir()
        rows = (self.folder / "frames.csv").read_text().splitlines(keepends=True)
        (viewer / "frames.csv").write_text("".join(row for row in rows if row.startswith("chunks-")))
        for capture in self.folder.glob("chunks-*.png"):
            capture.rename(viewer / capture.name)
        sources = {"chunks.gif": self.files["chunks.gif"].read_bytes()}
        args = dict(manifest=self.manifest, assets=("chunks.gif",), sources=sources)
        self.assertTrue(verify_media(viewer, **args)["passed"])
        sources["chunks.gif"] = self.files["loop.gif"].read_bytes()
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            verify_media(viewer, **args)
