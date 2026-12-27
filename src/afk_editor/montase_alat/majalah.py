"""Magazine: cut paper, film frames, a round lens and light around the body."""

import math

import cv2
import numpy as np

from .. import ambang
from . import bahan, garis, layar
from .cahaya import (
    add,
    bloom,
    clouds,
    colour,
    fisheye,
    fringe,
    grain,
    grey,
    paint,
    run,
    sheet,
    split,
    vignette,
)
from .huruf import Type, _font, fitted, shape, solid, widths
from .jenis import Kind
from .layar import kept, smooth, snap, spring, stack

FADE = 0.55
# The colour that turns into the accent of the film when a plan names one
ACCENT = "#ffb13b"
HOT = ("#fff1c9", "#ffb13b", "#ff5a1f")
DARK = ("#1c1512", "#5a1020")
HEAD = Type("Anton", 560, 1000)
WORD = Type("Anton", 400, 1180)
FIRST = Type("Anton", 330, 980, spacing=0.075)
PAPER = FIRST._replace(size=250)
SMALL = FIRST._replace(size=170)
CORNER = Type("Archivo", 28, 800, 800, 0.04)
# Cream, red and near black, each with the colours it runs between
GROUNDS = (("#efe6d2", "#d9c8a6"), ("#c9182c", "#7e0c25"), ("#1b1a1c", "#2e2a2a"))
LETTERS = (
    (("#fffaf0", "#e8dcc4"), ("#e0233a", "#8f0d2c")),
    (("#e0233a", "#a50f2e"), ("#fff6e2", "#f0dcb4")),
    (("#221f20", "#3b3433"), ("#ffd67a", "#ff9a2e")),
)
CELL = 700
PRINTS = ((430, 690, -8), (650, 1160, 6), (410, 1230, -4), (640, 760, 9))


def graded(image):
    return bloom(split(image, "#1a2a4a", "#ffb35c", 0.22, 1.16, 1.12), 0.62, (10, 40), 0.5)


@kept(3)
def paper(kind: int):
    """A folded sheet with fibres."""
    rng = np.random.default_rng(5 + kind)
    uneven = clouds(5 + kind, ((5, 1), (18, 0.5), (70, 0.35), (240, 0.3)))
    fibre = rng.normal(0, 1, (layar.CH, layar.CW)).astype(np.float32)
    fibre = cv2.GaussianBlur(fibre, (0, 0), sigmaX=2.2 * layar.S + 0.2, sigmaY=0.5)
    x, y = layar.grid()
    folds = np.zeros_like(uneven)
    for _ in range(7):
        angle, at = rng.uniform(0, math.pi), rng.uniform(-0.4, 1.4)
        far = (x / layar.W * math.cos(angle) + y / layar.H * math.sin(angle) - at) * 420
        folds += np.exp(-(far**2) / 1.5) * 0.10 - np.exp(-((far - 2.2) ** 2) / 5) * 0.08
    light = 0.90 + 0.10 * uneven / 2.1 + 0.05 * fibre + folds
    return np.clip(sheet(GROUNDS[kind], 70) * light[..., None], 0, 1)


def _raised(layer, down: float, soft: float, strength: float):
    """The shadow a piece of paper throws on what lies below it."""
    s = layar.S
    size = layer.shape[1::-1]
    low = cv2.warpAffine(layer[..., 3], np.float32([[1, 0, down * s / 2], [0, 1, down * s]]), size)
    dark = np.zeros_like(layer)
    dark[..., 3] = cv2.GaussianBlur(low, (0, 0), soft * s) * strength
    return stack(dark, layer)


def _torn(mask, wide: float, seed: int):
    """The uneven rim scissors leave around a figure."""
    height, width = mask.shape
    cells = max(3, height // 26), max(3, width // 26)
    rough = np.random.default_rng(seed).random(cells).astype(np.float32)
    rough = cv2.resize(rough, (width, height), interpolation=cv2.INTER_CUBIC)
    far = cv2.distanceTransform((mask < 0.5).astype(np.uint8), cv2.DIST_L2, 5)
    return np.clip((wide * (0.55 + 0.9 * rough) - far) / 1.6, 0, 1).astype(np.float32)


@kept(48)
def _letter(letter: str, size: float, kind: int):
    """One letter cut out of coloured paper."""
    # Room for the paper and its shadow, however small the letter is.
    alpha = shape(letter, Type("Anton", size, 2000), 44)
    ground, ink = LETTERS[kind]
    cut = _torn(alpha, size * layar.S * 0.06, ord(letter))
    layer = paint(cut, run(*alpha.shape, ground, 70))
    return _raised(stack(layer, paint(alpha, run(*alpha.shape, ink, 80))), 12, 8, 0.6)


def pasted(canvas, word: str, kind: Type, y: float, t: float, start: float | None):
    """A word in paper letters that drop in one after another; None is already there."""
    size = fitted(word, kind)
    steps = [s / 200 * size for s in widths(word, _font(kind.font, 200, None), kind.spacing * 200)]
    x = 540 - sum(steps) / 2
    for n, (letter, step) in enumerate(zip(word, steps, strict=True)):
        middle, x = x + step / 2, x + step
        begins = None if start is None else start + n * 0.045
        if letter == " " or (begins is not None and t < begins - 0.02):
            continue
        layer = _letter(letter, size, (n * 2 + len(word)) % 3)
        lean, drop = ((n * 37) % 11 - 5) * 1.1, (n * 29) % 13 - 6

        def move(at, layer=layer, begins=begins, middle=middle, lean=lean, drop=drop, n=n):
            away = 0 if begins is None else 1 - spring((at - begins) / 0.34, 6, 8)
            turn = lean + 24 * away * (1 if n % 2 else -1)
            return layar.place(layer, middle, y + drop - 90 * away, 1 + 0.55 * away, turn)

        share = 1 if begins is None else smooth((t - begins) / 0.05)
        canvas = layar.lay(canvas, layer, move, t, share)
    return canvas


def corners(canvas, film, shot, t, dark=False):
    """What stands in the margins of a magazine page."""
    page, frame = garis.blank(), shot["awal"] + int(t * ambang.OUTPUT_FPS)
    garis.stamp(page, 54, 214, garis.letters(film["judul"].replace("\n", " "), CORNER))
    garis.write(page, 1026, 214, f"{frame // 4:03d}", 28, 800, right=True)
    if film["info"]:
        garis.stamp(page, 54, 1590, garis.letters(film["info"][0], CORNER))
    seconds, rest = divmod(frame, ambang.OUTPUT_FPS)
    garis.write(page, 1026, 1590, f"{seconds:02d}:{rest:02d}", 28, 800, right=True)
    return garis.ink(canvas, page, DARK if dark else HOT, 20, 0 if dark else 0.35)


def lens(film, shot, t):
    """Through a round lens; with the title in paper letters around it."""
    image = bahan.record(shot, t, box=(-90, 330, 1260, 1260))[0]
    opened = 1 if shot.get("judul") else snap(t / 0.5)
    canvas = fisheye(graded(image), 0.38, round(0.56 * (0.4 + 0.6 * opened), 3))
    if shot.get("judul"):
        rows = film["judul"].split("\n")
        canvas = pasted(canvas, rows[0], FIRST, 520, t, None)
        for n, row in enumerate(rows[1:3]):
            start = None if n == 0 else shot["T"] / 8 + 0.3
            canvas = pasted(canvas, row, PAPER, 1190 + 250 * n, t, start)
    return corners(canvas, film, shot, t)


def pushed(film, shot, t):
    image = graded(bahan.record(shot, t)[0])
    return corners(fringe(image, 4 + 14 * math.exp(-t * 9)), film, shot, t)


@kept(4)
def _cutting(name: str, tone: str, holder):
    """The figure as a piece of paper, in its own colours or in two inks."""
    image, mask, box = holder.value
    pad = 0.06 * max(image.shape)
    x0, y0 = (int(max(0, v - pad)) for v in box[:2])
    x1, y1 = int(min(image.shape[1], box[2] + pad)), int(min(image.shape[0], box[3] + pad))
    image, mask = image[y0:y1, x0:x1], mask[y0:y1, x0:x1]
    k = min(1000 / image.shape[1], 1310 / image.shape[0]) * layar.S
    how = cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC
    image, mask = (cv2.resize(p, None, fx=k, fy=k, interpolation=how) for p in (image, mask))
    image = np.power(image.astype(np.float32) / 255, holder.light)
    image, mask = np.clip((image - 0.5) * 1.2 + 0.52, 0, 1), np.clip(mask, 0, 1)
    if tone != "asli":
        inks = ("#5a0a22", "#ff6a3c") if tone == "merah" else ("#101418", "#f4ead2")
        low, high = map(colour, inks)
        level = image @ np.array([0.2, 0.5, 0.3], np.float32)
        image = low + (high - low) * np.clip((level - 0.22) * 1.9, 0, 1)[..., None]
    white = run(*mask.shape, ("#ffffff", "#e9dfcb"), 70)
    # Paper runs past the figure, except where the film itself ends.
    rim = np.maximum(_torn(mask, 17 * layar.S, 3), mask)
    fill = white * (1 - mask[..., None]) + image * mask[..., None]
    return _raised(paint(rim, fill), 16, 12, 0.55)


class _Figure:
    """Lets the cache go by the name of the frame instead of its pixels."""

    def __init__(self, value, light):
        self.value, self.light = value, light

    def __hash__(self):
        return 0

    def __eq__(self, other):
        return isinstance(other, _Figure)


def pile(film, shot, t):
    """The same figure three times, cut out and thrown on a sheet."""
    red = shot.get("merah", False)
    canvas, seconds = paper(1 if red else 0), shot["T"]
    area = tuple(shot.get("bidang", (0, 0, 1, 1)))
    found = bahan.still(shot, shot["klip"], shot["detik"], area)
    figure = _Figure(found, shot.get("terang", 1.0))
    name = f"{shot['klip']['sha']} {shot['detik']} {area} {figure.light}"
    for n, tone in enumerate(("hitam", "hitam" if red else "merah", "asli")):
        start = n * seconds / 9
        if t < start - 0.02:
            continue
        layer = _cutting(name, tone, figure)
        way, aside = -1 if n % 2 else 1, (n - 1) * (60 if red else 95)

        def move(x, layer=layer, start=start, n=n, way=way, aside=aside):
            come = spring((x - start) / 0.40, 5.5, 7.5) if start else 1 - 0.25 * math.exp(-x * 9)
            away = (1 - come) * way
            return layar.place(
                layer,
                540 + aside - away * 700,
                960 - aside * 0.35 - 10 * x,
                0.9 * (1 + 0.06 * n + 0.02 * x),
                (n - 1) * 5 + away * 30,
                (0, 5 * math.sin(x * 1.6 + n)),
            )

        canvas = layar.lay(canvas, layer, move, t, smooth((t - start + 0.02) / 0.04))
    if shot.get("kata"):
        canvas = pasted(canvas, shot["kata"], PAPER, 380 if red else 1500, t, seconds * 0.4)
    return corners(canvas, film, shot, t, dark=not red)


def reel(film, shot, t):
    """A strip of film runs through the gate, frame after frame."""
    items, s = shot["isi"], layar.S

    def gone(x):
        way = layar.clamp(x / shot["T"]) * (len(items) - 1)
        whole = math.floor(min(way, len(items) - 1.001))
        return (whole + snap((way - whole) / 0.62)) * CELL

    pictures = {}
    for n, item in enumerate(items):
        if abs(n * CELL - gone(t)) > 1500:
            continue
        x, y, zoom, turn = item["dari"]
        item = {**item, "T": shot["T"], "ke": [x, y, zoom * 1.12, turn]}
        image = bahan.record(item, t, box=(0, 0, 820, 660))[0]
        pictures[n] = split(
            image[: round(660 * s), : round(820 * s)], "#1a2a4a", "#ffb35c", 0.22, 1.16, 1.12
        )

    def strip(x):
        film_strip = np.zeros((layar.CH, layar.CW, 4), np.float32)
        away, left = gone(x), round(130 * s)
        edge = slice(round(50 * s), round(1030 * s))
        film_strip[:, edge, :3], film_strip[:, edge, 3] = _base()[:, edge], 1
        for n, image in pictures.items():
            y = round((630 + n * CELL - away) * s)
            top, low = max(y, 0), min(y + image.shape[0], layar.CH)
            if low > top:
                film_strip[top:low, left : left + image.shape[1], :3] = image[top - y : low - y]
        for k in range(-1, layar.H // 100 + 2):
            y = k * 100 - away % 100
            for x0 in (68, 966):
                a, b = (round(x0 * s), round(y * s)), (round((x0 + 46) * s), round((y + 58) * s))
                cv2.rectangle(film_strip, a, b, (0.62, 0.78, 0.86, 1), -1)
        return film_strip

    ends = [gone(x) for x in layar.moments(t, 2)]
    far, layer = (ends[1] - ends[0]) * s, strip(t)
    if far > 1:
        count = 4 if layar.DRAFT else 12
        layer = layar.closed(layar.average(strip, t, count), far / (count - 1), upright=True)

    def move(x):
        return layar.place(layer, 540, 960, 1 + 0.03 * x, -5 + 1.5 * x, (0, 9 - 4 * x))

    return corners(layar.lay(paper(2) * 0.5, layer, move, t), film, shot, t)


@kept(1)
def _base():
    return sheet(("#1a1313", "#080606"), 20)


def edged(film, shot, t):
    """Light runs around the body; behind it the world is cold and grey."""
    image, camera, i = bahan.record(shot, t)
    mask = bahan.front(shot, camera, i, t)
    behind = grey(image, 1.3, -0.04) * np.array([0.75, 0.8, 1.0], np.float32) * 0.75
    if shot.get("kata"):
        letters = solid(shot["kata"], WORD, HOT, ("#7a1c10", "#1a0608"), 30, (0.4, 0.9), 9)

        def move(x):
            return layar.place(letters, 540 + 260 * (1 - snap(x / 0.5)) - 34 * x, 600, 1 + 0.02 * x)

        behind = layar.lay(behind, letters, move, t, smooth(t / 0.1))
    canvas = behind * (1 - mask[..., None]) + graded(image) * mask[..., None]
    side = max(2, round(9 * layar.S))
    disc = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (side, side))
    edge = np.clip(cv2.dilate(mask, disc) - cv2.erode(mask, np.ones((3, 3))), 0, 1)
    x, y = layar.grid()
    place = (y / layar.H + 0.3 * x / layar.W - (t * 1.1) % 1.6 + 0.6) % 1.0 - 0.5
    edge = edge * (0.45 + 0.55 * np.exp(-((place / 0.16) ** 2))) * smooth((t - 0.1) / 0.2)
    for reach, strength in ((3, 1.4), (12, 1.3), (40, 1.1)):
        light = cv2.GaussianBlur(edge, (0, 0), reach * layar.S)[..., None]
        canvas = add(canvas, light * sheet(HOT, 80), strength)
    if shot.get("kertas"):
        canvas = pasted(canvas, shot["kertas"], PAPER, 1330, t, 0.25)
    return corners(canvas, film, shot, t)


def _print(image):
    """A photo print: white border, wide at the foot, with its own shadow."""
    edge, room = round(26 * layar.S), round(40 * layar.S)
    height, width = image.shape[:2]
    layer = np.zeros((height + 5 * edge + 2 * room, width + 2 * edge + 2 * room, 4), np.float32)
    card = layer[room:-room, room:-room]
    card[..., :3], card[..., 3] = run(*card.shape[:2], ("#fffdf6", "#e6dac2"), 65), 1
    card[edge : edge + height, edge : edge + width, :3] = image
    return _raised(layer, 0, 14, 0.6)


def snapped(film, shot, t):
    """Through the viewfinder, until the shutter closes and a print stays."""
    taken, s = shot["T"] * 0.5, layar.S
    image = graded(bahan.record(shot, min(t, taken))[0])
    if t < taken:
        page = garis.blank()
        garis.corners(page, 120, 430, 960, 1490, 110, 6)
        garis.line(page, 500, 960, 580, 960, 4)
        garis.line(page, 540, 920, 540, 1000, 4)
        garis.dot(page, 176, 490, 15, value=60 if int(t * 4) % 2 else 255)
        garis.write(page, 206, 470, "REC", 34, 800)
        image = garis.ink(image, page, ("#ffffff", "#ffe2b0"), 40, 0.3)
        return corners(image, film, shot, t)
    height, width = round(1500 * s), round(960 * s)
    top, left = (layar.CH - height) // 2, (layar.CW - width) // 2
    layer = _print(image[top : top + height, left : left + width])

    def move(x):
        since = max(x - taken, 0)
        share = spring(since / 0.5, 5, 7)
        lean = 14 * share * math.exp(-since * 1.2)
        size, turn = 1.12 - 0.32 * share, -7 * share - 1.5 * since
        return layar.place(layer, 540, 960, size, turn, (0, lean))

    canvas = layar.lay(cv2.GaussianBlur(image, (0, 0), 22 * s) * 0.35, layer, move, t)
    white = np.ones((layar.CH, layar.CW, 1), np.float32) * colour("#fff0d8")
    return corners(add(canvas, white, 0.75 * math.exp(-(t - taken) * 11)), film, shot, t)


def prints(film, shot, t):
    """Prints drop on a red sheet."""
    canvas = paper(1)
    for n, item in enumerate(shot["isi"]):
        start = n * shot["T"] / (len(shot["isi"]) + 0.6)
        if t < start - 0.02:
            continue
        still = {**item, "T": shot["T"], "ke": item["dari"], "kecepatan": 0.0, "sinkron": True}
        image = bahan.record(still, 0, box=(0, 0, 700, 900))[0]
        image = image[: round(900 * layar.S), : round(700 * layar.S)]
        layer = _print(split(image, "#1a2a4a", "#ffb35c", 0.2, 1.15, 1.1))
        x, y, turn = PRINTS[n]

        def move(at, layer=layer, start=start, x=x, y=y, turn=turn, n=n):
            away = 1 - snap((at - start) / 0.38)
            spin = turn + away * (40 if n % 2 else -40)
            return layar.place(
                layer, x, y - 6 * at, 1 + 1.1 * away + 0.01 * at, spin, (-30 * away, 0)
            )

        canvas = layar.lay(canvas, layer, move, t, smooth((t - start + 0.02) / 0.05))
    return corners(canvas, film, shot, t)


def cover(film, shot, t):
    """The last shot settles into the cover of the magazine, masthead behind the heads."""
    image, camera, i = bahan.record(shot, t)
    mask = bahan.front(shot, camera, i, t)
    canvas, start = graded(image), 0.5
    rows = film["judul"].split("\n")
    if t > start - 0.02:
        stops, sides = ("#fffaf0", "#ffcf7a", "#ff7a2a"), ("#8a1f10", "#1a0608")
        letters = solid(rows[0], HEAD, stops, sides, 34, (0.35, 0.9), 10)

        def move(x):
            away = 1 - snap((x - start) / 0.7)
            size = 1 + 0.5 * away + 0.006 * x
            return layar.place(letters, 540, 500 - 160 * away, size, 0, (24 * away, 0))

        canvas = layar.lay(canvas, letters, move, t, smooth((t - start) / 0.12), mask)
    for n, row in enumerate(rows[1:3]):
        canvas = pasted(canvas, row, SMALL, 1330 + 170 * n, t, 1.3 + 0.3 * n)
    border = round(34 * layar.S * smooth((t - 0.1) / 0.5))
    if border:
        inside = slice(border, -border)
        framed = paper(0).copy()
        framed[inside, inside] = canvas[inside, inside]
        canvas = framed
    return corners(canvas, film, shot, t)


def finish(film, shot, image, t):
    frame = shot["awal"] + round(t * ambang.OUTPUT_FPS)
    return grain(vignette(image, 0.5), frame, 0.03)


def sounds(shot):
    kind, seconds = shot["jenis"], shot["T"]
    if kind == "jepret":
        return [(seconds * 0.5, "jepret", 1.6)]
    if kind == "cetak":
        count = len(shot["isi"])
        return [(n * seconds / (count + 0.6), "ketuk", 1.4) for n in range(count)]
    return {"tumpuk": [(0, "dentum", 0.9)], "sampul": [(0.5, "dentum", 1.6)]}.get(kind, [])


MARGIN = {"info 1": CORNER}
KINDS = {
    "zum": Kind(pushed, whips=True, texts=MARGIN),
    "bulat": Kind(lens, title=(FIRST, PAPER, PAPER), asked=True, after=1.2, texts=MARGIN),
    "tumpuk": Kind(
        pile,
        ("detik", "kata", "merah", "bidang"),
        shows="diam",
        texts={"kata": PAPER, **MARGIN},
    ),
    "pita": Kind(reel, shows="isi", items=(3, 5), texts=MARGIN),
    "pinggiran": Kind(
        edged, ("kata", "kertas", "bidang"), texts={"kata": WORD, "kertas": PAPER, **MARGIN}
    ),
    "jepret": Kind(snapped, texts=MARGIN),
    "cetak": Kind(prints, shows="isi diam", items=(2, 4), texts=MARGIN),
    "sampul": Kind(cover, ("bidang",), title=(HEAD, SMALL, SMALL), after=1.2, texts=MARGIN),
}
