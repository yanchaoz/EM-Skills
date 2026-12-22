import json
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from compare_projections import compare, digest


class ProjectionTests(unittest.TestCase):
    def test_batch(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)

            def make(n, scale=1, angle=0):
                img, meta = root / f"{n}.png", root / f"{n}.json"
                Image.new("L", (200, 100), n).save(img)
                doc = {
                    "status": "complete",
                    "completed": True,
                    "outputs": [{"sha256": digest(img)}],
                    "camera_projection": {
                        "type": "ORTHO",
                        "world_screen_width_mm": 0.02 * scale,
                        "world_screen_height_mm": 0.01 * scale,
                        "pixel_aspect_xy": [1, 1],
                    },
                    "render": {"resolution": [200, 100]},
                    "camera": {"rotation_euler_rad": [angle, 0, 0]},
                    "transform": {"volume_scale_xyz": [1e-5, 1e-5, n * 1e-5], "reflect_z": False},
                }
                meta.write_text(json.dumps(doc))
                return meta, img

            a, b = make(1), make(2)
            self.assertAlmostEqual(compare([a, b])["panels"][0]["nm_per_pixel"], 100)
            with self.assertRaisesRegex(ValueError, "magnification"):
                compare([a, make(3, scale=2)])
            with self.assertRaisesRegex(ValueError, "orientation"):
                compare([a, make(4, angle=0.7)])
            with self.assertRaisesRegex(ValueError, "belong"):
                compare([a, (b[0], a[1])])
