"""A small project whose words are tone bursts, so plans and renders are exact and fast."""

from pathlib import Path

import numpy as np
import soundfile

from afk_editor import baca, brief
from afk_editor.alat import ffmpeg, write_json
from afk_editor.media import probe, sha256

ANSWERS = {
    "Jenis": "talking head",
    "Tujuan": "uji",
    "Platform": "Reels",
    "Rasio": "9:16",
    "Durasi": "1-60 detik",
    "Profil gaya": "tidak ada",
    "Nama dan jabatan": "tidak ada",
}


def say(text: str, start: float, each=0.3, gap=0.05) -> list[dict]:
    result = []
    for word in text.split():
        result.append({"kata": word, "mulai": round(start, 3), "selesai": round(start + each, 3)})
        start += each + gap
    return result


def write_brief(project: Path, **changes) -> None:
    lines = [f"- {key}: {value}" for key, value in (ANSWERS | changes).items()]
    target = brief.path_of(project)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("\n".join(lines) + "\n", encoding="utf-8")


def voiced_clip(path: Path, words: list[dict], seconds: float, size="640x360", fps=25) -> Path:
    rate = 48000
    sound = np.random.default_rng(1).normal(0, 0.0005, round(seconds * rate))
    for i, word in enumerate(words):
        a, b = round(word["mulai"] * rate), round(word["selesai"] * rate)
        t = np.arange(b - a) / rate
        sound[a:b] += 0.2 * np.sin(2 * np.pi * (180 + 40 * (i % 5)) * t) * np.hanning(b - a)
    wav = path.with_suffix(".wav")
    soundfile.write(wav, sound, rate)
    ffmpeg(
        ["-f", "lavfi", "-i", f"testsrc2=s={size}:r={fps}", "-i", wav, "-t", seconds]
        + ["-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac", path],
        "Fixture",
    )
    wav.unlink()
    return path


def make(project: Path, clips: dict[str, tuple[list[dict], float]], real=True) -> Path:
    """Inventory and transcripts for clips given as {name: (words, seconds)}."""
    project.mkdir(parents=True, exist_ok=True)
    index = {}
    for name, (words, seconds) in clips.items():
        info = {"durasi": seconds, "fps": 25, "ukuran": [640, 360], "hdr": None, "ada_suara": True}
        if real:
            voiced_clip(project / name, words, seconds)
            info = probe(project / name) | {"sha256": sha256(project / name)}
        ident = baca.clip_id(name)
        index[name] = {**info, "id": ident, "kata": len(words)}
        parts = [{"mulai": 0, "selesai": seconds, "kata": words}] if words else []
        write_json(
            project / "edit" / "transkrip" / f"{ident}.json",
            {"kunci": {"bahasa": "id"}, "bagian": parts, "bunyi_tanpa_kata": []},
        )
    write_json(project / "edit" / "inventaris.json", {"klip": index})
    write_brief(project)
    return project
