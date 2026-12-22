import math
import sys
import tempfile
import unittest
import wave
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from film import audit, demo, read, render, save, storyboard, timestamp


class EditTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "example"
        demo(self.root)
        self.cfg = self.root / "plan.json"
        self.boards = self.root / "storyboard"

    def test_edit_with_audio(self):
        render(self.cfg, self.boards, self.root / "first")
        self.assertEqual(read(self.root / "first/verification.json")["decoded"], 72)
        for i in (1, 2):
            with wave.open(str(self.root / f"tone{i}.wav"), "wb") as tone:
                tone.setparams((1, 1, 8000, 8000, "NONE", "not compressed"))
                tone.writeframes(bytes(int(127 + 24 * math.sin(i * x * 0.1)) for x in range(8000)))
        plan = {
            "size": [400, 300],
            "fps": 24,
            "narration": "tone1.wav",
            "music": "tone2.wav",
            "shots": [
                {
                    "path": "first/film.mp4",
                    "kind": "synthetic",
                    "first": 21,
                    "frames": 24,
                    "caption": "Synthetic clip",
                }
            ],
        }
        save(self.cfg, plan)
        storyboard(self.cfg, self.root / "second-board")
        render(self.cfg, self.root / "second-board", self.root / "second")
        r = read(self.root / "second/verification.json")
        self.assertEqual(r["decoded"], 24)
        self.assertEqual(len(r["audio"]), 2)
        self.assertIn("00:00:01,000", (self.root / "second/film.srt").read_text())
        plan["shots"][0]["first"] = 66
        save(self.cfg, plan)
        with self.assertRaisesRegex(ValueError, "exceeds"):
            storyboard(self.cfg, self.root / "invalid")

    def test_stale_boards(self):
        (self.boards / "captions.srt").write_text("changed")
        with self.assertRaisesRegex(ValueError, "changed"):
            render(self.cfg, self.boards, self.root / "bad")
        self.assertFalse((self.root / "bad").exists())

    def test_containment_and_time(self):
        self.assertEqual(timestamp(90000, 25), "01:00:00,000")
        cfg = read(self.cfg)
        cfg["shots"][0]["path"] = "../shape.png"
        save(self.cfg, cfg)
        with self.assertRaises(ValueError):
            audit(self.cfg)
        cfg["size"] = [241, 360]
        save(self.cfg, cfg)
        with self.assertRaises(ValueError):
            audit(self.cfg)
