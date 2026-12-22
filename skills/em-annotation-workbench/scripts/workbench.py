"""Build isolated, offline 2D reader packets and collect validated decisions."""

import argparse
import base64
import hashlib
import io
import json
import math
import random
import secrets
from pathlib import Path

from PIL import Image, ImageDraw


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def save(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def checksum(data):
    return hashlib.sha256(data).hexdigest()


def field_png(path):
    with Image.open(path) as image:
        if (
            image.format not in ("PNG", "TIFF")
            or image.mode != "L"
            or getattr(image, "n_frames", 1) != 1
        ):
            raise ValueError("Supply a single-plane grayscale 8-bit PNG or TIFF")
        if image.getexif().get(274, 1) != 1:
            raise ValueError("Resolve image orientation before packaging")
        if image.width * image.height > 16_777_216 or min(image.size) < 2:
            raise ValueError("Use bounded, full-resolution fields")
        # Rebuild from pixels; never forward source metadata, palettes or names.
        clean = Image.frombytes("L", image.size, image.tobytes())
    stream = io.BytesIO()
    clean.save(stream, format="PNG")
    return list(clean.size), stream.getvalue(), checksum(clean.tobytes())


def packet(config, out):
    cfg = read(config)
    if cfg.get("pixels_reviewed") is not True or cfg.get("purpose") not in (
        "evaluation",
        "annotation",
    ):
        raise ValueError("Manually check burned-in identifiers and declare the purpose")
    readers = cfg["readers"]
    classes = cfg["classes"]
    if (
        type(readers) is not int
        or not 1 <= readers <= 8
        or type(classes) is not int
        or not 1 <= classes <= 8
    ):
        raise ValueError("Use 1-8 readers and 1-8 numeric classes")
    if not 1 <= len(cfg["fields"]) <= 256:
        raise ValueError("Split into batches of 1-256 fields")
    items, pixels, total = [], set(), 0
    for i, field in enumerate(cfg["fields"]):
        path = config.parent / field["image"]
        size, data, digest = field_png(path)
        key = (tuple(size), digest)
        if key in pixels:
            raise ValueError("Duplicate field pixels; review sampling")
        pixels.add(key)
        total += len(data)
        if total > 64 * 1024**2:
            raise ValueError("Split the packet; PNG payload exceeds 64 MiB")
        spacing = field["spacing_nm_yx"]
        if (
            not isinstance(spacing, list)
            or len(spacing) != 2
            or any(type(v) not in (float, int) or not math.isfinite(v) or v <= 0 for v in spacing)
        ):
            raise ValueError("Declare finite positive y,x spacing")
        items.append(
            {
                "index": i,
                "size": size,
                "png": base64.b64encode(data).decode("ascii"),
                "spacing": spacing,
                "digest": digest,
            }
        )
    template = (Path(__file__).resolve().parents[1] / "assets" / "reader.html").read_text(
        encoding="utf-8"
    )
    private = {
        "kind": "offline-fields-v1",
        "batch": secrets.token_hex(16),
        "classes": classes,
        "purpose": cfg["purpose"],
        "fields": cfg["fields"],
        "readers": {},
    }
    for key in ("source_sha256", "queue_sha256"):
        if key in cfg:
            private[key] = cfg[key]
    out.mkdir(parents=True, exist_ok=False)
    (out / "private").mkdir()
    (out / "packets").mkdir()
    for i in range(readers):
        reader = secrets.token_hex(12)
        random.SystemRandom().shuffle(items)
        lookup, task = {}, []
        for item in items:
            code = secrets.token_hex(12)
            lookup[code] = {k: item[k] for k in ("index", "size", "digest")}
            task.append(
                {"code": code, "png": item["png"], "spacing": item["spacing"], "size": item["size"]}
            )
        payload = {"kind": private["kind"], "reader": reader, "classes": classes, "fields": task}
        html = template.replace("__TASK_JSON__", json.dumps(payload, allow_nan=False))
        target = out / "packets" / f"reader-{i + 1}.html"
        target.write_text(html, encoding="utf-8")
        private["readers"][reader] = {
            "items": lookup,
            "packet_sha256": checksum(target.read_bytes()),
        }
    save(out / "private" / "key.json", private)


def validate_mark(mark, width, height, classes):
    if not isinstance(mark, dict) or set(mark) != {"kind", "label", "points"}:
        raise ValueError("Unexpected mark fields")
    if type(mark["label"]) is not int or not 1 <= mark["label"] <= classes:
        raise ValueError("Bad class")
    points = mark["points"]
    if not isinstance(points, list) or not 1 <= len(points) <= 4096:
        raise ValueError("Bad vertices")
    for point in points:
        if (
            not isinstance(point, list)
            or len(point) != 2
            or not all(type(v) is int and 0 <= v < n for v, n in zip(point, (width, height)))
        ):
            raise ValueError("Coordinates outside the native field")
    if mark["kind"] == "point" and len(points) == 1:
        return
    if mark["kind"] == "polygon" and len(points) >= 3:
        area2 = sum(x * v - u * y for (x, y), (u, v) in zip(points, points[1:] + points[:1]))
        if area2:
            return
    raise ValueError("Bad point or degenerate polygon")


def collect(key_path, returns, out):
    private = read(key_path)
    if private.get("kind") != "offline-fields-v1":
        raise ValueError("Unsupported key")
    seen, decoded = set(), []
    for path in returns:
        if path.stat().st_size > 32 * 1024**2:
            raise ValueError("Oversized return")
        doc = read(path)
        reader = doc["reader"]
        if (
            set(doc) != {"kind", "reader", "answers"}
            or doc["kind"] != private["kind"]
            or reader not in private["readers"]
            or reader in seen
        ):
            raise ValueError("Wrong batch, schema or duplicate reader")
        seen.add(reader)
        lookup = private["readers"][reader]["items"]
        answers = doc["answers"]
        if not isinstance(answers, list) or len(answers) != len(lookup):
            raise ValueError("Incomplete return")
        rows = {}
        for answer in answers:
            if set(answer) != {"code", "decision", "marks"} or answer["code"] not in lookup:
                raise ValueError("Unknown field")
            entry = lookup[answer["code"]]
            index = entry["index"]
            if index in rows:
                raise ValueError("Duplicate field")
            decision, marks = answer["decision"], answer["marks"]
            if decision not in ("present", "absent", "uncertain", "unusable"):
                raise ValueError("Each field needs an explicit decision")
            if (
                not isinstance(marks, list)
                or len(marks) > 10000
                or (decision in ("absent", "unusable") and marks)
            ):
                raise ValueError("Inconsistent marks")
            for mark in marks:
                validate_mark(mark, *entry["size"], private["classes"])
            rows[index] = {
                "index": index,
                "decision": decision,
                "marks": marks,
                "size": entry["size"],
                "pixel_sha256": entry["digest"],
            }
        decoded.append({"reader": reader, "answers": [rows[j] for j in sorted(rows)]})
    if seen != set(private["readers"]):
        raise ValueError("Missing reader return; do not convert missing to absent")
    result = {
        "kind": "offline-decisions-v1",
        "batch": private["batch"],
        "purpose": private["purpose"],
        "readers": decoded,
        "scientific_approval": "withheld",
    }
    out.mkdir(parents=True, exist_ok=False)
    save(out / "decisions.json", result)


def demo(out):
    out.mkdir(parents=True, exist_ok=False)
    for i in (1, 2, 3):
        img = Image.new("L", (320, 240), 38)
        draw = ImageDraw.Draw(img)
        draw.rectangle((24, 36, 102, 160), fill=96)
        draw.ellipse((70 + 24 * i, 60, 165 + 24 * i, 146), fill=188, outline=230, width=3)
        img.save(out / f"shape-{i}.png")
    cfg = Path(__file__).resolve().parents[1] / "assets" / "example.json"
    settings = read(cfg)
    settings["pixels_reviewed"] = True  # Only for the generated geometric shapes.
    save(out / "config.json", settings)
    packet(out / "config.json", out / "batch")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    jobs = parser.add_subparsers(dest="job", required=True)
    jobs.add_parser("demo").add_argument("out", type=Path)
    pack = jobs.add_parser("pack")
    pack.add_argument("config", type=Path)
    pack.add_argument("out", type=Path)
    check = jobs.add_parser("collect")
    check.add_argument("key", type=Path)
    check.add_argument("out", type=Path)
    check.add_argument("returns", type=Path, nargs="+")
    args = parser.parse_args()
    if args.job == "demo":
        demo(args.out)
    elif args.job == "pack":
        packet(args.config, args.out)
    else:
        collect(args.key, args.returns, args.out)
