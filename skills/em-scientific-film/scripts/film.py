"""Turn approved stills and constant-rate MP4 clips into a reviewable EM edit."""

import argparse
import hashlib
import json
import math
import subprocess
import wave
from pathlib import Path

import imageio_ffmpeg as ff
from PIL import Image, ImageDraw, ImageOps


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def save(path, value):
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def local(parent, name):
    path = Path(name)
    if (
        not name
        or path.is_absolute()
        or path.drive
        or path.anchor
        or ".." in path.parts
        or ":" in name
    ):
        raise ValueError("Use local relative input files below the plan directory")
    path = (parent / path).resolve(strict=True)
    if not path.is_relative_to(parent.resolve()) or not path.is_file():
        raise ValueError("Input outside the plan directory")
    return path


def timestamp(frame, fps):
    value = round(frame * 1000 / fps)
    minutes, rem = divmod(value, 60000)
    return f"{minutes // 60:02}:{minutes % 60:02}:{rem // 1000:02},{rem % 1000:03}"


def audit(config):
    plan = read(config)
    size, fps = plan["size"], plan["fps"]
    if (
        len(size) != 2
        or any(type(d) is not int or d % 2 or not 64 <= d <= 8192 for d in size)
        or type(fps) is not int
        or not 1 <= fps <= 120
        or not 1 <= len(plan["shots"]) <= 256
    ):
        raise ValueError("Check even output dimensions, integer fps and shot list")
    checks = {"plan_sha256": digest(config), "shots": [], "audio": {}, "size": size, "fps": fps}
    start = 0
    for shot in plan["shots"]:
        path = local(config.parent, shot["path"])
        count, first = shot["frames"], shot.get("first", 0)
        if (
            type(count) is not int
            or count < 1
            or type(first) is not int
            or first < 0
            or shot["kind"] not in ("raw", "overlay", "render", "diagram", "synthetic")
        ):
            raise ValueError("Invalid shot length, source frame or evidence kind")
        if path.suffix.lower() not in (".png", ".mp4") or (path.suffix.lower() == ".png" and first):
            raise ValueError("Use PNG stills or MP4 clips, zero-based first frame for clips only")
        caption = shot.get("caption", "")
        if not isinstance(caption, str) or any(c in caption for c in ("\n", "\r", "\0", "-->")):
            raise ValueError("Use one plain text caption per shot")
        checks["shots"].append(
            {
                "kind": shot["kind"],
                "input_sha256": digest(path),
                "first_source_frame": first,
                "start": start,
                "stop": start + count,
            }
        )
        start += count
    checks["frames"] = start
    for key in ("narration", "music"):
        if key not in plan:
            continue
        path = local(config.parent, plan[key])
        with wave.open(str(path), "rb") as audio:
            seconds = audio.getnframes() / audio.getframerate()
            if audio.getnchannels() not in (1, 2) or abs(seconds - start / fps) > 1 / fps:
                raise ValueError("Provide a mono/stereo PCM WAV pre-timed to the cut")
        checks["audio"][key] = digest(path)
    return plan, checks


def frames(config, shot, fps, size):
    path = local(config.parent, shot["path"])
    count = shot["frames"]

    def fit(img):
        if img.size == tuple(size):
            return img
        return ImageOps.pad(img, tuple(size), method=Image.Resampling.LANCZOS, color="black")

    if path.suffix.lower() == ".png":
        with Image.open(path) as data:
            if (
                data.format != "PNG"
                or getattr(data, "n_frames", 1) != 1
                or data.mode not in ("RGB", "L")
            ):
                raise ValueError("Supply an opaque single-frame grayscale or RGB display PNG")
            img = fit(data.convert("RGB"))
        for _ in range(count):
            yield img
        return
    stream = ff.read_frames(
        str(path),
        input_params=["-protocol_whitelist", "file", "-f", "mov"],
        output_params=["-fps_mode", "passthrough"],
    )
    try:
        meta = next(stream)
        if not math.isclose(meta["fps"], fps, abs_tol=0.001):
            raise ValueError("Normalize clip frame rate explicitly before editing")
        for i in range(shot.get("first", 0) + count):
            buf = next(stream, None)
            if buf is None:
                raise ValueError("Shot exceeds available clip frames")
            if i >= shot.get("first", 0):
                yield fit(Image.frombytes("RGB", meta["size"], buf))
    finally:
        stream.close()


def storyboard(config, out):
    plan, checks = audit(config)
    out.mkdir(parents=True, exist_ok=False)
    fps = plan["fps"]
    checks["boards"] = []
    subtitles = []
    for i, shot in enumerate(plan["shots"]):
        row = checks["shots"][i]
        count = shot["frames"]
        sample = [0, count // 2, count - 1]
        board = Image.new("RGB", (1080, 250), "#10181e")
        draw = ImageDraw.Draw(board)
        draw.text(
            (12, 7),
            f"{i + 1:02}   {shot['kind'].upper()}   {timestamp(row['start'], fps)}   "
            f"to   {timestamp(row['stop'], fps)}   |   first / middle / last",
            fill="white",
        )
        for j, frame in enumerate(frames(config, shot, fps, plan["size"])):
            if j in sample:
                for k, selected in enumerate(sample):
                    if selected == j:
                        board.paste(
                            ImageOps.pad(frame, (352, 198), color="black"), (4 + 360 * k, 33)
                        )
        target = out / f"shot-{i + 1:03}.png"
        board.save(target)
        checks["boards"].append(digest(target))
        if shot.get("caption"):
            subtitles.append(
                f"{len(subtitles) + 1}\n{timestamp(row['start'], fps)} --> "
                f"{timestamp(row['stop'], fps)}\n{shot['caption']}\n"
            )
    sub = out / "captions.srt"
    sub.write_text("\n".join(subtitles), encoding="utf-8")
    checks["srt"] = digest(sub)
    save(out / "timeline.json", checks)


def render(config, boards, out):
    plan, checks = audit(config)
    sub = boards / "captions.srt"
    checks["srt"] = digest(sub)
    checks["boards"] = [digest(boards / f"shot-{i + 1:03}.png") for i in range(len(plan["shots"]))]
    if checks != read(boards / "timeline.json"):
        raise ValueError("Inputs, storyboard or captions changed; review a new storyboard")
    out.mkdir(parents=True, exist_ok=False)
    w, h = plan["size"]
    fps = plan["fps"]
    video = out / "film.mp4"
    cmd = [
        ff.get_ffmpeg_exe(),
        "-hide_banner",
        "-loglevel",
        "error",
        "-n",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{w}x{h}",
        "-r",
        str(fps),
        "-i",
        "pipe:0",
    ]
    for role in checks["audio"]:
        cmd += [
            "-protocol_whitelist",
            "file",
            "-f",
            "wav",
            "-i",
            str(local(config.parent, plan[role])),
        ]
    cmd += [
        "-map",
        "0:v:0",
        "-c:v",
        "libx264",
        "-crf",
        "16",
        "-pix_fmt",
        "yuv420p",
        "-map_metadata",
        "-1",
        "-map_chapters",
        "-1",
        "-movflags",
        "+faststart",
    ]
    if len(checks["audio"]) == 2:
        cmd += [
            "-filter_complex",
            (
                "[1:a]volume=0.8[v];[2:a]volume=0.16[m];"
                "[v][m]amix=inputs=2:duration=longest:normalize=0[mix]"
            ),
            "-map",
            "[mix]",
        ]
    elif checks["audio"]:
        cmd += ["-map", "1:a:0"]
    if checks["audio"]:
        cmd += ["-c:a", "aac", "-b:a", "192k", "-t", str(checks["frames"] / fps)]
    with subprocess.Popen(cmd + [str(video)], stdin=subprocess.PIPE) as encoder:
        with encoder.stdin as pipe:
            for shot in plan["shots"]:
                for image in frames(config, shot, fps, plan["size"]):
                    pipe.write(image.tobytes())
        if encoder.wait():
            raise RuntimeError("Encoding failed; do not distribute partial output")
    if audit(config)[1] != {k: v for k, v in checks.items() if k not in ("srt", "boards")}:
        raise ValueError("Inputs changed during encoding")
    stream = ff.read_frames(str(video))
    try:
        meta = next(stream)
        decoded = sum(1 for _ in stream)
    finally:
        stream.close()
    if (
        tuple(meta["size"]) != (w, h)
        or not math.isclose(meta["fps"], fps, abs_tol=0.001)
        or decoded != checks["frames"]
        or bool(meta.get("audio_codec")) != bool(checks["audio"])
    ):
        raise RuntimeError("Decoded geometry, timing, count or audio mismatch")
    if checks["audio"]:
        subprocess.run(
            [
                ff.get_ffmpeg_exe(),
                "-v",
                "error",
                "-xerror",
                "-i",
                str(video),
                "-map",
                "0:a:0",
                "-f",
                "null",
                "-",
            ],
            check=True,
        )
    captions = sub.read_bytes()
    if hashlib.sha256(captions).hexdigest() != checks["srt"] or checks != read(
        boards / "timeline.json"
    ):
        raise ValueError("Captions or timeline changed during encoding")
    if captions:
        (out / "film.srt").write_bytes(captions)
    save(
        out / "verification.json",
        {
            **checks,
            "decoded": decoded,
            "duration_seconds": decoded / fps,
            "sha256": digest(video),
            "human_review": "required",
        },
    )


def demo(out):
    out.mkdir(parents=True, exist_ok=False)
    for i, color in enumerate(["#c4cbd0", "#5fd6b8"]):
        img = Image.new("RGB", (640, 360), "#132635")
        draw = ImageDraw.Draw(img)
        draw.text((28, 20), "SYNTHETIC / DISPLAY TEST", fill="white")
        for n in range(4):
            x = 74 + n * 122
            draw.ellipse((x, 120, x + 94, 210), outline=color, width=4, fill=color if i else None)
        img.save(out / f"shape-{i}.png")
    cfg = Path(__file__).resolve().parents[1] / "assets" / "example.json"
    (out / "plan.json").write_bytes(cfg.read_bytes())
    storyboard(out / "plan.json", out / "storyboard")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    actions.add_parser("demo").add_argument("out", type=Path)
    for name in ("storyboard", "render"):
        command = actions.add_parser(name)
        command.add_argument("config", type=Path)
        if name == "render":
            command.add_argument("boards", type=Path)
        command.add_argument("out", type=Path)
    args = parser.parse_args()
    if args.action == "demo":
        demo(args.out)
    elif args.action == "storyboard":
        storyboard(args.config, args.out)
    else:
        render(args.config, args.boards, args.out)
