"""The sound of a finished cut: joins, levels, ducking and loudness."""

import subprocess
from pathlib import Path

import numpy as np
import soundfile

from . import ambang, bunyi, edl, media
from .alat import Gagal, ffmpeg
from .gaya import loudness

RATE = ambang.MIX_RATE


def _gain(db: float) -> float:
    return 10 ** (db / 20)


def level(samples: np.ndarray) -> float:
    """Loud-part RMS in dBFS: the median of the blocks that are not pauses."""
    blocks = media.decibels(samples.mean(axis=1) if samples.ndim > 1 else samples, RATE, 0.1)
    loud = blocks[blocks > max(blocks.max() - 25, -70)]
    return float(np.median(loud)) if len(loud) else -120.0


def piece(path: Path, start: float, seconds: float, tempo: float = 1.0) -> np.ndarray:
    """Stereo samples of one range, exactly as long as its picture."""
    count = round(seconds / tempo * RATE)
    filters = ["highpass=f=70", "aresample=async=1:first_pts=0"]
    if tempo != 1:
        # One atempo step cannot go below half speed.
        steps = [0.5, tempo / 0.5] if tempo < 0.5 else [tempo]
        filters += [f"atempo={step}" for step in steps]
    command = ["ffmpeg", "-v", "error", "-nostdin", "-ss", f"{start:.4f}", "-t", f"{seconds:.4f}"]
    command += ["-i", str(path), "-vn", "-af", ",".join(filters), "-ac", "2", "-ar", str(RATE)]
    done = subprocess.run(
        [*command, "-f", "f32le", "-"], capture_output=True, stdin=subprocess.DEVNULL
    )
    if done.returncode != 0:
        raise Gagal(f"Suara {path.name} di {media.clock(start)} tidak bisa diambil.")
    found = np.frombuffer(done.stdout, np.float32).reshape(-1, 2)[:count]
    return np.pad(found, ((0, count - len(found)), (0, 0))).astype(np.float64)


def fade_ends(samples: np.ndarray, seconds: float = ambang.JOIN_FADE) -> np.ndarray:
    size = min(round(seconds * RATE), len(samples) // 2)
    if size:
        ramp = np.sin(np.linspace(0, np.pi / 2, size))[:, None] ** 2
        samples[:size] *= ramp
        samples[-size:] *= ramp[::-1]
    return samples


def duck_curve(total: int, spans: list[tuple[float, float]], drop: float) -> np.ndarray:
    """Music gain in dB over time: `drop` below its level around every spoken span."""
    points: list[tuple[float, float]] = [(0.0, 0.0)]
    merged: list[list[float]] = []
    for start, end in spans:
        # Music that swells back for a breath is more distracting than steady music.
        if merged and start - merged[-1][1] < ambang.DUCK_IN + ambang.DUCK_OUT + 0.5:
            merged[-1][1] = end
        else:
            merged.append([start, end])
    for start, end in merged:
        points += [(start - ambang.DUCK_IN, 0.0), (start, -drop)]
        points += [(end, -drop), (end + ambang.DUCK_OUT, 0.0)]
    times, values = zip(*points, strict=True)
    return np.interp(np.arange(total) / RATE, times, values)


def build(
    project: Path, plan: dict, clips: dict, words: list[dict], effects: list[dict] = ()
) -> dict[str, np.ndarray]:
    """Speech, ambience, effect and music stems of the whole timeline, before final loudness."""
    total = round(edl.length(plan) * RATE)
    stems = {name: np.zeros((total, 2)) for name in ("bicara", "latar", "musik")}
    gains: dict[str, float] = {}
    for number, cut in enumerate(edl.timeline(plan)):
        if cut.get("suara", "asli") == "bisu" or not clips[cut["sumber"]]["ada_suara"]:
            continue
        speech = cut.get("suara", "asli") == "asli"
        seconds = cut["jumlah"] / plan["fps"]
        tempo = edl.speed(cut)
        found = piece(project / cut["sumber"], cut["masuk"], seconds * tempo, tempo)
        if speech and any(w["potongan"] == number for w in words):
            # One gain per clip keeps the speaker's own dynamics inside a clip.
            if cut["sumber"] not in gains:
                whole = [
                    piece(project / c["sumber"], c["masuk"], c["keluar"] - c["masuk"])
                    for c in plan["potongan"]
                    if c["sumber"] == cut["sumber"] and c.get("suara", "asli") == "asli"
                ]
                gains[cut["sumber"]] = ambang.SPEECH_LEVEL - level(np.concatenate(whole))
            found *= _gain(min(gains[cut["sumber"]], 30))
        elif not speech:
            found *= _gain(min(ambang.SPEECH_LEVEL - ambang.AMBIENCE_DROP - level(found), 0))
        at = round(cut["awal"] / plan["fps"] * RATE)
        found = fade_ends(found)[: total - at]
        stems["bicara" if speech else "latar"][at : at + len(found)] += found
    if effects:
        stems["efek"] = bunyi.track(effects, total)
    if music := plan.get("musik"):
        stems["musik"] = _music(project, music, total, words)
    return stems


def _music(project: Path, music: dict, total: int, words: list[dict]) -> np.ndarray:
    path = Path(music["berkas"])
    path = path if path.is_absolute() else project / path
    if not path.is_file():
        raise Gagal(f"File musik {path} tidak ada. Betulkan 'musik' di edl.json.")
    found = piece(path, music.get("masuk", 0.0), total / RATE)
    found *= _gain(ambang.MUSIC_LEVEL + music.get("selisih_db", 0) - level(found))
    drop = ambang.MUSIC_LEVEL - (ambang.SPEECH_LEVEL - ambang.MUSIC_UNDER_SPEECH)
    curve = duck_curve(total, [(w["mulai"], w["selesai"]) for w in words], max(drop, 0))
    found *= 10 ** (curve / 20)[:, None]
    tail = min(round(ambang.MUSIC_FADE_OUT * RATE), total)
    found[-tail:] *= np.linspace(1, 0, tail)[:, None] ** 1.5
    size = min(round(ambang.JOIN_FADE * RATE), total)
    found[:size] *= np.linspace(0, 1, size)[:, None]
    return found


def master(stems: dict[str, np.ndarray], folder: Path) -> Path:
    """Save the stems and one mix at the target loudness (AC-26)."""
    folder.mkdir(parents=True, exist_ok=True)
    for name, samples in stems.items():
        soundfile.write(folder / f"{name}.wav", samples.astype(np.float32), RATE, subtype="FLOAT")
    mix = sum(stems.values())
    raw, target = folder / "mentah.wav", folder / "campur.wav"
    soundfile.write(raw, mix.astype(np.float32), RATE, subtype="FLOAT")
    now = loudness(raw)
    if now is None:
        soundfile.write(target, mix.astype(np.float32), RATE, subtype="PCM_24")
        return target
    gain = ambang.TARGET_LUFS - now["lufs"]
    # Limiting lowers the loudness again, so the gain is corrected on the measured result.
    for _ in range(5):
        chain = f"volume={gain:.3f}dB,aresample=192000,"
        chain += f"alimiter=limit={_gain(ambang.LIMIT_PEAK):.4f}:attack=5:release=80:level=0"
        chain += f",aresample={RATE}"
        ffmpeg(["-i", raw, "-af", chain, "-c:a", "pcm_s24le", target], "Menyamakan loudness")
        miss = ambang.TARGET_LUFS - loudness(target)["lufs"]
        if abs(miss) <= 0.2:
            break
        gain += miss
    raw.unlink()
    return target
