"""Make a thin left-to-right reveal from co-registered raw and label planes."""

import argparse
import hashlib
import json
import math
from itertools import pairwise
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageSequence


def colorize(ids, rgb):
    if rgb is not None:
        if len(rgb) != 3 or not all(type(v) is int and 0 <= v <= 255 for v in rgb):
            raise ValueError("Use a three-component byte color")
        return np.array(rgb, dtype=float)
    # Color is a display aid only. Keep IDs exact, including uint64 values.
    unique, inv = np.unique(ids, return_inverse=True)
    colors = [
        [50 + v % 206 for v in hashlib.sha256(str(int(i)).encode()).digest()[:3]] for i in unique
    ]
    return np.array(colors)[inv.reshape(ids.shape)]


def reveal(a, b, x, line):
    if x <= 0:
        return a.copy()
    if x >= a.width:
        return b.copy()
    dst = a.copy()
    dst.paste(b.crop((0, 0, x, a.height)), (0, 0))
    start = x - line // 2
    ImageDraw.Draw(dst).rectangle((start, 0, start + line - 1, a.height - 1), fill="black")
    return dst


def run(config, output):
    cfg = json.loads(config.read_text(encoding="utf-8"))
    if cfg.get("aligned_yx") is not True:
        raise ValueError("Verify ROI, plane, origin, spacing and orientation first")
    spacing = cfg["spacing_nm_yx"]
    if len(spacing) != 2 or any(
        type(v) not in (int, float) or not math.isfinite(v) or v <= 0 for v in spacing
    ):
        raise ValueError("Invalid spacing")
    if spacing[0] != spacing[1]:
        raise ValueError("Export to an aligned square-pixel display grid first")
    hashes = []

    def load(key):
        path = config.parent / key
        hashes.append(hashlib.sha256(path.read_bytes()).hexdigest())
        arr = np.load(path, allow_pickle=False)
        if arr.ndim != 2 or not arr.size or arr.dtype.kind not in "biu" or arr.min() < 0:
            raise ValueError("Need a nonempty unsigned-valued YX plane")
        return arr

    raw = load(cfg["raw"])
    if raw.dtype != np.uint8:
        raise ValueError("Supply a documented 8-bit grayscale display plane")
    base = np.repeat(raw[..., None], 3, axis=2)
    frames = []
    steps = cfg.get("steps", 20)
    line = cfg.get("line_px", 3)
    stages = cfg["stages"]
    if (
        type(steps) is not int
        or not 2 <= steps <= min(raw.shape[1], 100)
        or type(line) is not int
        or not 1 <= line <= raw.shape[1] // 4
        or not 2 <= len(stages) <= 5
    ):
        raise ValueError("Check stage count, steps and line width")
    if raw.size * (steps * (len(stages) - 1) + 1) > 100_000_000:
        raise ValueError("Use a smaller field or fewer steps")
    types = []
    for stage in stages:
        view = base.copy()
        kind = stage["kind"]
        types.append(kind)
        if kind not in ("raw", "semantic", "instance"):
            raise ValueError("Declare raw, semantic or instance stages")
        if kind != "raw":
            a = load(stage["labels"])
            if a.shape != raw.shape:
                raise ValueError("Grid mismatch")
            rgb = stage["rgb"] if kind == "semantic" else None
            if kind == "semantic" and (a.max() > 1 or rgb is None):
                raise ValueError("Use a binary mask and an explicit color")
            alpha = stage.get("opacity", 0.6)
            if type(alpha) not in (float, int) or not 0 < alpha <= 1:
                raise ValueError("Bad opacity")
            colors = colorize(a, rgb)
            view[a > 0] = np.rint(
                (1 - alpha) * base[a > 0] + alpha * (colors if rgb else colors[a > 0])
            )
        if frames and np.array_equal(np.asarray(frames[-1]), view):
            raise ValueError("Identical consecutive stages; check masks and display values")
        frames.append(Image.fromarray(view))
    bar = cfg["scale_bar_nm"] / spacing[1]
    if not 8 <= bar <= raw.shape[1] * 0.45 or raw.shape[0] < 64 or raw.shape[1] < 96:
        raise ValueError("Use a resolvable scale bar and a sufficiently large field")

    def calibrated(image):
        draw = ImageDraw.Draw(image)
        y = image.height - 10
        draw.rectangle((6, y - 16, 12 + max(round(bar), 68), y + 4), "black")
        draw.text((9, y - 16), f"{cfg['scale_bar_nm']:g} nm", fill="white")
        draw.rectangle((10, y, 9 + round(bar), y + 1), "white")
        return image

    sequence = [calibrated(frames[0].copy())]
    durations = [700]
    for a, b in pairwise(frames):
        for j in range(1, steps + 1):
            sequence.append(calibrated(reveal(a, b, round(a.width * j / steps), line)))
            durations.append(700 if j == steps else 60)
    output.mkdir(parents=True, exist_ok=False)
    gif = output / "reveal.gif"
    sequence[0].save(
        gif,
        save_all=True,
        append_images=sequence[1:],
        duration=durations,
        loop=0,
        optimize=False,
        disposal=1,
    )
    with Image.open(gif) as f:
        times = [frame.info["duration"] for frame in ImageSequence.Iterator(f)]
        if f.size != frames[0].size or sum(times) != sum(durations):
            raise RuntimeError("Decode mismatch")
    if len(times) < 2:
        raise ValueError("No visible change; check stage masks")
    for i, frame in enumerate(frames):
        calibrated(frame).save(output / f"stage-{i}.png")
    report = {
        "config_sha256": hashlib.sha256(config.read_bytes()).hexdigest(),
        "input_sha256": hashes,
        "stages": types,
        "spacing_nm_yx": spacing,
        "scale_bar_nm": cfg["scale_bar_nm"],
        "scale_bar_pixels": round(bar),
        "line_px": line,
        "decoded_frames": len(times),
        "duration_ms": sum(times),
        "sha256": hashlib.sha256(gif.read_bytes()).hexdigest(),
    }
    (output / "reveal.json").write_text(json.dumps(report, indent=2), encoding="utf-8")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("config", type=Path)
    cli.add_argument("output", type=Path)
    run(**vars(cli.parse_args()))
