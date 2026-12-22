import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from proximity import demo, measure


def settings(dim=2):
    return {
        "aligned": True,
        "axes": "zyx"[-dim:],
        "spacing_nm": [10, 4, 3][-dim:],
        "origin_nm": [0] * dim,
        "source_kind": "instance",
        "thresholds_nm": [3, 6, 10],
    }


class TestProximity(unittest.TestCase):
    def test_demo(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "demo"
            demo(out)
            r = json.loads((out / "result/summary.json").read_text())
            self.assertEqual(r["eligible_objects"], 2)
            self.assertEqual(r["exclusions"]["excluded_union"], 1)
            self.assertEqual(sum(b["centroid_count"] for b in r["bins"]), 2)
            item = r["thresholds"][1]
            self.assertEqual(item["object_fraction"], 0.5)
            self.assertEqual(item["boundary_site_fraction"], 2 / 16)
            self.assertAlmostEqual(item["weighted_boundary_fraction"], 11 / 86)
            with self.assertRaises(FileExistsError):
                demo(out)

    def test_volume_spacing_large_ids_and_centers(self):
        a = np.zeros((6, 7, 7), dtype=np.uint64)
        b = np.zeros_like(a)
        a[2, 3, 3], b[3, 3, 3] = 2**60 + 1, 1
        r, rows = measure(a, b, np.ones_like(a), settings(3))
        self.assertEqual(rows[0]["id"], 2**60 + 1)
        self.assertEqual(rows[0]["nearest_nm"], 10)
        self.assertEqual(rows[0]["z_nm"], 25)
        self.assertEqual(r["exposed_measure"], 2 * (12 + 30 + 40))
        self.assertEqual([x["near_objects"] for x in r["thresholds"]], [0, 0, 1])

    def test_exclusions_not_double_counted(self):
        a = np.zeros((10, 10), dtype=int)
        a[0, 4], a[4, 4], a[7, 4] = 1, 2, 3
        v = np.ones_like(a)
        v[4, 3] = 0
        b = np.zeros_like(a)
        b[0, 4] = 1
        r, rows = measure(a, b, v, settings())
        self.assertEqual([x["id"] for x in rows], [3])
        self.assertEqual(r["exclusions"]["excluded_union"], 2)
        self.assertEqual(r["exclusions"]["overlap"], 1)
        self.assertEqual(r["exclusions"]["edge_or_invalid"], 2)

    def test_semantic_and_empty(self):
        z = np.zeros((8, 7), dtype=int)
        a = z.copy()
        a[3, 3:5] = [1, 2]
        v = np.ones_like(a)
        r, rows = measure(a, z, v, settings())
        self.assertEqual(r["exposed_measure"], 28)
        self.assertIsNone(rows[0]["nearest_nm"])
        self.assertEqual(r["thresholds"][0]["object_fraction"], 0)
        self.assertIsNone(measure(z, a, v, settings())[0]["thresholds"][0]["object_fraction"])
        cfg = dict(settings(), source_kind="semantic")
        sem, rows = measure(a > 0, z, v, cfg)
        self.assertEqual(sem["exposed_measure"], 20)
        self.assertIsNone(sem["eligible_objects"])
        self.assertEqual(rows, [])
        with self.assertRaises(ValueError):
            measure(a > 0, a, v, cfg)

    def test_inputs(self):
        a = np.ones((5, 4), dtype=int)
        for override in [
            {"aligned": False},
            {"axes": "xy"},
            {"spacing_nm": [1, 0]},
            {"thresholds_nm": [np.nan]},
            {"thresholds_nm": [4, 2]},
        ]:
            with self.assertRaises(ValueError):
                measure(a, a, a, dict(settings(), **override))
        for bad in [a[:-1], -a, a.astype(float)]:
            with self.assertRaises(ValueError):
                measure(bad, a, a, settings())


if __name__ == "__main__":
    unittest.main()
