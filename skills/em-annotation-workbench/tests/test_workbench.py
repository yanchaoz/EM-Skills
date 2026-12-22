import base64
import io
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image, PngImagePlugin

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from workbench import collect, demo, packet, read, save, validate_mark


class ReaderTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "demo"
        demo(self.root)
        self.key = self.root / "batch/private/key.json"
        private = read(self.key)
        self.docs = []
        for i, (reader, m) in enumerate(private["readers"].items()):
            answers = [{"code": k, "decision": "present", "marks": []} for k in m["items"]]
            doc = self.root / f"{i}.json"
            save(doc, {"kind": private["kind"], "reader": reader, "answers": answers})
            self.docs.append(doc)

    def test_round_trip(self):
        out = self.root / "out"
        collect(self.key, self.docs, out)
        result = read(out / "decisions.json")
        self.assertEqual(result["scientific_approval"], "withheld")
        self.assertEqual(result["readers"][0]["answers"], result["readers"][1]["answers"])
        with self.assertRaises(ValueError):
            collect(self.key, [self.docs[0]] * 2, self.root / "bad")
        with self.assertRaises(ValueError):
            collect(self.key, self.docs[:1], self.root / "bad")

    def test_invalid(self):
        base = read(self.docs[0])
        for change in [
            {"code": "wrong"},
            {"decision": ""},
            {"marks": [{"unknown": 1}]},
            {"marks": [{"kind": "point", "label": 1, "points": [[320, 0]]}]},
        ]:
            bad = read(self.docs[0])
            bad["answers"][0].update(change)
            save(self.root / "reject.json", bad)
            with self.assertRaises(ValueError):
                collect(self.key, [self.root / "reject.json", self.docs[1]], self.root / "bad")
        base["answers"][0] = base["answers"][1]
        save(self.docs[0], base)
        with self.assertRaises(ValueError):
            collect(self.key, self.docs, self.root / "bad")
        with self.assertRaises(ValueError):
            validate_mark(
                {"kind": "polygon", "label": 1, "points": [[1, 2], [2, 3], [3, 4]]}, 10, 10, 1
            )

    def test_private_metadata(self):
        cfg = read(self.root / "config.json")
        cfg["fields"][0]["private"] = "NOT-FOR-READER"
        cfg["queue_sha256"] = "a" * 64
        info = PngImagePlugin.PngInfo()
        info.add_text("private", "NOT-FOR-READER")
        Image.new("L", (64, 64), 120).save(self.root / "shape-1.png", pnginfo=info)
        save(self.root / "local.json", cfg)
        packet(self.root / "local.json", self.root / "safe")
        html = (self.root / "safe/packets/reader-1.html").read_text(encoding="utf-8")
        self.assertNotIn("shape-1.png", html)
        self.assertNotIn("NOT-FOR-READER", html)
        self.assertNotIn(cfg["queue_sha256"], html)
        self.assertEqual(
            read(self.root / "safe/private/key.json")["queue_sha256"], cfg["queue_sha256"]
        )
        import re

        payloads = re.findall(r'"png": "([^"]+)"', html)
        self.assertEqual(len(payloads), len(cfg["fields"]))
        for payload in payloads:
            with Image.open(io.BytesIO(base64.b64decode(payload))) as image:
                self.assertNotIn("private", image.info)
        cfg["pixels_reviewed"] = False
        save(self.root / "unchecked.json", cfg)
        with self.assertRaises(ValueError):
            packet(self.root / "unchecked.json", self.root / "no")
