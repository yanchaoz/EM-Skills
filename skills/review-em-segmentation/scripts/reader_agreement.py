"""Audit two independent field ratings from a collected workbench batch."""

import argparse
import json
from pathlib import Path

CATEGORIES = ("present", "absent", "uncertain", "unusable")


def agreement(doc):
    if doc.get("kind") != "offline-decisions-v1" or len(doc["readers"]) != 2:
        raise ValueError("Expected exactly two complete workbench returns")
    a, b = doc["readers"]
    if not a["reader"] or not b["reader"] or a["reader"] == b["reader"]:
        raise ValueError("Require distinct reader packets")

    def index(reader):
        rows = reader["answers"]
        items = {r["index"]: r for r in rows}
        if not items or len(items) != len(rows) or set(items) != set(range(len(rows))):
            raise ValueError("Missing or duplicate fields")
        return items

    left, right = index(a), index(b)
    if left.keys() != right.keys():
        raise ValueError("Reader field sets differ")
    table = {u: {v: 0 for v in CATEGORIES} for u in CATEGORIES}
    review = []
    for i in sorted(left):
        r, s = left[i], right[i]
        if (
            not r["pixel_sha256"]
            or r["pixel_sha256"] != s["pixel_sha256"]
            or r["size"] != s["size"]
        ):
            raise ValueError("Fields are not aligned")
        u, v = r["decision"], s["decision"]
        if u not in CATEGORIES or v not in CATEGORIES:
            raise ValueError("Unrated field")
        table[u][v] += 1
        if u != v or u in ("uncertain", "unusable"):
            review.append({"index": i, "first": u, "second": v})
    n = len(left)
    same = sum(table[c][c] for c in CATEGORIES)
    expected = sum(
        sum(table[c].values()) * sum(table[r][c] for r in CATEGORIES) for c in CATEGORIES
    )
    denom = n * n - expected
    return {
        "batch": doc["batch"],
        "n": n,
        "disagreements": n - same,
        "matrix": table,
        "observed_agreement": same / n,
        "unweighted_kappa": (same * n - expected) / denom if denom else None,
        "adjudication": review,
        "scientific_approval": "withheld",
        "scope": "field categories only; not localization, segmentation accuracy or consensus truth",
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("decisions", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    result = agreement(json.loads(args.decisions.read_text(encoding="utf-8")))
    with args.output.open("x", encoding="utf-8") as file:
        json.dump(result, file, indent=2, allow_nan=False)
