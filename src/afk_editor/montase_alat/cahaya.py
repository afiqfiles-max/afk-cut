"""Colour, light and texture: every function takes and gives a picture of 0..1 in BGR."""

import colorsys
import math

import cv2
import numpy as np

from .. import ambang
from . import layar
from .layar import kept


def _known(code: str) -> tuple[float, float, float]:
    code = code.lstrip("#")
    return colorsys.rgb_to_hsv(*(int(code[i : i + 2], 16) / 255 for i in (0, 2, 4)))


def accents(own: str, wanted: str) -> tuple[float, float] | None:
    """The hue of a look's accent, and the hue the film asks for, in degrees.

    White and grey have no hue to turn to, so the look keeps its own.
    """
    if _known(wanted)[1] <= ambang.ACCENT_STRENGTH:
        return None
    return tuple(round(_known(code)[0] * 360, 2) for code in (own, wanted))


def _turned(hue: float, strong: float, bright: float) -> float:
    """Where a hue goes when the film has its own accent."""
    own, wanted = layar.HUES
    cream = ambang.CREAM[0] < hue < ambang.CREAM[1]
    tint = strong > ambang.TINT_STRENGTH and bright > ambang.TINT_LIGHT and not cream
    if strong <= ambang.ACCENT_STRENGTH and not tint:
        return hue
    off = (hue - own + 180) % 360 - 180
    # Neighbours of the accent close ranks, or a lime look in orange would keep its greens.
    return wanted + off * (ambang.ACCENT_SPREAD if abs(off) < ambang.ACCENT_NEAR else 1)


def colour(code: str) -> np.ndarray:
    """A colour in BGR. The accents follow the film; papers and greys stay."""
    hue, strong, bright = _known(code)
    if layar.HUES:
        hue = _turned(hue * 360, strong, bright) / 360 % 1
    # Rounded so that a colour nobody turns is exactly the one that was written.
    return np.round(np.multiply(colorsys.hsv_to_rgb(hue, strong, bright)[::-1], 255), 6).astype(
        np.float32
    ) / np.float32(255)


def run(height: int, width: int, stops, angle=90.0) -> np.ndarray:
    """A colour run over an area; 90 degrees goes down."""
    y, x = np.mgrid[0:height, 0:width].astype(np.float32)
    slope = math.radians(angle)
    v = x / max(width, 1) * math.cos(slope) + y / max(height, 1) * math.sin(slope)
    v = (v - v.min()) / max(float(np.ptp(v)), 1e-6)
    at, known = np.linspace(0, 1, len(stops)), np.stack([colour(s) for s in stops])
    return np.stack([np.interp(v, at, known[:, k]) for k in range(3)], axis=2).astype(np.float32)


@kept(32)
def sheet(stops: tuple, angle: float) -> np.ndarray:
    return run(layar.CH, layar.CW, stops, angle)


def paint(alpha: np.ndarray, fill: np.ndarray) -> np.ndarray:
    """A shape filled with a picture, as premultiplied BGRA."""
    return np.dstack([fill * alpha[..., None], alpha]).astype(np.float32)


def add(canvas, light, strength=1.0) -> np.ndarray:
    """Light brightens and never clips hard."""
    return 1 - (1 - np.clip(canvas, 0, 1)) * np.exp(-np.maximum(light, 0) * np.float32(strength))


def quarter(image: np.ndarray, sigma: float) -> np.ndarray:
    """A wide blur, made on a quarter of the size, back at full size."""
    small = cv2.resize(image, None, fx=0.25, fy=0.25, interpolation=cv2.INTER_AREA)
    small = cv2.GaussianBlur(small, (0, 0), sigma * layar.S / 4 + 0.3)
    return cv2.resize(small, (image.shape[1], image.shape[0]))


def bloom(image, threshold=0.72, reach=(10, 34), strength=0.55) -> np.ndarray:
    """Bright parts spill over."""
    small = cv2.resize(image, None, fx=0.25, fy=0.25, interpolation=cv2.INTER_AREA)
    hot = np.maximum(small - threshold, 0) / (1 - threshold)
    spill = sum(cv2.GaussianBlur(hot, (0, 0), r * layar.S / 4 + 0.3) for r in reach) / len(reach)
    return add(image, cv2.resize(spill, (image.shape[1], image.shape[0])), strength * 2)


def grey(image, contrast=1.25, lift=0.0) -> np.ndarray:
    flat = image @ np.array([0.13, 0.55, 0.32], np.float32)
    flat = np.clip((flat - 0.5) * contrast + 0.5 + lift, 0, 1)
    return np.repeat(flat[..., None], 3, axis=2)


def split(image, dark: str, bright: str, strength=0.2, contrast=1.08, rich=1.0) -> np.ndarray:
    """Shadows lean to one colour, highlights to another."""
    level = (image @ np.array([0.114, 0.587, 0.299], np.float32))[..., None]
    result = level + (image - level) * rich
    low, high = colour(dark), colour(bright)
    result = result + strength * ((1 - level) ** 2 * (low - 0.35) + level**2 * (high - 0.75))
    return np.clip((result - 0.5) * contrast + 0.5, 0, 1).astype(np.float32)


@kept(2)
def _noise() -> np.ndarray:
    size = layar.CH + 64, layar.CW + 64
    found = np.random.default_rng(7).normal(0, 1, (6, *size)).astype(np.float32)
    return np.stack([cv2.GaussianBlur(x, (0, 0), 0.9) * 1.7 for x in found])


def grain(image, frame: int, strength: float) -> np.ndarray:
    x, y = (frame * 37) % 64, (frame * 53) % 64
    noise = _noise()[frame % 6][y : y + layar.CH, x : x + layar.CW, None]
    return np.clip(image + noise * strength * (1.25 - image.mean(axis=2, keepdims=True)), 0, 1)


@kept(8)
def _corners(strength: float, start: float) -> np.ndarray:
    x, y = layar.grid()
    far = np.hypot((x / layar.W - 0.5) / 0.62, (y / layar.H - 0.5) / 0.66)
    return (1 - strength * np.clip(far - start, 0, 1) ** 1.6)[..., None]


def vignette(image, strength=0.8, start=0.35) -> np.ndarray:
    return image * _corners(strength, start)


def fringe(image, pixels: float) -> np.ndarray:
    """Colour edges that grow towards the border, as a cheap lens draws them."""
    wide, tall = layar.CW, layar.CH
    k = pixels * layar.S / (wide / 2)
    result = image.copy()
    for channel, s in ((0, 1 + k), (2, 1 - k)):
        grow = np.float32([[s, 0, wide / 2 * (1 - s)], [0, s, tall / 2 * (1 - s)]])
        result[..., channel] = cv2.warpAffine(
            image[..., channel], grow, (wide, tall), borderMode=cv2.BORDER_REFLECT
        )
    return result


@kept(8)
def _lens(strength: float, radius: float) -> tuple:
    x, y = layar.grid()
    reach = radius * layar.W
    u, v = (x - layar.W / 2) / reach, (y - layar.H / 2) / reach
    r = np.hypot(u, v)
    bend = np.where(r < 1, (1 - strength) + strength * r**2, 1.0)
    inside = np.clip((1 - r) * reach / 9, 0, 1)
    seen = (u * bend * reach + layar.W / 2, v * bend * reach + layar.H / 2)
    return *((p * layar.S).astype(np.float32) for p in seen), inside, r


def fisheye(image, strength=0.38, radius=0.56) -> np.ndarray:
    """A round picture on black, with the coloured ring a real lens leaves."""
    x, y, inside, r = _lens(strength, radius)
    result = cv2.remap(image, x, y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    result = result * (1 - 0.55 * np.clip((r - 0.7) / 0.3, 0, 1) ** 2)[..., None]
    ring = np.exp(-(((r - 0.985) / 0.018) ** 2))[..., None]
    return result * inside[..., None] + ring * np.array([0.55, 0.22, 0.10], np.float32)


def clouds(seed: int, layers: tuple, wide=9 / 16) -> np.ndarray:
    """Soft noise of several sizes: haze, or the unevenness of paper."""
    rng = np.random.default_rng(seed)
    result = np.zeros((layar.CH, layar.CW), np.float32)
    for cells, weight in layers:
        found = rng.random((cells, max(2, int(cells * wide)))).astype(np.float32)
        size = layar.CW, layar.CH
        result += weight * cv2.resize(found, size, interpolation=cv2.INTER_CUBIC)
    return result
