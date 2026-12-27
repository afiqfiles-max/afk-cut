"""Thin drawn lines and readings, laid over the picture in a colour run."""

import cv2
import numpy as np

from . import layar
from .cahaya import add, quarter, sheet
from .huruf import Type, shape
from .layar import kept


def blank() -> np.ndarray:
    return np.zeros((layar.CH, layar.CW), np.uint8)


def line(page, x0, y0, x1, y1, thick=3, value=255) -> None:
    # OpenCV takes sixteenths of a pixel, which keeps slow lines from stepping.
    k = 16 * layar.S
    a, b = (round(x0 * k), round(y0 * k)), (round(x1 * k), round(y1 * k))
    cv2.line(page, a, b, value, max(1, round(thick * layar.S)), cv2.LINE_AA, 4)


def dot(page, x, y, radius, thick=-1, value=255) -> None:
    s = layar.S
    thick = thick if thick < 0 else max(1, round(thick * s))
    centre = round(x * s), round(y * s)
    cv2.circle(page, centre, max(2, round(radius * s)), value, thick, cv2.LINE_AA)


def corners(page, x0, y0, x1, y1, length=46, thick=5) -> None:
    for x, y, a, b in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
        line(page, x, y, x + a * length, y, thick)
        line(page, x, y, x, y + b * length, thick)


@kept(512)
def letters(text: str, kind: Type) -> np.ndarray:
    return (shape(text, kind, 6) * 255).astype(np.uint8)


def stamp(page, x, y, drawn: np.ndarray, value=1.0, right=False) -> None:
    height, wide = drawn.shape
    left, top = round(x * layar.S) - (wide if right else 0), round(y * layar.S)
    x0, y0 = max(left, 0), max(top, 0)
    x1, y1 = min(left + wide, page.shape[1]), min(top + height, page.shape[0])
    if x1 > x0 and y1 > y0:
        part = drawn[y0 - top : y1 - top, x0 - left : x1 - left]
        shown = (part * layar.clamp(value)).astype(np.uint8)
        page[y0:y1, x0:x1] = np.maximum(page[y0:y1, x0:x1], shown)


def write(page, x, y, text, size=26, weight=600, right=False, value=1.0) -> None:
    stamp(page, x, y, letters(text, Type("Archivo", size, 960, weight, 0.04)), value, right)


def ink(canvas, page, stops, angle=60.0, light=0.6) -> np.ndarray:
    """Lay a drawn page over the picture, with light around its lines."""
    alpha = page.astype(np.float32) / 255
    fill = sheet(tuple(stops), angle)
    if light:
        soft = quarter(alpha, 16)[..., None]
        # Light lines vanish on a light picture, so the ground right behind them darkens first.
        canvas = canvas * (1 - 0.75 * np.clip(soft * 2.2, 0, 1))
        canvas = add(canvas, soft * fill, light * 2)
    return canvas * (1 - alpha[..., None]) + fill * alpha[..., None]
