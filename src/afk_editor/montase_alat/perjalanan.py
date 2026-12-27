"""Journey: long shots that melt into each other, and a title that belongs to the landscape."""

import math

import cv2
import numpy as np

from .. import ambang
from . import bahan, layar
from .cahaya import add, bloom, clouds, colour, grain, split, vignette
from .huruf import Type, flat, outline, solid
from .jenis import Kind
from .layar import kept, settle, smooth, snap

FADE = 0.95
# The colour that turns into the accent of the film when a plan names one
ACCENT = "#ffb060"
SKY = Type("Cormorant", 246, 960, 700, leading=0.80)
HOLLOW = Type("Archivo", 212, 980, 900, -0.02, 0.82)
SAID = Type("Montserrat-Italic", 50, 900, 500)
HAZE = 150


def graded(image):
    return bloom(split(image, "#0f3d4a", "#ffc98a", 0.26, 1.12, 1.12), 0.66, (14, 44), 0.42)


def sky(image) -> np.ndarray:
    """Where the sky is: bright or blue, and joined to the top edge."""

    def block(pixels):
        return np.ones((max(1, round(pixels * layar.S)),) * 2, np.uint8)

    blue, red = image[..., 0], image[..., 2]
    likely = ((blue > 0.40) & (blue > red * 0.98)) | ((blue > 0.52) & (blue > red * 0.82))
    found = cv2.morphologyEx(likely.astype(np.uint8), cv2.MORPH_OPEN, block(5))
    count, labels = cv2.connectedComponents(found)
    top = labels[round(layar.CH * 0.04)]
    sizes = np.bincount(top[top > 0], minlength=count)
    if sizes.max() > 0:
        found = labels == sizes.argmax()
    closed = cv2.morphologyEx(found.astype(np.float32), cv2.MORPH_CLOSE, block(9))
    return np.clip(cv2.GaussianBlur(closed, (0, 0), 1.3 * layar.S), 0, 1)


@kept(1)
def _haze():
    return np.clip(
        (clouds(11, ((6, 1), (14, 0.55), (30, 0.3), (64, 0.16)), 1.5) / 2 - 0.3) / 0.45, 0, 1
    )


def _in_sky(canvas, image, text, t, start):
    if start and t < start - 0.02:
        return canvas
    stops, sides = ("#fffaf0", "#ffe0b0", "#f2a766"), ("#7a4a2c", "#2c1a18")
    letters = solid(text, SKY, stops, sides, 20, (0.25, 0.9), 6)

    def move(x):
        away = 1 - snap((x - start) / 1.3) if start else 0
        size = (1 + 0.10 * away) * (1 + 0.007 * x)
        return layar.place(letters, 540, 500 - 7 * x + 60 * away, size)

    # The feet of the letters sink into the same haze that lies over the valley.
    feet = 500 + letters.shape[0] / layar.S / 2 - 60
    y = np.arange(layar.CH, dtype=np.float32)[:, None] / layar.S
    sink = np.clip((y - (feet - HAZE)) / HAZE, 0, 1)
    drift = np.roll(_haze(), round(t * 16 * layar.S), axis=1)
    ahead = np.maximum(1 - sky(image), sink * (0.25 + 0.75 * drift))
    seen = layar.carry(letters, move, t) * np.float32(0.97) * (1 - ahead[..., None])
    if start:
        seen = seen * np.float32(smooth((t - start) / 0.5))
    canvas = layar.over(seen, canvas)
    light = cv2.GaussianBlur(seen[..., 3], (0, 0), 26 * layar.S)[..., None]
    return add(canvas, light * colour("#ffb878"), 0.28)


def _said(canvas, shot, t):
    if not shot.get("teks"):
        return canvas
    text = flat(shot["teks"], SAID, ("#ffffff", "#ffe2bd"), 0, 0.75)
    share = smooth((t - 0.12) / 0.4) * (1 - smooth((t - shot["T"] + 0.35) / 0.3))

    def move(x):
        return layar.place(
            text, 540, shot.get("tinggi", 1400) + 16 * (1 - settle((x - 0.12) / 0.6))
        )

    return layar.lay(canvas, text, move, t, share)


def plain(film, shot, t):
    return _said(graded(bahan.record(shot, t)[0]), shot, t)


def above(film, shot, t):
    """The title stands in the sky from the very first frame."""
    image = bahan.record(shot, t)[0]
    return _said(_in_sky(graded(image), image, film["judul"], t, 0), shot, t)


def closing(film, shot, t):
    image = bahan.record(shot, t)[0]
    return _in_sky(graded(image), image, film["judul"], t, 0.9)


def hollow(film, shot, t):
    """Outlined words behind whoever rides by."""
    image, camera, i = bahan.record(shot, t)
    mask = bahan.front(shot, camera, i, t)
    letters = outline(shot["kata"], HOLLOW, ("#ffffff", "#ffd29a"))

    def move(x):
        away = 1 - snap((x - 0.25) / 0.9)
        return layar.place(letters, 540 + 70 * away - 10 * x, 560, 1 + 0.015 * x)

    seen = layar.carry(letters, move, t) * np.float32(smooth((t - 0.25) / 0.35))
    seen = seen * (1 - mask[..., None])
    light = cv2.GaussianBlur(seen[..., 3], (0, 0), 12 * layar.S)[..., None]
    canvas = layar.over(seen, add(graded(image), light * colour("#ffb060")))
    return _said(canvas, shot, t)


def finish(film, shot, image, t):
    now = shot["awal"] / ambang.OUTPUT_FPS + t
    x, y = (p[::8, ::8] for p in layar.grid())
    across = (x / layar.W - 1.05 - 0.1 * math.sin(now * 0.5)) / 0.5
    leak = np.exp(-(across**2 + ((y / layar.H - 0.2) / 0.5) ** 2))
    leak = cv2.resize(leak, (layar.CW, layar.CH))[..., None] * colour("#ff8a3c")
    image = add(image, leak, 0.10 + 0.06 * math.sin(now * 0.7))
    return grain(vignette(image, 0.75), round(now * ambang.OUTPUT_FPS), 0.02)


def sounds(shot):
    if shot["jenis"] == "garisluar":
        return [(0.25, "dentum", 1.0)]
    return [(0.9, "dentum", 0.8)] if shot["jenis"] == "penutup" else []


KINDS = {
    "biasa": Kind(plain, ("teks", "tinggi"), whips=True, texts={"teks": SAID}),
    "awan": Kind(above, ("teks", "tinggi"), title=(SKY,), texts={"teks": SAID}),
    "garisluar": Kind(
        hollow,
        ("kata", "teks", "tinggi", "bidang"),
        ("kata",),
        whips=True,
        texts={"kata": HOLLOW, "teks": SAID},
    ),
    "penutup": Kind(closing, title=(SKY,), after=1.4),
}
