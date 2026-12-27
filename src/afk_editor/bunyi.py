"""Synthetic sound effects for a scene page, so no sample needs a licence."""

import numpy as np

from . import ambang

RATE = ambang.MIX_RATE


def _noise(count: int, low: float, high: float, seed: int) -> np.ndarray:
    """Noise in one band, the same for the same seed."""
    wave = np.fft.rfft(np.random.default_rng(seed).standard_normal(count))
    hertz = np.fft.rfftfreq(count, 1 / RATE)
    middle, wide = np.log((low * high) ** 0.5), np.log(high / low)
    wave *= np.exp(-(((np.log(hertz + 1) - middle) / wide * 2) ** 2))
    sound = np.fft.irfft(wave, count)
    return sound / np.abs(sound).max()


def _time(seconds: float) -> np.ndarray:
    return np.arange(int(seconds * RATE)) / RATE


def whoosh(seconds=0.42, peak=0.62) -> np.ndarray:
    count = int(seconds * RATE)
    t = np.linspace(0, 1, count)
    swell = np.where(t < peak, (t / peak) ** 2.6, ((1 - t) / (1 - peak)) ** 1.8)
    return (_noise(count, 300, 1400, 1) * (1 - t) + _noise(count, 900, 4200, 2) * t) * swell


def thump() -> np.ndarray:
    t = _time(0.4)
    wave = np.sin(2 * np.pi * (52 * t - 1.9 * np.exp(-t * 30)))
    return wave * np.exp(-t * 10) * np.minimum(t * 500, 1)


def pop() -> np.ndarray:
    t = _time(0.11)
    wave = np.sin(2 * np.pi * (460 * t - 1.5 * np.exp(-t * 60)))
    return wave * np.exp(-t * 42) * np.minimum(t * 900, 1)


def tick() -> np.ndarray:
    t = _time(0.03)
    return _noise(len(t), 1500, 5000, 3) * np.exp(-t * 160) * np.minimum(t * 1500, 1)


def ding() -> np.ndarray:
    t = _time(0.9)
    tones = ((1318, 0.6, 5), (1976, 0.5, 6), (2637, 0.2, 9))
    wave = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t * k) for f, a, k in tones)
    return wave * np.minimum(t * 800, 1)


def shutter() -> np.ndarray:
    """A camera: the mirror goes up, the mirror comes down."""
    t = _time(0.16)
    late = np.maximum(t - 0.075, 0)
    clack = np.exp(-t * 130) + 0.7 * np.where(t >= 0.075, np.exp(-late * 95), 0)
    return _noise(len(t), 1200, 7000, 4) * clack * np.minimum(t * 1500, 1)


def riser(seconds=0.9) -> np.ndarray:
    """Air that swells into the hit."""
    t = np.linspace(0, 1, int(seconds * RATE))
    ends = np.minimum((1 - t) * 60, 1)
    return (_noise(len(t), 500, 2500, 5) * (1 - t) + _noise(len(t), 2000, 8000, 6) * t) * (
        t**3 * ends
    )


# Sound, level next to speech, and the second at which it is loudest
KINDS = {
    "angin": (whoosh(), 0.085, 0.26),
    "dentum": (thump(), 0.12, 0.0),
    "letup": (pop(), 0.05, 0.0),
    "ketuk": (tick(), 0.10, 0.0),
    "denting": (ding(), 0.022, 0.0),
    "jepret": (shutter(), 0.09, 0.0),
    "naik": (riser(), 0.05, 0.88),
}


def track(notes: list[dict], total: int) -> np.ndarray:
    """All effects of a page on one stereo stem, each loudest exactly on its moment."""
    result = np.zeros(total)
    last: dict[str, float] = {}
    for note in sorted(notes, key=lambda n: n["mulai"]):
        kind, at = note["jenis"], note["mulai"]
        # The same sound twice within a blink only gets louder, not richer.
        if at - last.get(kind, -1) < ambang.EFFECT_GAP:
            continue
        last[kind] = at
        sound, level, peak = KINDS[kind]
        begin = round((at - peak) * RATE)
        part = sound[max(0, -begin) :][: max(0, total - max(begin, 0))]
        result[max(begin, 0) : max(begin, 0) + len(part)] += part * level * note["keras"]
    return np.repeat(result[:, None], 2, axis=1)
