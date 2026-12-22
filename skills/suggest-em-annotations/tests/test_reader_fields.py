import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from export_reader_fields import digest, export


class TestExport(unittest.TestCase):
    def test_exact_slice_and_guards(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            raw, queue = root / "raw.npy", root / "queue.json"
            a = np.arange(3 * 8 * 7, dtype=np.uint8).reshape(3, 8, 7)
            np.save(raw, a)
            cfg = {
                "source": {
                    "shape_zyx": list(a.shape),
                    "axes": "zyx",
                    "source_sha256": digest(raw),
                    "voxel_size_nm_zyx": [9, 4, 4],
                },
                "accepted_count": 1,
                "kind": "em_annotation_final_queue",
                "status": "FINAL_HUMAN_REVIEWED",
                "review": {"reviewer": "tester", "reviewed_at": "2000-01-01"},
                "accepted_subvolumes": [
                    {
                        "candidate_id": "a",
                        "review_status": "accept",
                        "bbox_zyx": [[1, 2, 3], [3, 7, 6]],
                    }
                ],
            }
            queue.write_text(json.dumps(cfg))
            export(queue, raw, root / "one", offset=1)
            with Image.open(root / "one/plane-0000.png") as img:
                np.testing.assert_array_equal(np.asarray(img), a[2, 2:7, 3:6])
            self.assertFalse(json.loads((root / "one/config.json").read_text())["pixels_reviewed"])
            export(queue, raw, root / "all", all_planes=True)
            self.assertEqual(len(list((root / "all").glob("*.png"))), 2)
            with self.assertRaises(ValueError):
                export(queue, raw, root / "none", offset=2)
            np.save(raw, a + 1)
            with self.assertRaises(ValueError):
                export(queue, raw, root / "none", offset=0)
            cfg["status"] = "DRAFT_REQUIRES_HUMAN_REVIEW"
            queue.write_text(json.dumps(cfg))
            with self.assertRaises(ValueError):
                export(queue, raw, root / "none", offset=0)
