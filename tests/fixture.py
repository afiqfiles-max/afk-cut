"""Synthetic footage made with FFmpeg while the tests run."""

from pathlib import Path

from afk_editor.alat import ffmpeg


def clip(path: Path, seconds=3, size="640x360", fps=25, color=None, sound=True, extra=()):
    path.parent.mkdir(parents=True, exist_ok=True)
    picture = f"color=c={color}:s={size}:r={fps}" if color else f"testsrc2=s={size}:r={fps}"
    args = ["-f", "lavfi", "-i", picture]
    if sound:
        args += ["-f", "lavfi", "-i", "sine=f=440:r=48000"]
    args += ["-t", seconds, "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p"]
    ffmpeg([*args, *extra, path], "Fixture")
    return path


def variable_rate(path: Path):
    """Drops frames unevenly, like a phone in low light."""
    ffmpeg(
        ["-f", "lavfi", "-i", "testsrc2=s=640x360:r=30", "-f", "lavfi", "-i", "sine=f=440"]
        + ["-t", 4, "-vf", "select='if(lt(t,2),1,not(mod(n,3)))'", "-fps_mode", "vfr"]
        + ["-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", path],
        "Fixture",
    )
    return path


def mixed_folder(folder: Path) -> Path:
    clip(folder / "datar 1.mp4")
    clip(folder / "tegak.mp4", size="360x640", fps=30)
    clip(folder / "bisu.mp4", sound=False, fps=50, seconds=2)
    clip(folder / "日本 klip.mov", seconds=2, size="480x480")
    variable_rate(folder / "hp.mp4")
    (folder / "rusak.mp4").write_bytes(b"bukan video" * 200)
    return folder


def shots(path: Path, lengths: list[float], fps=25, size="640x360"):
    """Moving shots of known length joined by hard cuts; returns the cut frames."""
    looks = ["testsrc2", "mandelbrot", "smptebars", "rgbtestsrc", "testsrc", "yuvtestsrc"]
    inputs, chains = [], []
    for i, length in enumerate(lengths):
        look = looks[i % len(looks)]
        inputs += ["-f", "lavfi", "-t", length, "-i", f"{look}=s={size}:r={fps}"]
        chains.append(f"[{i}:v]hue=h={i * 47 % 360},format=yuv420p,setsar=1[v{i}]")
    joined = "".join(f"[v{i}]" for i in range(len(lengths)))
    graph = ";".join(chains) + f";{joined}concat=n={len(lengths)}:v=1[v]"
    ffmpeg(
        [*inputs, "-filter_complex", graph, "-map", "[v]", "-c:v", "libx264"]
        + ["-preset", "ultrafast", path],
        "Fixture",
    )
    frames, total = [], 0
    for length in lengths[:-1]:
        total += round(length * fps)
        frames.append(total)
    return frames


def photo(path: Path, seed=3, size=(1280, 720)):
    """A still with texture at every scale, so zooms can be tracked."""
    import cv2
    import numpy as np

    rng = np.random.default_rng(seed)
    image = np.zeros((size[1], size[0], 3), np.float32)
    for cells in (6, 24, 90):
        noise = rng.random((cells, cells * 16 // 9, 3), np.float32)
        image += cv2.resize(noise, size, interpolation=cv2.INTER_CUBIC) * 80
    path.write_bytes(cv2.imencode(".png", image.clip(0, 255).astype("uint8"))[1].tobytes())
    return path


def moving_crops(path: Path, boxes, fps=25, size=(640, 360), tint=None):
    """A video whose every frame is a crop of one photo, at the given (x, y) corners.

    `tint(frame)` gives (r, g, b) factors, so shots can differ in colour.
    """
    import subprocess

    from PIL import Image

    image = Image.open(photo(path.with_suffix(".png")))
    command = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24"]
    command += ["-s", f"{size[0]}x{size[1]}", "-r", str(fps), "-i", "-", "-c:v", "libx264"]
    command += ["-preset", "ultrafast", "-crf", "18", "-pix_fmt", "yuv420p", str(path)]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as process:
        for number, (x, y) in enumerate(boxes):
            crop = image.crop((x, y, x + size[0], y + size[1]))
            if tint:
                parts = zip(crop.split(), tint(number), strict=True)
                crop = Image.merge("RGB", [c.point(lambda v, f=f: v * f) for c, f in parts])
            process.stdin.write(crop.tobytes())
    return path
