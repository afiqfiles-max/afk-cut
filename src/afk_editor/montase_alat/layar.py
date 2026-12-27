"""The canvas of a highlight look: its size, its camera and what the open shutter sees.

Every measure in a look is written for 1080x1920; S turns it into pixels of the picture that is
being drawn, so a half-size draft shows the same film.
"""

import math
from functools import lru_cache

import cv2
import numpy as np

from .. import ambang

W, H = 1080, 1920
S, CW, CH, DRAFT = 1.0, W, H, False
# The hue of the look's accent and the one the film wants instead, in degrees
HUES = None
_kept: list = []
WAYS = {"kiri": (-1, 0), "kanan": (1, 0), "atas": (0, -1), "bawah": (0, 1)}
WHIPS = (*WAYS, "zoom", "putar")


def kept(most: int):
    """lru_cache for drawings, emptied when the canvas changes size."""

    def wrap(function):
        cached = lru_cache(most)(function)
        _kept.append(cached)
        return cached

    return wrap


def setup(width: int, draft: bool, height: int | None = None, hues=None) -> None:
    global S, CW, CH, DRAFT, HUES
    height = height or round(width * H / W)
    # Every shot has its own worker process next to it, so OpenCV may not claim all cores.
    cv2.setNumThreads(1)
    if (width, height, draft, hues) == (CW, CH, DRAFT, HUES):
        return
    S, CW, CH, DRAFT, HUES = width / W, width, height, draft, hues
    for cached in _kept:
        cached.cache_clear()


# --- time ---------------------------------------------------------------------------------


def clamp(x: float, low=0.0, high=1.0) -> float:
    return max(low, min(high, x))


def speed_up(x: float) -> float:
    return clamp(x) ** 3


def settle(x: float) -> float:
    return 1 - (1 - clamp(x)) ** 3


def snap(x: float) -> float:
    return 1 - (1 - clamp(x)) ** 5


def smooth(x: float) -> float:
    x = clamp(x)
    return x * x * (3 - 2 * x)


def spring(x: float, stiff=6.0, swing=9.0) -> float:
    """Lands with one small overshoot."""
    return 1 - math.exp(-stiff * x) * math.cos(swing * x) if x > 0 else 0.0


def mix(a, b, share: float) -> list[float]:
    return [m + (n - m) * share for m, n in zip(a, b, strict=True)]


# --- places -------------------------------------------------------------------------------


@kept(2)
def grid() -> tuple[np.ndarray, np.ndarray]:
    """x and y of every pixel, in 1080x1920 measure."""
    y, x = np.mgrid[0:CH, 0:CW].astype(np.float32)
    return x / S, y / S


def _turned(scale: float, turn: float) -> tuple[float, float]:
    return math.cos(math.radians(turn)) * scale, math.sin(math.radians(turn)) * scale


def _tilted(matrix: np.ndarray, lean: tuple[float, float], size: tuple[float, float]):
    if not any(lean):
        return matrix
    depth = np.eye(3)
    depth[2, 0] = math.tan(math.radians(lean[1])) / max(size[0], 1)
    depth[2, 1] = math.tan(math.radians(lean[0])) / max(size[1], 1)
    return depth @ matrix


def camera(size, centre=(0.5, 0.5), zoom=1.0, turn=0.0, shift=(0.0, 0.0), box=None) -> np.ndarray:
    """From picture pixels to canvas pixels. Zoom 1 just covers the box."""
    width, height = size
    left, top, wide, tall = box or (0, 0, W, H)
    scale = max(wide / width, tall / height) * zoom
    # The view stays inside the picture when nothing asks for more.
    half = wide / scale / 2 / width, tall / scale / 2 / height
    x, y = (clamp(c, h, 1 - h) if h < 0.5 else 0.5 for c, h in zip(centre, half, strict=True))
    c, s = _turned(scale, turn)
    matrix = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]], float)
    matrix = matrix @ np.array([[1, 0, -x * width], [0, 1, -y * height], [0, 0, 1]], float)
    middle = left + wide / 2 + shift[0] * W, top + tall / 2 + shift[1] * H
    return np.diag([S, S, 1.0]) @ moved(*middle) @ matrix


def moved(x: float, y: float) -> np.ndarray:
    return np.array([[1, 0, x], [0, 1, y], [0, 0, 1]], float)


def place(layer: np.ndarray, x: float, y: float, scale=1.0, turn=0.0, lean=(0, 0)) -> np.ndarray:
    """Puts the middle of a layer, already drawn at canvas scale, at x, y of 1080x1920."""
    height, width = layer.shape[:2]
    c, s = _turned(scale, turn)
    matrix = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]], float) @ moved(-width / 2, -height / 2)
    return moved(x * S, y * S) @ _tilted(matrix, lean, (width, height))


def point(matrix: np.ndarray, x: float, y: float) -> tuple[float, float]:
    """A picture pixel in 1080x1920 measure."""
    v = matrix @ np.array([x, y, 1.0])
    return v[0] / v[2] / S, v[1] / v[2] / S


# --- the open shutter ---------------------------------------------------------------------


def moments(t: float, count: int) -> list[float]:
    if count < 2:
        return [t]
    return [t + ambang.SHUTTER * (k / (count - 1) - 0.5) for k in range(count)]


def average(draw, t: float, count=4) -> np.ndarray:
    """A drawing that moves by itself, seen over the time the shutter is open."""
    return sum(draw(x) for x in moments(t, count)) / count


def travel(move, t: float, width: int, height: int) -> float:
    """How many pixels the fastest part of a picture goes while the shutter is open."""
    spots = np.array(
        [[a * width, b * height, 1] for a in (0.3, 0.7) for b in (0.3, 0.7)]
        + [[width / 2, height / 2, 1]],
        float,
    ).T
    ends = [m @ spots for m in map(move, moments(t, 3))]
    ends = [e[:2] / e[2] for e in ends]
    return max(float(np.abs(a - b).max()) for a, b in zip(ends, ends[1:] + ends[:1], strict=True))


def expose(image, move, t: float, edge=cv2.BORDER_REFLECT_101, crisp=True) -> np.ndarray:
    """A picture through a moving camera, averaged over the shutter: 0..1, on the whole canvas."""
    height, width = image.shape[:2]
    far = travel(move, t, width, height)
    most = ambang.WHIP_MOMENTS_DRAFT if DRAFT else ambang.WHIP_MOMENTS
    count = 1 if far < 0.7 else int(clamp(far / (ambang.BLUR_STEP * S) + 2, 3, most))
    # So much blur leaves no detail, so half the pixels are enough.
    k = 0.5 if count > 14 and not DRAFT else 1.0
    size = round(CW * k), round(CH * k)
    zoom = math.sqrt(abs(np.linalg.det(move(t)[:2, :2]))) * k
    source, before = image, np.eye(3)
    if zoom < 0.55:
        shrink = max(zoom * 1.2, 0.05)
        source = cv2.resize(image, None, fx=shrink, fy=shrink, interpolation=cv2.INTER_AREA)
        before = np.diag([width / source.shape[1], height / source.shape[0], 1.0])
    how = cv2.INTER_CUBIC if count == 1 and zoom > 1 else cv2.INTER_LINEAR
    total = 0
    for x in moments(t, count):
        matrix = np.diag([k, k, 1.0]) @ move(x) @ before
        seen = cv2.warpPerspective(source, matrix, size, flags=how, borderMode=edge)
        total = total + seen.astype(np.float32)
    result = total / np.float32(count * 255)
    if crisp and count < 4 and zoom > 1.05:
        soft = cv2.GaussianBlur(result, (0, 0), 1.6 * S)
        result = np.clip(result + 0.55 * (result - soft), 0, 1)
    result = closed(result, far * k / max(count - 1, 1))
    return result if k == 1 else cv2.resize(result, (CW, CH), interpolation=cv2.INTER_LINEAR)


def carry(layer: np.ndarray, move, t: float) -> np.ndarray:
    """A drawn layer moved through the shutter; outside of it is empty."""
    far = travel(move, t, layer.shape[1], layer.shape[0])
    most = ambang.LAYER_MOMENTS_DRAFT if DRAFT else ambang.LAYER_MOMENTS
    count = 1 if far < 0.6 else int(clamp(far / (4 * S) + 2, 3, most))
    seen = (cv2.warpPerspective(layer, move(x), (CW, CH)) for x in moments(t, count))
    return closed(sum(seen) / np.float32(count), far / max(count - 1, 1))


def closed(image: np.ndarray, gap: float, upright=False) -> np.ndarray:
    """Softened where the steps between two moments would show as a comb."""
    if gap <= ambang.WHIP_GAP * S:
        return image
    sigma = min(gap * 0.42, 14)
    return cv2.GaussianBlur(image, (0, 0), 0.01 if upright else sigma, sigmaY=sigma)


def lay(canvas, layer, move, t: float, share=1.0, front=None) -> np.ndarray:
    """A premultiplied BGRA layer on the canvas; `front` hides it behind people."""
    seen = carry(layer, move, t) * np.float32(share)
    if front is not None:
        seen = seen * (1 - front[..., None])
    return over(seen, canvas)


def over(layer: np.ndarray, canvas: np.ndarray) -> np.ndarray:
    return layer[..., :3] + canvas * (1 - layer[..., 3:4])


def stack(lower: np.ndarray, upper: np.ndarray) -> np.ndarray:
    return upper + lower * (1 - upper[..., 3:4])


def whip(t: float, seconds: float, come: str | None, go: str | None, lasts: float) -> dict:
    """How far one shot is carried into the next: same way and same speed across the cut."""
    x = y = turn = 0.0
    zoom = 1.0
    arriving = 1 - settle(t / lasts) if t < lasts else 0.0
    leaving = speed_up((t - (seconds - lasts)) / lasts) if t > seconds - lasts else 0.0
    for way, share, sign in ((come, arriving, -1), (go, leaving, 1)):
        if not way or not share:
            continue
        if way in WAYS:
            x += sign * WAYS[way][0] * 0.9 * share
            y += sign * WAYS[way][1] * 0.54 * share
        elif way == "zoom":
            zoom *= 1 - 0.42 * share if sign < 0 else 1 + 1.6 * share
        elif way == "putar":
            turn += sign * 70 * share
            zoom *= 1 + 0.5 * share
    return {"shift": (x, y), "turn": turn, "zoom": zoom}
