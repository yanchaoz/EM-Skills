"""Verify same-scale, same-view orthographic panels without changing the renders."""

import argparse
import json
import math
from pathlib import Path

from annotate_scale import digest
from PIL import Image


def check(manifest, image):
    data = json.loads(manifest.read_text(encoding="utf-8"))
    if data.get("status") != "complete" or data.get("completed") is not True:
        raise ValueError("Unfinished render")
    h = digest(image)
    if not any(entry["sha256"] == h for entry in data["outputs"]):
        raise ValueError("File does not belong to the render")
    with Image.open(image) as f:
        w, hpx = f.size
        f.verify()
    p = data["camera_projection"]
    if p["type"] != "ORTHO" or data["render"]["resolution"] != [w, hpx]:
        raise ValueError("Only unchanged orthographic panels are comparable")
    ax, ay = p["pixel_aspect_xy"]
    dx = 1e6 * p["world_screen_width_mm"] / w
    dy = 1e6 * p["world_screen_height_mm"] / hpx
    if not all(math.isfinite(x) and x > 0 for x in (dx, dy, ax, ay)):
        raise ValueError("Invalid projection")
    if not math.isclose(ax, ay, rel_tol=1e-6) or not math.isclose(dx, dy, rel_tol=1e-5):
        raise ValueError("Use square displayed pixels with consistent two-axis calibration")
    rotation = data["camera"]["rotation_euler_rad"]
    scale = data["transform"]["volume_scale_xyz"]
    if (
        len(rotation) != 3
        or len(scale) != 3
        or not all(math.isfinite(x) for x in rotation + scale)
        or any(x == 0 for x in scale)
    ):
        raise ValueError("Invalid orientation or voxel transform")
    reflected = data["transform"]["reflect_z"]
    if type(reflected) is not bool or scale[0] < 0 or scale[1] < 0 or (scale[2] < 0) != reflected:
        raise ValueError("Unexpected native transform handedness")
    return {
        "image_sha256": h,
        "nm_per_pixel": dx,
        "size": [w, hpx],
        "rotation": rotation,
        "reflected": reflected,
        "native_spacing_nm_xyz": [abs(x) * 1e6 for x in scale],
    }


def compare(panels):
    if len(panels) < 2:
        raise ValueError("Supply at least two manifest/image pairs")
    rows = [check(*pair) for pair in panels]
    first = rows[0]
    for row in rows[1:]:
        if not math.isclose(row["nm_per_pixel"], first["nm_per_pixel"], rel_tol=1e-5):
            raise ValueError("Panel magnifications differ")
        if first["reflected"] != row["reflected"] or any(
            abs(math.remainder(a - b, math.tau)) > 1e-6
            for a, b in zip(row["rotation"], first["rotation"])
        ):
            raise ValueError("Camera orientation or Z reflection differs")
    return {
        "panels": rows,
        "same_camera_scale_and_view": True,
        "scope": "native exports only; preserve pixel scale in layout and independently verify specimen axes",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--panel", action="append", nargs=2, type=Path, required=True, metavar=("MANIFEST", "PNG")
    )
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    report = compare(args.panel)
    with args.out.open("x", encoding="utf-8") as f:
        json.dump(report, f, indent=2, allow_nan=False)
