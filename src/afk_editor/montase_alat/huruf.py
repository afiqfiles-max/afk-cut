"""Letters for the highlight looks: flat, solid, neon and outlined, never one plain colour."""

import math
from functools import lru_cache
from pathlib import Path
from typing import NamedTuple

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .. import ambang
from . import layar
from .cahaya import colour, paint, run
from .layar import kept, stack

FONTS = Path(__file__).parent.parent / "panggung_alat" / "huruf"


class Type(NamedTuple):
    """How one kind of text is set: the size it wants, and the width it may never pass."""

    font: str
    size: float
    width: float = 960
    weight: int | None = None
    spacing: float = 0.0
    leading: float = 1.0


@lru_cache(64)
def _font(name: str, pixels: int, weight: int | None) -> ImageFont.FreeTypeFont:
    font = ImageFont.truetype(str(FONTS / f"{name}.ttf"), max(4, pixels))
    if weight:
        axes = font.get_variation_axes()
        chosen = [weight if a["name"] in (b"Weight", "Weight") else a["default"] for a in axes]
        font.set_variation_by_axes(chosen)
    return font


def widths(row: str, font, gap: float) -> list[float]:
    if not gap:
        return [font.getlength(row)]
    return [font.getlength(c) + gap for c in row]


def fitted(text: str, kind: Type) -> float:
    """The size at which the widest row keeps to its width, in 1080x1920 measure."""
    trial = _font(kind.font, 200, kind.weight)
    wide = max(sum(widths(row, trial, kind.spacing * 200)) for row in text.split("\n"))
    return min(kind.size, kind.width * 200 / max(wide, 1))


def too_long(text: str, kind: Type) -> bool:
    return fitted(text, kind) < ambang.LETTERS_LEAST * kind.size


@lru_cache(512)
def missing(text: str, name: str) -> str:
    """The characters a font would show as an empty box."""
    font = _font(name, 40, None)
    box = bytes(font.getmask("\U0010ffff"))
    return "".join(c for c in dict.fromkeys(text) if c.strip() and bytes(font.getmask(c)) == box)


def shape(text: str, kind: Type, room=60.0) -> np.ndarray:
    """The letters as coverage 0..1, with room around them for light and shadow."""
    size, s = fitted(text, kind), layar.S
    font, pad = _font(kind.font, round(size * s), kind.weight), round(room * s)
    gap = kind.spacing * size * s
    rows = text.split("\n")
    own = [widths(row, font, gap) for row in rows]
    wide = max(sum(w) for w in own)
    up, down = font.getmetrics()
    line = (up + down) * kind.leading
    canvas = Image.new(
        "L", (round(wide + 2 * pad), round(line * (len(rows) - 1) + up + down + 2 * pad))
    )
    pen = ImageDraw.Draw(canvas)
    for k, (row, steps) in enumerate(zip(rows, own, strict=True)):
        x, y = pad + (wide - sum(steps)) / 2, pad + k * line
        if not gap:
            pen.text((x, y), row, 255, font)
            continue
        for letter, step in zip(row, steps, strict=True):
            pen.text((x, y), letter, 255, font)
            x += step
    return np.asarray(canvas, np.float32) / 255


@kept(48)
def flat(text: str, kind: Type, stops=("#ffffff", "#cfd6e4"), angle=90, shadow=0.5):
    letters = shape(text, kind)
    result = paint(letters, run(*letters.shape, stops, angle))
    if shadow:
        dark = cv2.GaussianBlur(letters, (0, 0), 10 * layar.S) * shadow
        result[..., 3] += dark * (1 - result[..., 3])
    return result


@kept(8)
def solid(text: str, kind: Type, stops, sides, depth=26, lean=(0.35, 1.0), bevel=7):
    """Letters with real thickness: lit rounded edges in front, stacked dark sides behind."""
    s = layar.S
    letters = shape(text, kind, max(60, depth + 40))
    height, width = letters.shape
    inside = cv2.distanceTransform((letters > 0.5).astype(np.uint8), cv2.DIST_L2, 5)
    rise = np.sin(np.clip(inside / max(bevel * s, 1), 0, 1) * math.pi / 2).astype(np.float32)
    rise = cv2.GaussianBlur(rise, (0, 0), max(1.1 * s, 0.5))
    slope = [cv2.Sobel(rise, cv2.CV_32F, *way) / 4 for way in ((1, 0), (0, 1))]
    # The lamp hangs above, to the left.
    lit = np.clip((slope[0] * 0.5 + slope[1] * 0.8) * 3.2 * s, -1, 1)
    y, x = np.mgrid[0:height, 0:width].astype(np.float32)
    sheen = np.exp(-(((x / width * 1.4 - y / height * 0.6 - 0.42) / 0.10) ** 2))
    face = run(height, width, stops) * (1 + 0.75 * np.minimum(lit, 0))[..., None]
    face = np.clip(face + (np.maximum(lit, 0) * 0.8 + sheen * 0.22)[..., None], 0, 1)
    result = np.zeros((height, width, 4), np.float32)
    layers = round(depth * s)
    tones = run(layers + 1, 2, sides)[:, 0]
    for i in range(layers, 0, -1):
        move = np.float32([[1, 0, i * lean[0]], [0, 1, i * lean[1]]])
        behind = cv2.warpAffine(letters, move, (width, height))
        result = stack(result, paint(behind, np.broadcast_to(tones[i - 1], (height, width, 3))))
    return stack(result, paint(letters, face))


def glow(alpha: np.ndarray, code: str, reach=(6, 18, 46), strength=(0.9, 0.6, 0.45)):
    """Light around a shape, to be added to the picture."""
    spread = sum(
        cv2.GaussianBlur(alpha, (0, 0), max(r * layar.S, 0.5)) * k
        for r, k in zip(reach, strength, strict=True)
    )
    return spread[..., None] * colour(code)


def _disc(pixels: float) -> np.ndarray:
    side = max(1, round(pixels * layar.S))
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (side, side))


@kept(4)
def neon(text: str, kind: Type, code: str, tube=9) -> tuple[np.ndarray, np.ndarray]:
    """A glass tube along the letters, and the light it throws."""
    letters, disc = shape(text, kind, 140), _disc(tube)
    line = cv2.dilate(letters, disc) - cv2.erode(letters, disc)
    line = np.clip(cv2.GaussianBlur(line, (0, 0), 0.8 * layar.S + 0.2) * 1.2, 0, 1)
    core = "#fff4fb"
    fill = run(*letters.shape, (core, code)) * 0.25 + colour(core) * 0.75
    return paint(line, fill), glow(line, code, (5, 16, 48), (1.0, 0.75, 0.7))


@kept(4)
def outline(text: str, kind: Type, stops, line=9) -> np.ndarray:
    letters = shape(text, kind, 40)
    edge = cv2.GaussianBlur(cv2.dilate(letters, _disc(line)) - letters, (0, 0), 0.6)
    return paint(np.clip(edge, 0, 1), run(*letters.shape, stops))
