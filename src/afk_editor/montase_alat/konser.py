"""Concert: the stage light leads, and the name hangs over the stage as a neon tube."""

import math

import cv2
import numpy as np

from .. import ambang
from . import bahan, layar
from .cahaya import add, bloom, colour, fringe, grain, grey, quarter, split, vignette
from .huruf import Type, flat, neon, solid
from .jenis import Kind
from .layar import settle, smooth, snap

FADE = 1.05
# The colour that turns into the accent of the film when a plan names one
ACCENT = "#ff2fa0"
ROSE, TEAL = "#ff2fa0", "#37e6ff"
TUBE = Type("Archivo", 188, 900, 800, 0.02)
SIGN = Type("Archivo", 196, 900, 900)
LINES = (Type("Archivo", 62, 900, 800, 0.10), Type("Archivo", 40, 900, 600, 0.10))
SHADOWS = 14


def flares(image, strength=0.45):
    """Long sideways flares from the lamps, as an anamorphic lens draws them."""
    small = cv2.resize(image, (layar.CW // 4, layar.CH // 4), interpolation=cv2.INTER_AREA)
    hot = cv2.GaussianBlur(np.maximum(small - 0.8, 0) / 0.2, (0, 0), 60 * layar.S, sigmaY=0.7)
    wide = cv2.resize(hot, (layar.CW, layar.CH)) * np.array([1.0, 0.75, 0.55], np.float32)
    return add(image, wide, strength * 5)


def beams(t, strength, codes, source=(540, -260), seed=0, width=0.045):
    """Stage beams that swing through haze."""
    x, y = (p[::2, ::2] for p in layar.grid())
    dx, dy = x - source[0], y - source[1]
    angle, fade = np.arctan2(dx, dy), np.exp(-np.hypot(dx, dy) / 1500)
    light = np.zeros((*angle.shape, 3), np.float32)
    for n in range(5):

        def beam(at, n=n):
            aim = (n - 2) * 0.20 + 0.30 * math.sin(at * 2.1 + n * 1.7 + seed)
            return np.exp(-(((angle - aim) / width) ** 2))

        seen = layar.average(beam, t) * fade
        light += seen[..., None] * colour(codes[n % len(codes)])
    return cv2.resize(light, (layar.CW, layar.CH)) * strength


def stage(shot, t):
    image, move, i = bahan.record(shot, t)
    image = np.clip((image - 0.5) * 1.12 + 0.52, 0, 1)
    level = image.mean(axis=2, keepdims=True)
    return np.clip(level + (image - level) * 1.18, 0, 1), move, i


def plain(film, shot, t):
    image, _, _ = stage(shot, t)
    if shot.get("kilau"):
        image = add(image, beams(t, 0.55, (TEAL, ROSE), (1300, 100), 2))
    return image


def lit(canvas, text, mask, t, y, power, code=ROSE):
    """The tube behind the singer; its light also falls on them, only softer."""
    tube, light = neon(text, TUBE, code)
    behind = 1 - mask[..., None]

    def move(at):
        return layar.place(tube, 540, y, 1 + 0.012 * at)

    tube = layar.carry(tube, move, t)
    light = layar.carry(light, move, t)
    wide = quarter(light, 120)
    # White beams would swallow the tube, so the air right behind it is kept darker.
    dark = np.clip(quarter(tube[..., 3], 56) * 3.2, 0, 1)[..., None]
    canvas = canvas * (1 - 0.72 * dark * behind)
    canvas = add(canvas, (light + wide * 1.6) * behind * power, 1.5)
    canvas = add(canvas, wide * mask[..., None] * power * 0.9)
    return layar.over(tube * behind * (0.12 + 0.88 * power), canvas)


def name(film, shot, t):
    image, move, i = stage(shot, t)
    mask = bahan.front(shot, move, i, t)
    # Half lit at the very first frame, then one stutter and it stays on.
    power = 0.75 if t < 0.16 else 0.35 if t < 0.24 else 1.0
    return lit(image, film["judul"], mask, t, 380, power)


def bloomed(film, shot, t):
    """Hard black and white, until the light takes the colour back."""
    image, _, _ = stage(shot, t)
    pale, since = grey(image, 1.9, 0.06), t - shot["saat"]
    if since < 0:
        return pale
    x, y = layar.grid()
    far, edge = np.hypot(x - 560, y - 640), 2400 * settle(since / 0.55)
    inside = np.clip((edge - far) / 260, 0, 1)[..., None]
    ring = np.exp(-(((far - edge) / 120) ** 2))[..., None] * (1 - smooth(since / 0.5))
    canvas = pale * (1 - inside) + image * inside
    canvas = add(canvas, ring * (colour(ROSE) + colour(TEAL) * 0.6), 1.3)
    return add(canvas, beams(t, 0.7 * math.exp(-since * 1.2), (ROSE, TEAL), seed=1))


def rays(film, shot, t):
    return add(stage(shot, t)[0], beams(t, 1.0, (TEAL, "#ffffff", ROSE), seed=shot["benih"]))


def trails(film, shot, t):
    """Light keeps its trail: bright parts of the last half second stay in the picture."""
    footage = bahan.clip(shot["klip"])
    at, _ = bahan.source(shot, t)
    i, step = footage.near(at), max(1, round(footage.fps / ambang.OUTPUT_FPS))
    now = footage.frame(i).astype(np.float32)
    size = footage.width, footage.height
    lasting = np.zeros_like(now)
    for n in range(4 if layar.DRAFT else SHADOWS, 0, -1):
        old = footage.frame(footage.near(i - n * step)).astype(np.float32)
        bright = np.clip((old.max(axis=2, keepdims=True) - 90) / 90, 0, 1)
        # Old light grows a little, so a moving guitar pulls a fan behind it.
        z = 1 + 0.010 * n
        grow = np.float32([[z, 0, size[0] * 0.52 * (1 - z)], [0, z, size[1] * 0.4 * (1 - z)]])
        lasting = np.maximum(lasting, cv2.warpAffine(old * bright, grow, size) * 0.90**n)
    image = np.clip(255 - (255 - now) * (255 - lasting * 0.85) / 255, 0, 255).astype(np.uint8)
    return np.clip(layar.expose(image, bahan.shot_move(shot, size), t) * 1.05, 0, 1)


def panels(film, shot, t):
    """One movement seen at three moments, side by side."""
    footage = bahan.clip(shot["klip"])
    move = bahan.shot_move(shot, (footage.width, footage.height))
    at, pace = bahan.source(shot, t)
    canvas = np.zeros((layar.CH, layar.CW, 3), np.float32)
    gap, middle = max(2, round(6 * layar.S)), round(layar.CW / 3)
    for n in range(3):
        left, right = round(n * layar.CW / 3), round((n + 1) * layar.CW / 3) - gap
        seen = footage.at(at + (n - 1) * ambang.PANEL_APART * footage.fps, pace)
        seen = np.clip(layar.expose(seen, move, t) * 1.05, 0, 1)
        # Every panel shows the middle of the frame, where the singer stands.
        part = seen[:, middle : middle + right - left]
        if n != 1:
            part = grey(part, 1.6, 0.03)
        column = np.zeros((layar.CH, layar.CW, 4), np.float32)
        column[:, left:right, :3], column[:, left:right, 3] = part, 1

        def fall(x, n=n):
            away = 1 - snap((x + 0.16 - n * 0.07) / 0.45)
            return layar.moved(0, away * layar.CH * (1 if n % 2 else -1))

        canvas = layar.lay(canvas, column, fall, t)
    return add(canvas, beams(t, 0.5, (ROSE, TEAL), seed=4, width=0.03))


def sign(film, shot, t):
    """The name stands on the stage, the dark heads of the crowd in front of it."""
    image, _, _ = stage(shot, t)
    canvas = split(image, "#2a0a4a", "#ffb0e0", 0.35, 1.05, 0.9)
    canvas = canvas * np.array([0.62, 0.30, 0.55], np.float32)
    level = cv2.GaussianBlur(image.max(axis=2), (0, 0), 2 * layar.S)
    low = np.linspace(0, 1, layar.CH, dtype=np.float32)[:, None]
    crowd = np.clip((0.36 - level) / 0.14, 0, 1) * np.clip((low - 0.30) / 0.04, 0, 1)
    crowd = crowd[..., None]
    stops, sides = ("#ffffff", "#ffc4ec", "#ff5fc0"), ("#a01a86", "#1c0838")
    letters = solid(film["judul"], SIGN, stops, sides, 40, (0.0, 1.0), 9)

    def move(x):
        away = 1 - snap(x / 0.6)
        return layar.place(letters, 540, 700 + 330 * away, 1 + 0.02 * x, 0, (-34 * away, 0))

    seen = layar.carry(letters, move, t)
    halo = quarter(seen[..., 3], 64)[..., None]
    canvas = add(canvas, halo * colour(ROSE) * (1 - crowd * 0.8), 1.6)
    canvas = layar.over(seen * (1 - crowd), canvas)
    return add(canvas, beams(t, 0.5, (ROSE, TEAL), seed=3) * (1 - crowd * 0.7))


def last(film, shot, t):
    """The song ends, and the tube lights up for the last time."""
    image, move, i = stage(shot, t)
    start = shot["saat"]
    if t <= start - 0.3:
        return image
    mask = bahan.front(shot, move, i, t)
    canvas = lit(image, film["judul"], mask, t, 440, smooth((t - start) / 0.10), TEAL)
    share = smooth((t - start - 0.5) / 0.4)
    for n, (text, kind) in enumerate(zip(film["info"], LINES, strict=False)):
        line = flat(text, kind, ("#ffffff", "#ffb9e4"), 0, 0.7)

        def slide(x, line=line, n=n):
            away = 1 - settle((x - start - 0.5) / 0.6)
            return layar.place(line, 540 - 60 * away, 1330 + 84 * n)

        canvas = layar.lay(canvas, line, slide, t, share)
    return canvas


def finish(film, shot, image, t):
    image = flares(bloom(image, 0.66, (10, 40), 0.6))
    image = vignette(fringe(image, 2.5 + 8 * math.exp(-t * 9)), 0.7)
    return grain(image, round(t * ambang.OUTPUT_FPS), 0.022)


def sounds(shot):
    if shot["jenis"] == "mekar":
        return [(shot["saat"], "dentum", 1.4)]
    if shot["jenis"] == "akhir":
        return [(shot["saat"], "dentum", 1.2)]
    return [(0, "dentum", 1.4)] if shot["jenis"] == "papan" else []


KINDS = {
    "biasa": Kind(plain, ("kilau",), whips=True),
    "nama": Kind(name, ("bidang",), title=(TUBE,)),
    "mekar": Kind(bloomed, ("saat",), moment=0.5),
    "sinar": Kind(rays, whips=True),
    "ekor": Kind(trails),
    "tiga": Kind(panels, beside=ambang.PANEL_APART),
    "papan": Kind(sign, title=(SIGN,), rows=3, after=0.4),
    "akhir": Kind(
        last,
        ("saat", "bidang"),
        title=(TUBE,),
        after=0.2,
        moment=0.4,
        texts={"info 1": LINES[0], "info 2": LINES[1]},
    ),
}
