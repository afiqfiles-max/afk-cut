"""Editorial: a voice leads, and ink and paper answer it."""

import math

import cv2
import numpy as np

from .. import ambang
from . import bahan, layar
from .cahaya import add, clouds, colour, grain, grey, paint, run, sheet, split, vignette
from .huruf import Type, flat, solid
from .jenis import Kind
from .layar import kept, settle, smooth, snap, stack

FADE = 0.48
# The colour that turns into the accent of the film when a plan names one
ACCENT = "#b8452c"
INK, RUST, OCHRE = ("#2a221d", "#14100e"), ("#b8452c", "#7d2418"), ("#d9a441", "#b9772a")
LINE = Type("Manrope", 50, 940, 700)
WORD = Type("Cormorant", 282, 960, 700, -0.01)
CLOSE = Type("Cormorant", 250, 960, 600, -0.01, 0.8)
NAME = Type("Montserrat-Italic", 36, 900, 500)
ENDS = (Type("Manrope", 44, 900, 700, 0.1), Type("Montserrat-Italic", 40, 900, 500))
ON_PAPER = ("kuas", "ukiran", "tinta", "bingkai")


@kept(1)
def paper():
    uneven = clouds(21, ((4, 1), (13, 0.5), (60, 0.22), (300, 0.16)))
    noise = np.random.default_rng(22).normal(0, 1, uneven.shape).astype(np.float32)
    fibre = cv2.GaussianBlur(noise, (0, 0), 1.1 * layar.S + 0.1) * 1.4
    fibre = fibre - np.roll(fibre, (2, 2), (0, 1))
    light = 0.93 + 0.05 * uneven + 0.022 * fibre
    return np.clip(sheet(("#f3ecdf", "#e9dcc6", "#dccbb0"), 62) * light[..., None], 0, 1)


@kept(10)
def _strokes(seed, top, low, count, slope, left=-60, right=1140):
    """When the brush reaches each pixel (0..1), and how much paint it leaves there."""
    rng = np.random.default_rng(seed)
    x, y = layar.grid()
    arrives = np.full(x.shape, 9.0, np.float32)
    paint_left, tall = np.zeros_like(arrives), (low - top) / count
    half = tall * 0.80
    for n in range(count):
        lean = math.tan(math.radians(slope + rng.uniform(-1.6, 1.6)))
        v = y - top - (n + 0.5) * tall - (x - 540) * lean + 10 * np.sin(x / 190 + n * 2)
        a, b = left + rng.uniform(-10, 70), right - rng.uniform(-10, 70)
        u = (x - a) / (b - a)
        u = 1 - u if n % 2 else u
        # Every hair of the brush runs its own length and its own pressure.
        hair = np.convolve(rng.random(160), (0.25, 0.5, 0.25), "same")
        hair = np.interp((v / half + 1) * 80, np.arange(160), hair).astype(np.float32)
        tip = u + (hair - 0.5) * 0.16
        dry = np.clip((tip - 0.70) / 0.5, 0, 1) * 0.9
        streaks = rng.normal(0, 1, x.shape).astype(np.float32)
        wide, thin = 46 * layar.S, 1.3 * layar.S
        streaks = cv2.GaussianBlur(streaks, (0, 0), sigmaX=wide, sigmaY=thin) * 7
        fill = np.clip((1.05 - np.abs(v / half) - 0.18 * hair) / 0.05, 0, 1)
        fill *= np.clip((tip + 0.02) / 0.02, 0, 1) * np.clip((1.02 - tip) / 0.03, 0, 1)
        fill *= np.clip(1.25 - dry * (1 + streaks * 0.5) - 0.25 * (streaks > 1.1), 0, 1)
        when = (n + np.clip(tip, 0, 1)) / count
        sooner = (fill > 0.05) & (when < arrives)
        arrives = np.where(sooner, when, arrives)
        paint_left = np.maximum(paint_left, fill)
    return arrives.astype(np.float32), paint_left.astype(np.float32)


def brushed(share: float, *strokes) -> np.ndarray:
    arrives, left = _strokes(*strokes)
    return (left * np.clip((share - arrives) / 0.02, 0, 1))[..., None]


# Boxes reach past every stroke of their brush, or its ends would show an empty edge.
def speaker(shot, t, box=None, bleak=False):
    path = bahan.head_path(shot)
    image, move, i = bahan.record(
        shot, t, box, lambda x: path(x) - shot["dari"][0], cv2.BORDER_CONSTANT
    )
    image = np.clip((np.power(image, 0.88) - 0.5) * 1.12 + 0.52, 0, 1)
    image = split(image, "#2b2018", "#ffe6c4", 0.22, 1.0, 0.92)
    if bleak:
        image = grey(image, 1.3, 0.02) * np.array([0.94, 0.98, 1.0], np.float32)
    return image, move, i


@kept(16)
def _line(text: str, ink: bool):
    if ink:
        return flat(text, LINE._replace(weight=600), INK, 90, 0)
    letters = flat(text, LINE, ("#fffdf6", "#f1dfc2"), 90, 0.8)
    # A light thing behind the words would swallow them, so they carry their own dark.
    dark = np.zeros_like(letters)
    dark[..., 3] = np.clip(cv2.GaussianBlur(letters[..., 3], (0, 0), 9 * layar.S) * 1.7, 0, 0.72)
    return stack(dark, letters)


def said(canvas, shot, t):
    """What is being said right now, at the foot of the picture."""
    for start, end, text in shot["baris"]:
        if not start - 0.04 <= t < end + 0.05:
            continue
        layer = _line(text, shot["jenis"] in ON_PAPER)
        # The first words can be read on the very first frame.
        begins = -1.0 if start <= 0.1 and shot["pertama"] else start - 0.04

        def move(x, layer=layer, begins=begins):
            return layar.place(layer, 540, 1452 + 14 * (1 - settle((x - begins) / 0.35)))

        return layar.lay(canvas, layer, move, t, smooth((t - begins) / 0.16))
    return canvas


def brush(film, shot, t):
    """The speaker appears under a brush, in black and white."""
    image = speaker(shot, t, (0, 180, 1080, 1300), bleak=True)[0]
    # Already painted enough at the first frame to see who is speaking.
    mask = brushed(0.62 + 0.42 * settle(t), 4, 330, 1330, 4, -5)
    return said(paper() * (1 - mask) + image * mask, shot, t)


def _band(t, seed, top, low, slope, stops):
    mask = brushed(1.05 * settle((t + 0.12) / 0.8), seed, top, low, 2, slope)
    return paper() * (1 - mask) + paper() * sheet(stops, 30) * 1.1 * mask


@kept(2)
def _engraving(path: str):
    """A picture as pure ink, so it prints on our own paper."""
    image = bahan.picture(path)
    k = min(960 / image.shape[1], 1000 / image.shape[0]) * layar.S
    ink = np.clip((0.80 - image) / 0.55, 0, 1)
    ink = cv2.resize(
        ink, None, fx=k, fy=k, interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC
    )
    height, width = ink.shape
    y, x = np.mgrid[0:height, 0:width].astype(np.float32)
    edge = np.minimum(np.minimum(x, width - x), np.minimum(y, height - y)) / (16 * layar.S)
    return paint(np.clip(ink, 0, 1) * np.clip(edge, 0, 1), run(height, width, INK, 70))


def engraving(film, shot, t):
    """An old picture, printed in ink over a band of colour."""
    layer = _engraving(shot["gambar"])

    def move(x):
        return layar.place(layer, 540 - 8 * x, 830, 1 + 0.03 * x, -1.2 + 0.8 * x)

    mask = brushed(1.06 * settle((t + 0.1) / 1.0), 9, 300, 1360, 4, 4)
    seen = layar.carry(layer, move, t) * mask
    return said(layar.over(seen, _band(t, 14, 560, 1160, -6, OCHRE)), shot, t)


def close(film, shot, t):
    return said(speaker(shot, t)[0], shot, t)


def behind(film, shot, t):
    """One word of what is said stands behind the speaker."""
    image, camera, i = speaker(shot, t, (0, 430, 1080, 1490))
    x, y = layar.grid()
    # The film ends at 430, so the figure fades in there instead of being cut.
    mask = bahan.front(shot, camera, i, t) * np.clip((y - 432) / 46, 0, 1)
    inside = mask[..., None]
    curtain = sheet(("#0d0b0c", "#171110", "#120e0f"), 80)
    joined = np.clip((y - 440) / 150, 0, 1)[..., None]
    canvas = curtain * (1 - joined) + np.maximum(image, curtain * 0.8) * joined
    canvas = canvas * (1 - inside) + image * inside
    lamp = np.exp(-(((x - 540) / 520) ** 2 + ((y - 560) / 560) ** 2))[..., None]
    lamp = lamp * colour("#8a4a22") * (1 - inside) * smooth((t + 0.2) / 0.8)
    canvas = add(canvas, lamp, 0.95)
    stops, sides = ("#fff8ea", "#ecd5ac", "#b98d55"), ("#4a3420", "#120c08")
    letters = solid(shot["kata"], WORD, stops, sides, 16, (0.2, 0.9), 6)

    def move(at):
        away = 1 - snap((at - 0.15) / 1.2)
        return layar.place(letters, 540, 455 + 70 * away, 1 + 0.010 * at)

    canvas = layar.lay(canvas, letters, move, t, smooth((t - 0.15) / 0.5), mask)
    if shot.get("nama"):
        name = flat(shot["nama"], NAME, ("#ffffff", "#ecd5ac"), 0, 0.8)
        share = smooth((t - 0.7) / 0.5)
        canvas = layar.lay(canvas, name, lambda at: layar.place(name, 540, 1560), t, share)
    return said(canvas, shot, t)


def inked(film, shot, t):
    """Only the figure is left of the picture, on paper."""
    image, camera, i = speaker(shot, t, (0, 330, 1080, 1130), bleak=True)
    mask = bahan.front(shot, camera, i, t)[..., None]
    y = layar.grid()[1][..., None]
    mask = mask * np.clip((y - 332) / 46, 0, 1)
    mask = mask * brushed(1.2, 17, 120, 1300, 4, -3, -200, 1280)
    canvas = _band(t, 14, 560, 1200, -7, RUST)
    canvas = canvas * (1 - mask) + np.clip(image * 1.15 + 0.02, 0, 1) * mask
    return said(canvas, shot, t)


def framed(film, shot, t):
    image = speaker(shot, t, (0, 170, 1080, 1270))[0]
    mask = brushed(1.05 * settle((t + 0.12) / 1.0), 31, 300, 1318, 5, 3)
    return said(paper() * (1 - mask) + image * mask, shot, t)


def closing(film, shot, t):
    """The thought that stays, on an empty sheet."""
    mask = brushed(1.05 * settle(t / 0.9), 44, 1090, 1190, 1, -3, 210, 870)
    canvas = paper() * (1 - mask) + paper() * sheet(RUST, 30) * mask
    lines = [(film["judul"], CLOSE, 800, 0.1)]
    lines += [
        (text, kind, 1290 + 70 * n, 0.7 + 0.2 * n)
        for n, (text, kind) in enumerate(zip(film["info"], ENDS, strict=False))
    ]
    for text, kind, y, start in lines:
        layer = flat(text, kind, INK, 90, 0)

        def move(x, layer=layer, y=y, start=start):
            return layar.place(layer, 540, y + 46 * (1 - snap((x - start) / 0.9)), 1 + 0.004 * x)

        canvas = layar.lay(canvas, layer, move, t, smooth((t - start) / 0.5))
    return canvas


def finish(film, shot, image, t):
    light = shot["jenis"] in ON_PAPER or shot["jenis"] == "tutup"
    frame = round(t * ambang.OUTPUT_FPS)
    return grain(vignette(image, 0.35 if light else 0.75), frame, 0.016)


def sounds(shot):
    return (
        [(0.25, "angin", 0.3)] if shot["jenis"] in ("ukiran", "bingkai", "tinta", "tutup") else []
    )


KINDS = {
    "dekat": Kind(close, ("terjemahan",)),
    "kuas": Kind(brush, ("terjemahan",)),
    "bingkai": Kind(framed, ("terjemahan",)),
    "tinta": Kind(inked, ("terjemahan", "bidang")),
    "serif": Kind(
        behind,
        ("kata", "nama", "terjemahan", "bidang"),
        ("kata",),
        texts={"kata": WORD, "nama": NAME},
    ),
    "ukiran": Kind(engraving, ("gambar", "terjemahan"), ("gambar",), shows="kosong"),
    "tutup": Kind(
        closing,
        shows="kosong",
        title=(CLOSE,),
        after=0.8,
        texts={"info 1": ENDS[0], "info 2": ENDS[1]},
    ),
}
