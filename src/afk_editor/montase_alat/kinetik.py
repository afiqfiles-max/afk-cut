"""Kinetic: the body in motion is measured, frozen and multiplied; the rest loses its colour."""

import math

import cv2
import numpy as np

from .. import ambang
from . import bahan, garis, layar
from .cahaya import add, bloom, colour, fringe, grain, grey, quarter, sheet, vignette
from .garis import corners, dot, ink, line, write
from .huruf import Type, solid
from .jenis import Kind
from .layar import kept, settle, smooth, snap, spring

FADE = 0.65
# The colour that turns into the accent of the film when a plan names one
ACCENT = "#b6ff2e"
ACID = ("#f4ff6a", "#b6ff2e", "#4dffd2")
PALE = ("#ffffff", "#c9d6e2")
WALL = ("#0b0f12", "#1d2629")
BESIDE = Type("Anton", 297, 960, leading=0.78)
TITLE = Type("Anton", 360, 980, leading=0.78)
LABEL = Type("Archivo", 58, 960, 800, 0.04)
HEADING = Type("Anton", 116, 900)
CODES = {
    "beku": "DIAM",
    "lacak": "MENGIKUTI",
    "jalan": "GERAK",
    "strip": "3 KAMERA",
    "kisi": "6 KAMERA",
    "gema": "JEJAK",
    "akhir": "SELESAI",
}


def dull(image, level=1.0):
    return np.clip(grey(image, 1.2, -0.02) * level * np.array([1.05, 1, 0.95], "f4"), 0, 1)


def raised(text, kind):
    stops, sides = ("#ffffff", "#e9ffd0", "#9fd1c4"), ("#2f4d1c", "#06120c")
    return solid(text, kind, stops, sides, 34, (0.5, 0.9), 8)


def readings(film, shot, t):
    """Small readings in the corners: real frame and clock of the film."""
    page, frame = garis.blank(), shot["awal"] + int(t * ambang.OUTPUT_FPS)
    seconds = frame / ambang.OUTPUT_FPS
    write(page, 60, 236, f"BINGKAI {frame:04d}", 30, 700)
    rest = frame % ambang.OUTPUT_FPS
    write(page, 1020, 236, f"00:{int(seconds):02d}:{rest:02d}", 30, 700, right=True)
    write(page, 60, 1586, CODES[shot["jenis"]], 30, 700)
    line(page, 60, 280, 60 + 960 * min(1, frame / film["jumlah"]), 280, 2)
    return page


@kept(8)
def _body(footage_code: str, holder) -> dict:
    """A frozen figure, the ground behind it without the figure, and how far it leans."""
    image, mask, box = holder.value
    count, labels, stats, _ = cv2.connectedComponentsWithStats((mask > 0.05).astype(np.uint8))
    mask = mask * (labels == 1 + int(np.argmax(stats[1:, 4])))
    height, width = mask.shape
    # Filled from its surroundings, so the parallax does not show a second body.
    wide = cv2.resize(cv2.dilate(mask, np.ones((31, 31))), (width // 4, height // 4))
    small = cv2.resize(image, (width // 4, height // 4))
    ground = cv2.inpaint(small, (wide > 0.05).astype(np.uint8), 5, cv2.INPAINT_TELEA)
    ground = cv2.GaussianBlur(cv2.resize(ground, (width, height)), (0, 0), 7)
    y, x = np.nonzero(mask > 0.5)
    spots = np.stack([x, y], 1).astype(np.float32)[:: max(1, len(x) // 20000)]
    middle = spots.mean(axis=0)
    axis = np.linalg.eigh(np.cov((spots - middle).T))[1][:, 1]
    axis = -axis if axis[1] > 0 else axis
    lean = abs(math.degrees(math.atan2(-axis[1], axis[0])))
    colours = np.clip((image.astype(np.float32) / 255 - 0.5) * 1.12 + 0.54, 0, 1)
    level = colours.mean(axis=2, keepdims=True)
    colours = np.clip(level + (colours - level) * 1.35, 0, 1)
    return {
        "latar": ground,
        "orang": np.dstack([colours * mask[..., None], mask]),
        "tepi": bahan.rim(mask, "#f4ffe0"),
        "kotak": bahan.bounds(mask) or box,
        "tengah": middle,
        "sumbu": axis,
        "sudut": min(lean, 180 - lean),
        "ujung": np.percentile((spots - middle) @ axis, (1, 99)),
    }


class _Holder:
    """Lets the cache go by the name of the frame instead of its pixels."""

    def __init__(self, value):
        self.value = value

    def __hash__(self):
        return 0

    def __eq__(self, other):
        return isinstance(other, _Holder)


def body(shot):
    area = tuple(shot.get("bidang", (0, 0, 1, 1)))
    found = bahan.still(shot, shot["klip"], shot["detik"], area)
    return _body(f"{shot['klip']['sha']} {shot['detik']} {area}", _Holder(found))


def frozen(film, shot, t):
    """The peak of a jump stands still and is measured."""
    parts, seconds = body(shot), shot["T"]
    height, width = parts["latar"].shape[:2]
    left, top, right, bottom = parts["kotak"]
    way = -1 if shot["benih"] % 2 else 1
    x, y, zoom, _ = shot["dari"]

    def behind(at):
        slide = way * (0.05 * settle(at / 0.5) + 0.012 * at)
        turn = way * 2 * (1 - settle(at / 0.4))
        near = 1.25 * max(zoom, 1) + 0.05 * at / seconds
        return layar.camera((width, height), (x - slide, y), near, turn)

    def figure(at):
        size = min(930 / (right - left), 1230 / (bottom - top))
        size *= (1 + 0.30 * math.exp(-at * 9)) * (1 + 0.03 * at)
        # A body cut by the top of the film has to hang from the top of the screen.
        low = 985 if top > 12 else (top + bottom) / 2 * size - 30
        matrix = np.diag([S := layar.S, S, 1.0]) @ layar.moved(540 - way * 14 * at, low)
        turn = math.radians(way * 3 * math.exp(-at * 8))
        c, s = math.cos(turn) * size, math.sin(turn) * size
        centre = layar.moved(-(left + right) / 2, -(top + bottom) / 2)
        return matrix @ np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]]) @ centre

    canvas = dull(layar.expose(parts["latar"], behind, t), 0.62)
    if shot.get("balik"):
        share = smooth(t / 0.10)
        canvas = canvas * (1 - share) + (0.86 - canvas * 0.8) * share
    titled = shot.get("judul")
    if titled:
        letters = raised(film["judul"], BESIDE)

        def rise(at):
            away = 1 - snap(at / 0.55)
            size = 1 + 0.5 * away + 0.02 * at
            return layar.place(letters, 540, 640 - 26 * at, size, 0, (0, 22 * away * way))

        canvas = layar.lay(canvas, letters, rise, t, smooth(t / 0.08))
    edge = layar.carry(parts["tepi"], figure, t)
    light = cv2.GaussianBlur(edge[..., 3], (0, 0), 16 * layar.S)[..., None]
    canvas = layar.over(edge, add(canvas, light * colour("#b6ff2e"), 0.9))
    canvas = layar.over(layar.carry(parts["orang"], figure, t), canvas)

    def measured(at):
        return _measure(parts, figure(at), at, titled).astype(np.float32)

    return ink(canvas, layar.average(measured, t), ACID)


def _measure(parts, matrix, at, titled):
    page = garis.blank()
    left, top, right, bottom = parts["kotak"]
    middle, axis, ends = parts["tengah"], parts["sumbu"], parts["ujung"]
    x0, y0 = layar.point(matrix, left, top)
    x1, y1 = layar.point(matrix, right, bottom)
    x0, x1 = max(x0, 40), min(x1, 1040)
    spread = 26 + 90 * (1 - snap((at - 0.08) / 0.45))
    corners(page, x0 - spread, y0 - spread, x1 + spread, y1 + spread, 60)
    x, y = layar.point(matrix, *middle)
    across = settle(at / 0.3)
    line(page, 0, y, layar.W * across, y, 1, 90)
    line(page, x, 0, x, layar.H * across, 1, 90)
    big = 1330 if titled else 330
    low = min(y1 + 46, 1500)
    if titled and low > big - 60:
        # The large number stands there, so the place of the body is written above it.
        low = big - 74
    write(page, x0 - 20, low, f"X {int(x):04d}   Y {int(y):04d}", 40, 700)
    if at <= 0.2:
        return page
    grown = settle((at - 0.2) / 0.35)
    foot = layar.point(matrix, *(middle + axis * ends[0]))
    tip = layar.point(matrix, *(middle + axis * (ends[0] + (ends[1] - ends[0]) * grown)))
    line(page, *foot, *tip, 4)
    dot(page, *foot, 11, 4)
    dot(page, *tip, 11, 4)
    # The number goes where the body does not lean.
    right_side = tip[0] < 560
    place = 1020 if right_side else 60
    start = foot if titled else tip
    goal = place + (-380 if right_side else 380), big + 76
    line(page, *start, *layar.mix(start, goal, grown), 2)
    write(page, place, big, f"{parts['sudut'] * grown:04.1f}°", 112, 800, right_side)
    write(page, place, big + 136, "KEMIRINGAN BADAN", 30, 700, right_side)
    return page


def followed(film, shot, t):
    """The camera holds the body, which alone keeps its colour and leaves a line."""
    footage, box = bahan.clip(shot["klip"]), bahan.track(shot)

    def aim(x):
        found = box(bahan.source(shot, layar.clamp(x, 0, shot["T"]))[0])
        return (found[0] + found[2]) / 2 - shot["dari"][0]

    image, move, i = bahan.record(shot, t, follow=aim)
    mask = bahan.front(shot, move, i, t)[..., None]
    canvas = dull(image, 0.8) * (1 - mask) + np.clip((image - 0.5) * 1.1 + 0.5, 0, 1) * mask
    size = np.array([footage.width, footage.height] * 2)
    first = bahan.source(shot, 0)[0]

    def measured(x):
        page, matrix = garis.blank(), move(x)
        now = bahan.source(shot, layar.clamp(x, 0, shot["T"]))[0]
        left, top, right, bottom = box(now) * size
        x0, y0 = layar.point(matrix, left, top)
        x1, y1 = layar.point(matrix, right, bottom)
        x0, y0 = max(x0 - 20, 36), max(y0 - 20, 380)
        corners(page, x0, y0, min(x1 + 20, 1044), min(y1 + 20, 1570), 44)
        path = [box(k) * size for k in np.linspace(first, now, 26)]
        path = [((b[0] + b[2]) / 2, b[1] * 0.55 + b[3] * 0.45) for b in path]
        path = [layar.point(matrix, *p) for p in path]
        for n, (a, b) in enumerate(zip(path, path[1:], strict=False)):
            line(page, *a, *b, 2 + 7 * n / 25, 60 + 195 * n / 25)
        text = f"{(left + right) / 2:06.1f}  {(top + bottom) / 2:06.1f}"
        write(page, x0, y0 - 64, text, 42, 700)
        return page.astype(np.float32)

    return ink(canvas, layar.average(measured, t), ACID, light=0.9)


def _cell(shot, item, t, box, zoom, start):
    x, y, own, _ = item["dari"]
    item = {**item, "T": shot["T"], "dari": [x, y, own * zoom, 0]}
    item["ke"] = [x, y, own * zoom * (1 + 0.06 * shot["T"]), 0]
    return bahan.record(item, max(t - start, 0), box=box)[0]


def rows(film, shot, t):
    """Three angles shoot in from the sides."""
    canvas, tall = sheet(WALL, 70), 640
    for n, item in enumerate(shot["isi"]):
        start = n * shot["T"] / 9 - 0.12
        if t < start - 0.02:
            continue
        image = _cell(shot, item, t, (0, n * tall, layar.W, tall - 6), 1.0, start)
        image = image if n == 1 else dull(image)
        image = 0.92 - image * 0.88 if n == 2 else image
        top, low = round(n * tall * layar.S), round(((n + 1) * tall - 6) * layar.S)
        row = np.zeros((layar.CH, layar.CW, 4), np.float32)
        row[top:low, :, :3], row[top:low, :, 3] = image[top:low], 1

        def slide(x, n=n, start=start):
            away = (1 - snap((x - start) / 0.32)) * (1 if n % 2 else -1)
            return layar.moved(away * 1180 * layar.S, 0)

        canvas = layar.lay(canvas, row, slide, t)

    def marked(x):
        page = garis.blank()
        for n in range(len(shot["isi"])):
            share = settle((x - n * shot["T"] / 9 - 0.12) / 0.3)
            if share:
                line(page, 0, (n + 1) * tall - 4, layar.W * share, (n + 1) * tall - 4, 4)
                y = n * tall + (330 if n == 0 else 40)
                place = (1020 if n % 2 else 60), y
                write(page, *place, f"SUDUT KAMERA {n + 1}", 28, 600, bool(n % 2), share)
        return page.astype(np.float32)

    return ink(canvas, layar.average(marked, t), ACID)


def cells(film, shot, t):
    """Six angles land one after another; one of them has its colour."""
    canvas, wide, tall = sheet(WALL, 70), 540, 640
    for n, item in enumerate(shot["isi"]):
        start = n * shot["T"] / 15 - 0.12
        if t < start - 0.02:
            continue
        x, y = n % 2 * wide, n // 2 * tall
        image = _cell(shot, item, t, (x, y, wide - 5, tall - 5), 1.05, start)
        x0, x1 = round(x * layar.S), round((x + wide - 5) * layar.S)
        y0, y1 = round(y * layar.S), round((y + tall - 5) * layar.S)
        leads = int(t / shot["T"] * 8) % 6 == n and t > shot["T"] * 0.55
        part = (image if leads else dull(image, 0.8))[y0:y1, x0:x1]
        tile = np.dstack([part, np.ones(part.shape[:2], np.float32)])

        def land(at, x=x, y=y, start=start, tile=tile):
            share = spring((at - start) / 0.42, 5, 7)
            turn = (1 - share) * (14 if x else -14)
            return layar.place(tile, x + wide / 2, y + tall / 2, 0.55 + 0.45 * share, turn)

        canvas = layar.lay(canvas, tile, land, t, smooth((t - start + 0.02) / 0.06))

    def marked(x):
        page = garis.blank()
        for n in range(len(shot["isi"])):
            if x > n * shot["T"] / 15 + 0.15:
                y = n // 2 * tall + (310 if n < 2 else 24)
                write(page, n % 2 * wide + 26, y, f"{n + 1:02d}", 44, 800)
        return page.astype(np.float32)

    return ink(canvas, layar.average(marked, t), ACID)


@kept(2)
def _steps(name: str, holder) -> tuple:
    shot = holder.value
    footage = bahan.clip(shot["klip"])
    count, lasts = shot.get("jumlah_pose", 9), shot["rentang"]
    seconds = [shot["mulai"] + lasts * n / (count - 1) for n in range(count)]
    found = [bahan.still(shot, shot["klip"], s) for s in seconds]
    # The camera stands still, so the empty place is what most frames agree on.
    spread = np.linspace(0, footage.count - 1, 13).astype(int)
    empty = np.median(np.stack([footage.frame(i)[::2, ::2] for i in spread]), axis=0)
    size = footage.width, footage.height
    empty = cv2.resize(empty.astype(np.uint8), size, interpolation=cv2.INTER_CUBIC)
    # A tall picture needs more sky and more ground than a wide film has.
    more = round(footage.height * 0.85)
    sky = cv2.GaussianBlur(cv2.resize(empty[:6], (footage.width, more)), (0, 0), 30)
    earth = cv2.GaussianBlur(empty[::-1][:more], (0, 0), 5)
    earth = earth * np.linspace(0.9, 0.35, len(earth))[:, None, None]
    place = np.vstack([sky, empty, earth.astype(np.uint8)])
    return place, more, [(bahan.lifted(image, mask), box) for image, mask, box in found]


def echo(film, shot, t):
    """One movement, all its positions in one picture."""
    footage = bahan.clip(shot["klip"])
    name = f"{shot['klip']['sha']} {shot['mulai']} {shot['rentang']} {shot.get('jumlah_pose')}"
    place, more, poses = _steps(name, _Holder(shot))
    width, height, seconds = footage.width, footage.height, shot["T"]
    step = seconds * 0.62 / len(poses)
    middles = [(b[0] + b[2]) / 2 / width for _, b in poses]
    low, high = min(middles), max(middles)
    base = layar.H / height
    whole = min(1.0, 800 / max((high - low) * width * base, 1))

    def move(x):
        seen = float(np.interp(x / step, range(len(middles)), middles))
        share = smooth((x - seconds * 0.5) / (seconds * 0.4))
        aim, zoom = layar.mix((seen, 1.75), ((low + high) / 2, whole), share)
        size = base * zoom * layar.S
        scale = np.diag([size, size, 1.0])
        centre = layar.moved(-aim * width, -height * (0.55 - 0.05 * share))
        return layar.moved(540 * layar.S, (960 + 110 * share) * layar.S) @ scale @ centre

    lower = layar.moved(0, -more)
    canvas = dull(layar.expose(place, lambda x: move(x) @ lower, t), 0.7)
    for n, (figure, _) in enumerate(poses):
        age = t - n * step
        if age < 0:
            break
        seen = layar.carry(figure, move, t) * min(1, age / 0.04 + 0.3)
        flash = math.exp(-age * 12) * 0.45
        canvas = seen[..., :3] * (1 + flash * 0.8) + canvas * (1 - seen[..., 3:])
        if flash > 0.05:
            canvas = add(
                canvas, quarter(seen[..., 3], 18)[..., None] * colour("#b6ff2e"), flash * 1.4
            )

    def marked(x):
        page, matrix, before = garis.blank(), move(x), None
        for n, (_, box) in enumerate(poses):
            if x < n * step:
                break
            spot = layar.point(matrix, (box[0] + box[2]) / 2, box[1] - 24)
            dot(page, *spot, 9)
            write(page, spot[0] - 24, spot[1] - 62, f"{n + 1:02d}", 32, 800)
            if before:
                line(page, *before, *spot, 4)
            before = spot
        share = settle((x - seconds * 0.72) / 0.4)
        if share and shot.get("teks"):
            letters = garis.letters(shot["teks"], HEADING)
            garis.stamp(page, 60, 330, letters, share)
        if share:
            text = f"{len(poses)} POSISI, {shot['rentang']:.1f} DETIK"
            write(page, 60, 480, text, 34, 700, value=share)
        return page.astype(np.float32)

    return ink(canvas, layar.average(marked, t), ACID)


def moving(film, shot, t):
    image, _, _ = bahan.record(shot, t)
    canvas = np.clip((dull(image) * 0.55 + image * 0.45 - 0.5) * 1.15 + 0.5, 0, 1)
    if shot.get("negatif"):
        share = 1 - smooth((t - 0.16) / 0.12)
        canvas = canvas * (1 - share) + (0.88 - dull(image) * 0.86) * share
    return canvas


def ending(film, shot, t):
    """The title stands behind the body; where the sky is bright, behind the ground as well."""
    image, move, i = bahan.record(shot, t)
    mask = bahan.front(shot, move, i, t)
    ahead, start = mask, 1.1
    if shot.get("langit"):
        level = image @ np.array([0.3, 0.4, 0.3], np.float32)
        sky = np.clip((cv2.GaussianBlur(level, (0, 0), 1.2 * layar.S) - 0.34) / 0.14, 0, 1)
        low = np.linspace(0, 1, layar.CH, dtype=np.float32)[:, None]
        ahead = np.maximum(mask, 1 - sky) * np.clip((low - 0.10) / 0.05, 0, 1)
    canvas = dull(image, 0.9)
    if t > start - 0.05:
        letters = raised(film["judul"], TITLE)

        def fall(x):
            grown = snap((x - start) / 0.7)
            size = 1.7 - 0.72 * grown + 0.012 * x
            return layar.place(letters, 540, 560 - 8 * x, size, 0, (-26 * (1 - grown), 0))

        canvas = layar.lay(canvas, letters, fall, t, smooth((t - start) / 0.12), ahead)
    mask = mask[..., None]
    canvas = canvas * (1 - mask) + np.clip(image * 1.1, 0, 1) * mask
    if not film["info"]:
        return canvas
    # The ground behind the closing line can be mid grey, so it falls into shade first.
    y = layar.grid()[1][..., None]
    shade = 0.62 * smooth((t - start - 0.5) / 0.6) * np.exp(-(((y - 1490) / 130) ** 2))

    def closing(x):
        page, share = garis.blank(), settle((x - start - 0.7) / 0.5)
        if share:
            line(page, 60, 1450, 60 + 960 * share, 1450, 3)
            garis.stamp(page, 60, 1474, garis.letters(film["info"][0], LABEL), share)
        return page.astype(np.float32)

    return ink(canvas * (1 - shade), layar.average(closing, t), ACID)


def finish(film, shot, image, t):
    image = ink(image, readings(film, shot, t), PALE, light=0)
    image = fringe(bloom(image, 0.78, strength=0.35), 2.5 + 9 * math.exp(-t * 10))
    return grain(vignette(image, 0.7), round(t * ambang.OUTPUT_FPS), 0.035)


def sounds(shot):
    kind, seconds = shot["jenis"], shot["T"]
    if kind == "beku":
        return [(0, "jepret", 1.0), (0, "dentum", 1.6 if shot.get("judul") else 0.8)]
    if kind == "strip":
        return [(n * seconds / 9, "angin", 1.2) for n in range(3)]
    if kind == "kisi":
        return [(n * seconds / 15, "ketuk", 1.4) for n in range(6)]
    if kind == "gema":
        count = shot.get("jumlah_pose", 9)
        return [(n * seconds * 0.62 / count, "ketuk", 1.6) for n in range(count)]
    return [(1.1, "dentum", 1.8)] if kind == "akhir" else []


KINDS = {
    "jalan": Kind(moving, ("negatif",), whips=True),
    "beku": Kind(
        frozen, ("detik", "balik", "bidang"), shows="diam", title=(BESIDE,), asked=True, after=0.3
    ),
    "lacak": Kind(followed, ("bidang",)),
    "strip": Kind(rows, shows="isi", items=(3, 3)),
    "kisi": Kind(cells, shows="isi", items=(6, 6)),
    "gema": Kind(echo, ("rentang", "jumlah_pose", "teks"), texts={"teks": HEADING}),
    "akhir": Kind(ending, ("langit", "bidang"), title=(TITLE,), after=1.5, texts={"info 1": LABEL}),
}
