"""Extract explicitly requested planes from a finalized annotation queue."""

import argparse
import hashlib
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for part in iter(lambda: f.read(1024 * 1024), b""):
            h.update(part)
    return h.hexdigest()


def export(queue, raw, out, *, all_planes=False, offset=None):
    if (offset is None) == (not all_planes) or (
        offset is not None and (type(offset) is not int or offset < 0)
    ):
        raise ValueError("Choose all planes or a single nonnegative relative z index")
    doc = json.loads(queue.read_text(encoding="utf-8"))
    if (
        doc.get("kind") != "em_annotation_final_queue"
        or doc.get("status") != "FINAL_HUMAN_REVIEWED"
    ):
        raise ValueError("Only a human-finalized queue is eligible")
    if not all(str(doc["review"].get(k, "")).strip() for k in ("reviewer", "reviewed_at")):
        raise ValueError("Missing review record")
    src = doc["source"]
    if src["axes"] != "zyx" or not src.get("source_sha256") or src["source_sha256"] != digest(raw):
        raise ValueError("Source identity or axis mismatch")
    if raw.suffix.lower() == ".npy":
        volume = np.load(raw, mmap_mode="r", allow_pickle=False)
    elif raw.suffix.lower() in (".tif", ".tiff"):
        import tifffile

        volume = tifffile.memmap(raw, mode="r")
    else:
        raise ValueError("Use a memory-mappable TIFF or NPY volume")
    spacing = src["voxel_size_nm_zyx"]
    if (
        volume.ndim != 3
        or list(volume.shape) != src["shape_zyx"]
        or volume.dtype != np.uint8
        or len(spacing) != 3
        or not all(type(v) in (float, int) and math.isfinite(v) and v > 0 for v in spacing)
    ):
        raise ValueError("Expected aligned uint8 ZYX and calibrated spacing")
    accepted = doc["accepted_subvolumes"]
    if not accepted or len(accepted) != doc["accepted_count"]:
        raise ValueError("Missing or inconsistent accepted entries")
    seen = set()
    fields = []
    for row in accepted:
        cid = row["candidate_id"]
        if not cid or cid in seen or row["review_status"] != "accept":
            raise ValueError("Unreviewed or duplicate candidate")
        seen.add(cid)
        lo, hi = row["bbox_zyx"]
        if (
            len(lo) != 3
            or len(hi) != 3
            or not all(
                type(a) is int and type(b) is int and 0 <= a < b <= n
                for a, b, n in zip(lo, hi, volume.shape)
            )
        ):
            raise ValueError("Out-of-bounds half-open box")
        if offset is not None and lo[0] + offset >= hi[0]:
            raise ValueError("Requested plane outside accepted box")
        if (hi[1] - lo[1]) * (hi[2] - lo[2]) > 16_777_216 or min(hi[1] - lo[1], hi[2] - lo[2]) < 2:
            raise ValueError("Field dimensions outside reader limits")
        for z in range(lo[0], hi[0]) if all_planes else [lo[0] + offset]:
            if len(fields) >= 256:
                raise ValueError("Too many planes; plan a smaller batch")
            fields.append(
                {
                    "image": f"plane-{len(fields):04d}.png",
                    "spacing_nm_yx": spacing[1:],
                    "candidate_id": cid,
                    "source_start_zyx": [z, *lo[1:]],
                    "stop_yx": hi[1:],
                }
            )
    out.mkdir(parents=True, exist_ok=False)
    for field in fields:
        z, y, x = field["source_start_zyx"]
        j, k = field["stop_yx"]
        Image.fromarray(volume[z, y:j, x:k]).save(out / field["image"])
    if digest(raw) != src["source_sha256"]:
        raise ValueError("Source changed; quarantine this export")
    cfg = {
        "purpose": "annotation",
        "pixels_reviewed": False,
        "classes": 1,
        "readers": 2,
        "source_sha256": src["source_sha256"],
        "queue_sha256": digest(queue),
        "fields": fields,
    }
    (out / "config.json").write_text(json.dumps(cfg, indent=2), encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("queue", type=Path)
    parser.add_argument("raw", type=Path)
    parser.add_argument("out", type=Path)
    choice = parser.add_mutually_exclusive_group(required=True)
    choice.add_argument("--all-planes", action="store_true")
    choice.add_argument("--offset", type=int)
    export(**vars(parser.parse_args()))
