import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from reader_agreement import agreement


def fixture(first, second):
    rows = [
        {
            "reader": str(i),
            "answers": [
                {"index": j, "decision": v, "pixel_sha256": str(j), "size": [9, 9]}
                for j, v in enumerate(votes)
            ],
        }
        for i, votes in enumerate((first, second))
    ]
    return {"batch": "toy", "kind": "offline-decisions-v1", "readers": rows}


class Ratings(unittest.TestCase):
    def test_kappa(self):
        pair = ["absent", "present"]
        self.assertEqual(agreement(fixture(pair, pair))["unweighted_kappa"], 1)
        self.assertEqual(agreement(fixture(pair, pair[::-1]))["unweighted_kappa"], -1)
        self.assertIsNone(agreement(fixture(pair[:1], pair[:1]))["unweighted_kappa"])
        result = agreement(fixture(["uncertain"], ["uncertain"]))
        self.assertEqual(result["disagreements"], 0)
        self.assertEqual(len(result["adjudication"]), 1)
        self.assertEqual(result["scientific_approval"], "withheld")

    def test_mismatch(self):
        doc = fixture(["absent"], ["present"])
        doc["readers"][1]["answers"][0]["pixel_sha256"] = "changed"
        with self.assertRaises(ValueError):
            agreement(doc)
