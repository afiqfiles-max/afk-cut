"""Reading media: probe, frames, audio samples. Nothing here writes to a source file."""

import hashlib
import json
import math
import subprocess
from collections.abc import Iterator
from fractions import Fraction
from pathlib import Path

import numpy as np

from . import ambang
from .alat import Gagal, run

VIDEO_SUFFIXES = {
    ".mp4", ".mov", ".mkv", ".mxf", ".avi", ".mts", ".m2ts", ".webm", ".m4v", ".3gp",
}  # fmt: skip
HDR_TRANSFERS = {"smpte2084": "HDR PQ", "arib-std-b67": "HDR HLG"}
AUDIO_RATE = 16000
# Quarter turns for footage saved lying down, by the name the user gives the direction.
TURNS = {
    "kanan": ["transpose=clock"],
    "kiri": ["transpose=cclock"],
    "balik": ["hflip", "vflip"],
    "tidak": [],
}


def clock(seconds: float) -> str:
    """12.48 -> 0:12.48, the form the user reads and types."""
    minutes, rest = divmod(max(seconds, 0), 60)
    return f"{int(minutes)}:{rest:05.2f}"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(1 << 20):
            digest.update(chunk)
    return digest.hexdigest()


def probe(path: Path) -> dict:
    done = run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", path])
    if done.returncode != 0:
        reason = (done.stderr.strip().splitlines() or ["tanpa keterangan"])[-1]
        raise Gagal(
            f"{path.name} tidak bisa dibaca ({reason.replace(str(path), path.name)}). "
            "Salin ulang dari kartu memori, lalu jalankan lagi."
        )
    data = json.loads(done.stdout)
    streams = data.get("streams", [])
    video = next(
        (s for s in streams if s["codec_type"] == "video" and s.get("avg_frame_rate") != "0/0"),
        None,
    )
    if video is None:
        raise Gagal(f"{path.name} tidak punya gambar.")
    total = float(data["format"].get("duration") or 0)
    # The picture sets the usable length; sound can run on after the last frame.
    duration = float(video.get("duration") or total)
    if duration <= 0:
        raise Gagal(f"{path.name} berdurasi nol. Salin ulang dari kartu memori.")
    nominal = Fraction(video["r_frame_rate"])
    average = Fraction(video["avg_frame_rate"])
    rotation = next(
        (int(s["rotation"]) for s in video.get("side_data_list", []) if "rotation" in s), 0
    )
    width, height = video["width"], video["height"]
    wide, tall = map(int, video.get("sample_aspect_ratio", "1:1").split(":"))
    # Some cameras store 1440x1080 that is meant to be shown as 1920x1080.
    stretched = wide > 0 and tall > 0 and wide != tall
    if stretched:
        width = round(width * wide / tall / 2) * 2
    if rotation % 180:
        width, height = height, width
    return {
        "durasi": round(duration, 3),
        "suara_lebih": round(max(total - duration, 0), 3),
        "fps": round(float(average or nominal), 3),
        "fps_berubah": abs(float(nominal) - float(average)) > ambang.VFR_TOLERANCE * float(nominal),
        "ukuran": [width, height],
        "orientasi": orientation(width, height),
        "lonjong": stretched,
        "hdr": HDR_TRANSFERS.get(video.get("color_transfer", "")),
        "ada_suara": any(s["codec_type"] == "audio" for s in streams),
    }


def orientation(width: int, height: int) -> str:
    return "tegak" if height > width else "datar" if width > height else "kotak"


def turned(info: dict, turn: str | None) -> dict:
    """The clip as it is seen after the turn the user or the agent asked for."""
    if not TURNS.get(turn or "tidak"):
        return info
    width, height = info["ukuran"] if turn == "balik" else info["ukuran"][::-1]
    shape = {"ukuran": [width, height], "orientasi": orientation(width, height)}
    return {**info, **shape, "putar": turn}


def upright(clip: dict) -> list[str]:
    """Filters that turn a clip and make its pixels square; nothing for normal footage."""
    chain = list(TURNS[clip.get("putar") or "tidak"])
    if clip.get("lonjong"):
        width, height = clip["ukuran"]
        chain += [f"scale={width}:{height}:flags=lanczos", "setsar=1"]
    return chain


def standing(clip: dict) -> dict:
    """The same as part of a description. Left out for normal footage, so its cache stays valid."""
    chain = upright(clip)
    return {"tegak": chain} if chain else {}


def to_rec709(hdr: str | None) -> list[str]:
    """Filters that bring HDR down to Rec.709 (EC-03); nothing for normal footage."""
    if not hdr:
        return []
    return [
        # Some cameras tag only the transfer, so the BT.2020 input is stated outright.
        "setparams=color_primaries=bt2020:colorspace=bt2020nc",
        "zscale=t=linear:npl=100",
        "format=gbrpf32le",
        "zscale=p=bt709",
        "tonemap=hable:desat=0",
        "zscale=t=bt709:m=bt709:r=tv",
    ]


def frames(path: Path, fps: float | None, width: int, height: int) -> Iterator[np.ndarray]:
    """Decode to RGB frames through a pipe, so non-Latin paths work on Windows."""
    filters = ([f"fps={fps}"] if fps else []) + [f"scale={width}:{height}"]
    listed = ["-f", "concat", "-safe", "0"] if path.suffix == ".ffconcat" else []
    command = ["ffmpeg", "-v", "error", "-nostdin", *listed, "-i", str(path), "-an", "-vf"]
    command += [",".join(filters), "-fps_mode", "passthrough"]
    command += ["-pix_fmt", "rgb24", "-f", "rawvideo", "-"]
    size = width * height * 3
    with subprocess.Popen(command, stdout=subprocess.PIPE, stdin=subprocess.DEVNULL) as process:
        while len(data := process.stdout.read(size)) == size:
            yield np.frombuffer(data, np.uint8).reshape(height, width, 3)


def frame_at(path: Path, seconds: float, width: int, height: int) -> np.ndarray:
    command = ["ffmpeg", "-v", "error", "-nostdin", "-ss", f"{max(seconds, 0):.3f}", "-i"]
    command += [str(path), "-frames:v", "1", "-vf", f"scale={width}:{height}"]
    command += ["-pix_fmt", "rgb24", "-f", "rawvideo", "-"]
    data = subprocess.run(command, capture_output=True, stdin=subprocess.DEVNULL).stdout
    if len(data) != width * height * 3:
        raise Gagal(f"Frame {clock(seconds)} dari {path.name} tidak bisa diambil.")
    return np.frombuffer(data, np.uint8).reshape(height, width, 3)


def fit(size: list[int], width: int, height: int) -> tuple[int, int]:
    """Largest even size with the clip's own shape inside a box."""
    scale = min(width / size[0], height / size[1])
    return max(2, int(size[0] * scale) // 2 * 2), max(2, int(size[1] * scale) // 2 * 2)


def audio(path: Path, rate: int = AUDIO_RATE) -> np.ndarray:
    """Mono float samples of any audio or video file."""
    command = ["ffmpeg", "-v", "error", "-nostdin", "-i", str(path), "-vn", "-ac", "1"]
    command += ["-af", "aresample=async=1:first_pts=0", "-ar", str(rate), "-f", "f32le", "-"]
    done = subprocess.run(command, capture_output=True, stdin=subprocess.DEVNULL)
    if done.returncode != 0:
        raise Gagal(f"Suara {path.name} tidak bisa dibaca: {done.stderr.decode(errors='replace')}")
    return np.frombuffer(done.stdout, np.float32)


def decibels(samples: np.ndarray, rate: int = AUDIO_RATE, step: float = 0.02) -> np.ndarray:
    """RMS level per step, in dBFS."""
    size = int(rate * step)
    count = len(samples) // size
    if count == 0:
        return np.array([-120.0])
    blocks = samples[: count * size].reshape(count, size).astype(np.float64)
    return 20 * np.log10(np.maximum(np.sqrt((blocks**2).mean(axis=1)), 1e-6))


def seconds_grid(duration: float, step: float) -> list[float]:
    """Sample moments centred in each step, at least one."""
    count = max(1, math.floor(duration / step))
    return [round((i + 0.5) * duration / count, 2) for i in range(count)]
