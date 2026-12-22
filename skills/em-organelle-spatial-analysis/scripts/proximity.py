"""Calibrated directional proximity for one registered 2D field or 3D volume."""

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def load_array(path):
    if path.suffix.lower() == ".npy":
        return np.load(path, allow_pickle=False, mmap_mode="r")
    if path.suffix.lower() in (".tif", ".tiff"):
        import tifffile

        return tifffile.imread(path)
    raise ValueError("Use NPY or TIFF arrays in declared axis order")


def vector(values, dimension, positive=False):
    if (
        not isinstance(values, list)
        or len(values) != dimension
        or any(
            type(v) not in (int, float) or not math.isfinite(v) or (positive and v <= 0)
            for v in values
        )
    ):
        raise ValueError("Check physical dimensions, units and axis order")
    return np.array(values, dtype=float)


def ratio(n, d):
    return float(n / d) if d else None


def faces(labels, valid, spacing):
    """Count exposed axial faces and their physical weights at each inner site."""
    weight = np.zeros(labels.shape, dtype=np.float64)
    for ax, step in enumerate(spacing):
        face = math.prod(spacing) / step
        u = [slice(None)] * labels.ndim
        u[ax] = slice(1, None)
        v = [slice(None)] * labels.ndim
        v[ax] = slice(None, -1)
        u, v = tuple(u), tuple(v)
        changed = (labels[u] != labels[v]) & valid[u] & valid[v]
        for side in (u, v):
            weight[side] += face * (changed & (labels[side] > 0))
    return weight


def measure(src, dst, valid, cfg):
    dim = src.ndim
    if dim not in (2, 3) or cfg["axes"] != ("yx" if dim == 2 else "zyx"):
        raise ValueError("Declare yx or zyx in array order")
    if cfg.get("aligned") is not True:
        raise ValueError("Verify physical origins, spacing, axes and registration first")
    for a in (src, dst, valid):
        if a.shape != src.shape or a.dtype.kind not in "biu" or not a.size or a.min() < 0:
            raise ValueError("Aligned, nonempty, nonnegative integer arrays required")
    if valid.max() > 1 or not valid.any():
        raise ValueError("Supply a nonempty binary support mask")
    valid = valid.astype(bool)
    steps = vector(cfg["spacing_nm"], dim, True)
    origin = vector(cfg["origin_nm"], dim)
    cuts = cfg["thresholds_nm"]
    if (
        not isinstance(cuts, list)
        or not cuts
        or any(type(c) not in (float, int) or not math.isfinite(c) or c < 0 for c in cuts)
        or sorted(set(cuts)) != cuts
    ):
        raise ValueError("Thresholds must be finite, nonnegative and strictly increasing")
    semantic = cfg["source_kind"] == "semantic"
    if cfg["source_kind"] not in ("semantic", "instance") or (semantic and src.max() > 1):
        raise ValueError("Specify instance IDs or a binary semantic source")
    minimum = cfg.get("min_pixels", 1)
    if type(minimum) is not int or minimum < 1 or (semantic and minimum != 1):
        raise ValueError("Size filtering requires instance labels and a positive integer")
    target = (dst != 0) & valid
    overlap = (src != 0) & target
    if semantic and overlap.any():
        raise ValueError("Overlapping semantic masks require explicit reconciliation")
    inside = valid & (src > 0)
    bins = cfg.get("binning")
    if bins is not None:
        if bins["axis"] not in list(cfg["axes"]):
            raise ValueError("Unknown binning axis")
        ax = cfg["axes"].index(bins["axis"])
        width = vector([bins["width_nm"]], 1, True)[0]
        if width < steps[ax]:
            raise ValueError("Bin width is smaller than one sampling interval")
        plane_bins = np.floor((np.arange(src.shape[ax]) + 0.5) * steps[ax] / width).astype(int)
        bin_count = int(plane_bins[-1] + 1)
    voxel = float(math.prod(steps))
    unit = "um2" if dim == 2 else "um3"
    support = float(valid.sum() * voxel / 1000**dim)
    reasons = {}
    if semantic:
        labels = inside.astype(np.int32)
        ids = np.array([], dtype=int)
        counts = np.array([], dtype=int)
    else:
        raw, sizes = np.unique(src[inside], return_counts=True)
        guard = valid & ~ndi.binary_erosion(valid, border_value=0)
        clipped = np.union1d(np.unique(src[guard]), np.unique(src[~valid]))
        checks = {
            "edge_or_invalid": np.isin(raw, clipped),
            "small": sizes < minimum,
            "overlap": np.isin(raw, np.unique(src[overlap])),
        }
        excluded = np.logical_or.reduce(list(checks.values()))
        reasons = {k: int(v.sum()) for k, v in checks.items()}
        reasons.update(total=len(raw), excluded_union=int(excluded.sum()))
        ids, counts = raw[~excluded], sizes[~excluded]
        labels = np.zeros(src.shape, dtype=np.int64)
        eligible = inside & np.isin(src, ids)
        labels[eligible] = np.searchsorted(ids, src[eligible]) + 1
    weight = faces(labels, valid, steps)
    edge = weight > 0
    site_ids = labels[edge] - 1
    weights = weight[edge]
    dist = (
        ndi.distance_transform_edt(~target, sampling=steps)[edge]
        if target.any()
        else np.full(len(weights), np.inf)
    )
    n = len(ids)
    minima = np.full(n, np.inf)
    if not semantic:
        np.minimum.at(minima, site_ids, dist)
    report = {
        "axes": cfg["axes"],
        "shape": list(src.shape),
        "spacing_nm": steps.tolist(),
        "origin_nm": origin.tolist(),
        "source_kind": cfg["source_kind"],
        "support_" + unit: support,
        "min_pixels": minimum,
        "valid_sites": int(valid.sum()),
        "target_sites": int(target.sum()),
        "eligible_objects": None if semantic else n,
        "exclusions": reasons,
        "observed_source_fraction": ratio(inside.sum(), valid.sum()),
        "eligible_source_fraction": ratio(np.count_nonzero(labels), valid.sum()),
        "boundary_sites": len(weights),
        "boundary_unit": "nm" if dim == 2 else "nm2",
        "exposed_measure": float(weights.sum()),
        "thresholds": [],
        "distance": "source boundary site center to nearest valid target site center",
        "scope": "within support only; descriptive proximity, not physical contact",
    }
    for cutoff in cuts:
        hit = dist <= cutoff
        near = int((minima <= cutoff).sum()) if not semantic else None
        report["thresholds"].append(
            {
                "nm": cutoff,
                "near_objects": near,
                "object_fraction": ratio(near, n) if not semantic else None,
                "near_objects_per_" + unit: ratio(near, support) if not semantic else None,
                "near_boundary_sites": int(hit.sum()),
                "boundary_site_fraction": ratio(hit.sum(), len(hit)),
                "near_exposed_measure": float(weights[hit].sum()),
                "weighted_boundary_fraction": ratio(weights[hit].sum(), weights.sum()),
            }
        )
    rows = []
    if n:
        centres = np.asarray(ndi.center_of_mass(labels > 0, labels, np.arange(1, n + 1)))
        centres = (centres + 0.5) * steps
        for index, object_id in enumerate(ids):
            rows.append(
                {
                    "id": int(object_id),
                    "sites": int(counts[index]),
                    "size_" + unit: float(counts[index] * voxel / 1000**dim),
                    "nearest_nm": float(minima[index]) if np.isfinite(minima[index]) else None,
                    **{a + "_nm": float(v) for a, v in zip(cfg["axes"], centres[index] + origin)},
                }
            )
    if bins is not None:
        other = tuple(i for i in range(dim) if i != ax)

        def per_bin(a):
            return np.bincount(plane_bins, weights=a.sum(axis=other), minlength=bin_count)

        valid_n, src_n = per_bin(valid), per_bin(labels > 0)
        assigns = np.floor(centres[:, ax] / width).astype(int) if n else np.array([], dtype=int)
        report["bin_axis"] = bins["axis"]
        report["bins"] = []
        for i in range(bin_count):
            mask = assigns == i
            volume = float(valid_n[i] * voxel / 1000**dim)
            report["bins"].append(
                {
                    "start_nm": float(origin[ax] + i * width),
                    "end_nm_exclusive": float(
                        origin[ax] + min((i + 1) * width, src.shape[ax] * steps[ax])
                    ),
                    "support_" + unit: volume,
                    "eligible_source_fraction": ratio(src_n[i], valid_n[i]),
                    "centroid_count": None if semantic else int(mask.sum()),
                    "objects_per_" + unit: None if semantic else ratio(mask.sum(), volume),
                    "median_size_" + unit: float(np.median(counts[mask]) * voxel / 1000**dim)
                    if mask.any()
                    else None,
                    "near_counts": None
                    if semantic
                    else [int((minima[mask] <= c).sum()) for c in cuts],
                }
            )
    return report, rows


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def analyze(config, output):
    cfg = json.loads(config.read_text(encoding="utf-8"))
    paths = {k: config.parent / cfg[k] for k in ("source", "target", "valid")}
    before = {k: digest(v) for k, v in paths.items()}
    report, rows = measure(*(load_array(p) for p in paths.values()), cfg)
    if before != {k: digest(v) for k, v in paths.items()}:
        raise ValueError("Inputs changed during measurement")
    report["input_sha256"] = before
    output.mkdir(parents=True, exist_ok=False)
    if rows:
        with (output / "objects.csv").open("x", encoding="utf-8", newline="") as f:
            table = csv.DictWriter(f, fieldnames=list(rows[0]))
            table.writeheader()
            table.writerows(rows)
    write_json(output / "summary.json", report)


def demo(output):
    output.mkdir(parents=True, exist_ok=False)
    source = np.zeros((16, 24), dtype=np.uint16)
    target = np.zeros_like(source)
    source[4:7, 3:6], source[8:12, 15:17] = 1, 2
    source[0:3, 10:13] = 3
    target[4:6, 7], target[9:11, 21] = 1, 1
    for name, image in [("source", source), ("target", target), ("valid", np.ones_like(source))]:
        np.save(output / name, image)
    example = Path(__file__).resolve().parents[1] / "assets" / "example.json"
    settings = json.loads(example.read_text(encoding="utf-8"))
    settings["aligned"] = True  # All three demo arrays are generated on the same grid.
    write_json(output / "config.json", settings)
    analyze(output / "config.json", output / "result")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("demo").add_argument("output", type=Path)
    run = commands.add_parser("analyze")
    run.add_argument("config", type=Path)
    run.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.action == "demo":
        demo(args.output)
    else:
        analyze(args.config, args.output)
