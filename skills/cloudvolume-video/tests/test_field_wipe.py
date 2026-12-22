import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.parse import unquote

import cv2
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from cloudvolume_video import Pipeline, load_config
from field_wipe import reveal, run


class FieldTest(unittest.TestCase):
    def test_scale_not_clamped(self):
        pipe = Pipeline.__new__(Pipeline)
        pipe.cv2, pipe.W, pipe.H = cv2, 960, 540
        frame = np.zeros((540, 960, 3), np.uint8)
        with patch.object(cv2, "line", wraps=cv2.line) as line:
            for length in (25, 550):
                pipe.draw_scale(frame, length, fov_nm=960000)
                start, end = line.call_args.args[1:3]
                self.assertEqual(end[0] - start[0], length)
            for length in (4, 1000):
                with self.assertRaisesRegex(ValueError, "does not fit"):
                    pipe.draw_scale(frame, length, fov_nm=960000)

    def test_raw_only_end_to_end(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "config.json"
            cfg = {
                "project_name": "demo",
                "source_root": "inputs",
                "output_root": str(root / "out"),
                "specimens": [
                    {
                        "id": "raw",
                        "label": "Synthetic",
                        "raw": "plane",
                        "raw_only": True,
                        "stops_um": [[400, 400], [600, 400]],
                    }
                ],
                "video": {
                    "width": 960,
                    "height": 540,
                    "fps": 8,
                    "metadata_seconds": 0.25,
                    "zoom_seconds": 0.5,
                    "hold_seconds": 0.25,
                    "move_seconds": 0.25,
                    "detail_resolution_nm": 500,
                    "preview_resolution_nm": 2000,
                    "overview_scale_bar_um": 100,
                    "fade_frames": 4,
                },
            }
            path.write_text(json.dumps(cfg))

            def raw_plane(dataset, res, x0, x1, y0, y1, origin, categorical, **kwargs):
                self.assertEqual(dataset, "plane")
                self.assertFalse(categorical)
                return np.full((y1 - y0, x1 - x0), 100, np.uint8)

            with patch("cloudvolume_video.deps", return_value=(cv2, np, None)):
                pipe = Pipeline(path)
            pipe.native_meta = lambda _: {
                "size_xy": [2000, 1600],
                "resolution_nm": [500, 500],
                "origin_nm": [0, 0],
                "physical_size_nm": [1000000, 800000],
            }
            pipe.read_aligned = raw_plane
            spec = pipe.cfg["specimens"][0]
            with patch("builtins.print"):
                pipe.storyboard(spec)
                pipe.render(spec, reuse_assets=True)
                pipe.verify(spec)
            out = root / "out/raw"
            info = json.loads((out / "keyframes.json").read_text())
            self.assertEqual([r["kind"] for r in info["timeline"]], ["metadata", "camera_tour"])
            self.assertEqual(info["density"], {})
            self.assertEqual(info["frame_count"], 12)
            self.assertEqual(len(list((out / "frames").glob("*.png"))), 12)
            self.assertTrue(json.loads((out / "verification.json").read_text())["passed"])
            self.assertEqual(
                {p.name for p in (out / "assets").glob("*.png")}, {"metadata.png", "all.png"}
            )
            self.assertNotEqual(
                (out / "frames/0000002.png").read_bytes(), (out / "frames/0000001.png").read_bytes()
            )

    def test_wipe(self):
        a = Image.new("RGB", (100, 80), "white")
        b = Image.new("RGB", (100, 80), "red")
        mid = reveal(a, b, 55, 2)
        self.assertEqual(mid.getpixel((52, 40)), (255, 0, 0))
        self.assertEqual(mid.getpixel((54, 40)), (0, 0, 0))
        self.assertEqual(mid.getpixel((59, 40)), (255, 255, 255))
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            a = np.full((96, 160), 112, np.uint8)
            ids = np.zeros(a.shape, np.uint64)
            ids[5:69, 20:110] = 2**54 + 7
            ids[7:40, 120:132] = 81
            for name, data in (("intensity", a), ("binary", ids > 0), ("ids", ids)):
                np.save(root / name, data)
            sample = Path(__file__).resolve().parents[1] / "assets/reveal.example.json"
            cfg = root / "reveal.json"
            cfg.write_bytes(sample.read_bytes())
            with self.assertRaisesRegex(ValueError, "Verify ROI"):
                run(cfg, root / "unchecked")
            settings = json.loads(cfg.read_text())
            settings["aligned_yx"] = True
            cfg.write_text(json.dumps(settings))
            run(cfg, root / "demo")
            r = json.loads((root / "demo/reveal.json").read_text())
            self.assertEqual(r["duration_ms"], 3900)
            self.assertEqual(r["scale_bar_pixels"], 30)
            with Image.open(root / "demo/reveal.gif") as gif:
                self.assertGreater(gif.n_frames, 2)
                gif.seek(gif.n_frames - 1)
                self.assertEqual(gif.size, (160, 96))
            np.save(root / "ids", ids[:-1])
            with self.assertRaises(ValueError):
                run(cfg, root / "bad")
            np.save(root / "binary", np.zeros_like(a))
            with self.assertRaisesRegex(ValueError, "Identical consecutive"):
                run(cfg, root / "unchanged")

    def test_raw_only_viewer_and_cache(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "project.json"
            spec = {"id": "one", "label": "Field", "raw": "intensity"}
            config = {
                "specimens": [spec],
                "project_name": "test",
                "source_root": "in",
                "output_root": "out",
            }
            path.write_text(json.dumps(config))
            with self.assertRaises(ValueError):
                load_config(path)
            spec["raw_only"] = True
            path.write_text(json.dumps(config))
            pipe = Pipeline.__new__(Pipeline)
            pipe.cfg = load_config(path)
            pipe.v = pipe.cfg["video"]
            pipe.W, pipe.H, pipe.output_root = 960, 540, root
            specimen = pipe.cfg["specimens"][0]
            self.assertEqual(specimen["layers"], [])
            out = root / "one"
            out.mkdir()
            manifest = {
                "specimen": specimen,
                "stops_nm_relative_to_raw_origin": [[20000, 20000]],
                "preview_meta": {
                    "resolution_nm": [8, 8],
                    "raw_origin_nm": [0, 0],
                    "size_xy": [640, 480],
                    "preview_bounds_nm_relative_xyxy": [0, 50000, 0, 50000],
                },
            }
            pipe.write_ngvideo(specimen, manifest)
            viewer = unquote((out / "tour.ngvideo").read_text())
            self.assertNotIn("segmentation", viewer)
            self.assertIn("Original", viewer)
            manifest["specimen"] = {"layers": [{"id": "mask"}]}
            (out / "asset_manifest.json").write_text(json.dumps(manifest))
            with self.assertRaisesRegex(RuntimeError, "storyboard"):
                pipe.load_approved_assets(specimen)
            spec["layers"] = [{"id": "mask"}]
            path.write_text(json.dumps(config))
            with self.assertRaisesRegex(ValueError, "raw_only"):
                load_config(path)
