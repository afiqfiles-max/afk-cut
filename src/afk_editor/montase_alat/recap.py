"""Recap: whips on the beat, the frame that breathes in, the shock of black and white."""

import math

import cv2
import numpy as np

from .. import ambang
from ..alat import Gagal
from . import bahan, layar
from .cahaya import add, bloom, colour, grain, grey, run, sheet, split, vignette
from .huruf import Type, flat, solid
from .jenis import Kind
from .layar import kept, settle, smooth, snap, spring

FADE = 0.5
# The colour that turns into the accent of the film when a plan names one
ACCENT = "#ffc640"
GOLD = ("#fff4c8", "#ffc640", "#f0561d")
TITLE = Type("Anton", 400, 1420, spacing=0.03, leading=0.85)
CARD = TITLE._replace(size=320, width=930)
LINE = Type("Archivo", 46, 900, 800, 0.16)
WINDOW = (555, 810)
FILM_FRAMES = 3


def graded(image):
    # Phone footage in hard sun: faces need light before the contrast goes on.
    image = np.clip((np.power(np.clip(image, 0, 1), 0.86) - 0.5) * 1.14 + 0.48, 0, 1)
    return bloom(split(image, "#141a3a", "#ffdf9e", 0.20, 1.04, 1.16), 0.82, (8, 26), 0.28)


def leak(image, t: float):
    """A warm light leak sweeping over the glass on the hit."""
    x, y = layar.grid()
    middle = (-0.1 + 1.1 * settle(t / 0.9)) * layar.W
    band = np.exp(-(((x - middle + (y - layar.H / 2) * 0.35) / (layar.W * 0.22)) ** 2))
    return add(image, band[..., None] * colour("#ff7a2a") * 0.75 * math.exp(-t * 3.2))


def plain(film, shot, t):
    image = graded(bahan.record(shot, t)[0])
    return leak(image, t) if shot.get("kilau") else image


@kept(5)
def _rough(number: int):
    size = layar.CH // 2 + 1, layar.CW // 2 + 1
    found = np.random.default_rng(90 + number).normal(0, 1, size).astype(np.float32)
    found = cv2.resize(cv2.GaussianBlur(found, (0, 0), 0.8), (layar.CW, layar.CH))
    return found[..., None] * 0.8


def turns(count: int, items: int) -> list[tuple[int, int]]:
    """First and last frame of every picture that shares a shot of `count` frames."""
    edges = [round(n * count / items) for n in range(items + 1)]
    return list(zip(edges, edges[1:], strict=False))


def accent(film, shot, t):
    """A few frames each: rough grain, black and white, some of them negative."""
    frame, fps = int(t * ambang.OUTPUT_FPS + 1e-6), ambang.OUTPUT_FPS
    spans = turns(round(shot["T"] * fps), len(shot["isi"]))
    number = next((n for n, (_, last) in enumerate(spans) if frame < last), len(spans) - 1)
    item, (first, last) = shot["isi"][number], spans[number]
    lasts = (last - first) / fps
    x, y, zoom, turn = item["dari"]
    item = {**item, "T": lasts, "dari": [x, y, zoom * 1.12, turn], "ke": [x, y, zoom, turn]}
    image = grey(bahan.record(item, t - first / fps)[0], 1.75)
    if item.get("negatif"):
        image = np.clip(1 - image, 0, 1) * 0.78
    image = image * sheet(("#fff3df", "#ffdcb8"), 60)
    return np.clip(
        image + _rough(frame // FILM_FRAMES % 5) * (0.04 + 0.36 * image * (1 - image)), 0, 1
    )


def _closed(shot, t: float) -> float:
    """0 is the full screen, 1 the small window."""
    if shot.get("mengecil"):
        return snap(t / 0.75)
    if shot.get("membuka"):
        return 1 - snap((t - shot["T"] * 0.42) / 0.6)
    return 1.0


def _window(shot, t: float) -> tuple[float, float, float, float]:
    top, tall = WINDOW
    closed = _closed(shot, t)
    return 0, top * closed, layar.W, layar.H - (layar.H - tall) * closed


def close(film, shot, t):
    """The picture draws itself together to a small window, and opens again."""
    image = graded(bahan.record(shot, t, box=lambda x: _window(shot, x))[0])
    y = np.arange(layar.CH, dtype=np.float32)[:, None, None] / layar.S

    def seen(x):
        _, top, _, tall = _window(shot, x)
        return np.clip(y - top + 0.5, 0, 1) * np.clip(top + tall - y + 0.5, 0, 1)

    return image * layar.average(seen, t, 24)


def _title(text: str, kind=TITLE):
    return solid(text, kind, GOLD, ("#7a1408", "#1a0503"), 40, (0, 1.0), 9)


@kept(2)
def _embers(text: str, kind=TITLE):
    wide = cv2.GaussianBlur(_title(text, kind)[..., 3], (0, 0), 34 * layar.S)
    return wide[..., None] * colour("#ff6a1c")


def _caption(canvas, film, t, y, start, rise, stops, shadow):
    if not film["info"]:
        return canvas
    text = flat(film["info"][0], LINE, stops, 0, shadow)

    def move(x):
        return layar.place(text, 540, y + rise * (1 - snap((x - start) / 0.6)))

    return layar.lay(canvas, text, move, t, smooth((t - start) / 0.2))


@kept(2)
def _floor(size, camera_bytes: bytes, near: float, x: float):
    """Four corners of the title on the ground, in picture pixels, and how deep it lies."""
    height, width = size
    depth = layar.clamp(700 * height / width, 240, 560)
    far = near - depth
    spots = np.array([[x - 406, far], [x + 406, far], [x + 508, near], [x - 508, near]]) * layar.S
    back = np.linalg.inv(np.frombuffer(camera_bytes).reshape(3, 3))
    spots = np.column_stack([spots, np.ones(4)]) @ back.T
    return np.float32(spots[:, :2] / spots[:, 2:])


def floor(film, shot, t):
    """The title lies on the ground of the place itself and stays there."""
    canvas = plain(film, shot, t)
    footage = bahan.clip(shot["klip"])
    first, path = bahan.ground(shot)
    size = footage.width, footage.height
    camera = bahan.shot_move(shot, size)
    # A whip may carry the title away; where it lies is measured without one.
    calm = bahan.shot_move({**shot, "datang": None, "pergi": None}, size)
    letters = _title(film["judul"])
    height, width = letters.shape[:2]
    x, near = shot.get("letak", (540, 1518))
    closest = shot["T"] if shot["ke"][2] >= shot["dari"][2] else ambang.TITLE_LANDS
    spots = _floor((height, width), calm(closest).tobytes(), near, x)
    middle = spots.mean(axis=0)
    corners = np.float32([[0, 0], [width, 0], [width, height], [0, height]])

    def carried(at: float) -> np.ndarray:
        k = bahan.source(shot, max(at, 0))[0] - first
        low = int(layar.clamp(k, 0, len(path) - 2))
        share = layar.clamp(k - low)
        return path[low] * (1 - share) + path[low + 1] * share

    def lying(at: float) -> np.ndarray:
        # Thrown up from the lens onto the ground.
        far = 1 - snap((at - 0.12) / 0.55)
        thrown = (spots - middle) * (1 + 0.5 * far) + middle + [0, footage.height * 0.28 * far]
        onto = cv2.getPerspectiveTransform(corners, np.float32(thrown))
        return carried(at) @ onto

    def move(at: float) -> np.ndarray:
        return camera(at) @ lying(at)

    _stays(film, lambda at: calm(at) @ lying(at), shot, width, height)
    dark = np.zeros_like(letters)
    dark[..., 3] = cv2.GaussianBlur(letters[..., 3], (0, 0), 16 * layar.S)
    share = smooth((t - 0.12) / 0.1)
    lower = layar.moved(0, 16 * layar.S)
    canvas = layar.lay(canvas, dark, lambda at: lower @ move(at), t, 0.75 * share)
    canvas = layar.lay(canvas, letters, move, t, share)
    light = 0.6 + 1.2 * math.exp(-max(t - 0.5, 0) * 4)
    canvas = add(canvas, layar.carry(_embers(film["judul"]), move, t), 0.5 * share * light)
    return _caption(canvas, film, t, 1560, 0.6, 60, ("#ffffff", "#ffe2a0"), 0.9)


def _stays(film, move, shot, width: int, height: int) -> None:
    """The ground may not carry the title out of the picture."""
    # The layer keeps room for its shadow around the letters.
    room = 80 * layar.S
    spots = [(room, room), (width - room, room), (width - room, height - room)]
    spots.append((room, height - room))
    for at in (min(ambang.TITLE_LANDS, shot["T"]), shot["T"]):
        for x, y in (layar.point(move(at), *spot) for spot in spots):
            if not (-10 <= x <= layar.W + 10 and -10 <= y <= layar.H + 10):
                raise Gagal(
                    f"Judul '{film['judul']}' terbawa keluar layar di shot 'lantai' "
                    f"{bahan.clip(shot['klip']).name}. Geser dengan 'letak', pendekkan "
                    "shotnya, atau pilih klip yang kameranya lebih diam."
                )


def photo(film, shot, t):
    """A group picture: the window, the shutter, the print."""
    taken = shot["T"] * 0.42
    held = {**shot, "mengecil": True}
    image = close(film, held, min(t, taken))
    if t < taken:
        return image
    s, (top, tall) = layar.S, WINDOW
    y0, y1, edge = round(top * s), round((top + tall) * s), round(26 * s)
    card = np.zeros((layar.CH, layar.CW, 4), np.float32)
    paper = run(y1 - y0 + edge * 5, layar.CW, ("#fffaf0", "#e8dcc6"), 70)
    card[y0 - edge : y1 + edge * 4] = np.dstack([paper, np.ones(paper.shape[:2], np.float32)])
    inside = layar.CW - 2 * edge, y1 - y0
    card[y0:y1, edge : layar.CW - edge, :3] = cv2.resize(
        image[y0:y1], inside, interpolation=cv2.INTER_AREA
    )
    dark = np.zeros_like(card)
    dark[..., 3] = cv2.GaussianBlur(card[..., 3], (0, 0), 24 * s)

    def move(at):
        share = spring(at - taken)
        return layar.place(card, 540, 960, 1 - 0.13 * share, -4.5 * share)

    lower = layar.moved(14 * s, 26 * s)
    canvas = layar.lay(sheet(("#1a0c08", "#050304"), 70), dark, lambda at: lower @ move(at), t, 0.8)
    canvas = layar.lay(canvas, card, move, t)
    return canvas + (1 - canvas) * 0.62 * math.exp(-(t - taken) * 9)


def card(film, shot, t):
    """The title once more, glowing in the dark."""
    x, y = layar.grid()
    breath = smooth(t / 0.5) * (0.85 + 0.15 * math.sin(t * 2.2))
    lamp = np.exp(-(((x - 540) / 620) ** 2 + ((y - 900) / 300) ** 2))[..., None]
    canvas = add(
        sheet(("#050304", "#1a0c08", "#0a0506"), 70), lamp * colour("#b8330f"), 0.55 * breath
    )
    letters = _title(film["judul"], CARD)

    def move(at):
        size = 1.35 - 0.35 * snap(at / 0.7) + 0.012 * at
        return layar.place(letters, 540, 880, size, 0, (-14 * (1 - settle(at / 1.4)), 0))

    share = smooth(t / 0.12)
    canvas = add(canvas, layar.carry(_embers(film["judul"], CARD), move, t), 0.7 * share)
    canvas = layar.lay(canvas, letters, move, t, share)
    return _caption(
        canvas,
        film,
        t,
        max(1150, 890 + letters.shape[0] / layar.S / 2),
        0.35,
        50,
        ("#ffffff", "#ffc640"),
        0,
    )


def finish(film, shot, image, t):
    if shot["jenis"] not in ("intim", "foto"):
        image = vignette(image, 0.55)
    return grain(image, round(t * ambang.OUTPUT_FPS), 0.016)


def sounds(shot):
    if shot["jenis"] == "aksen":
        return [(0, "jepret", 0.6)]
    if shot["jenis"] == "foto":
        return [(shot["T"] * 0.42, "jepret", 1.6)]
    if shot["jenis"] in ("lantai", "gelap"):
        return [(0, "dentum", 1.6)]
    if shot.get("hentak"):
        return [(0, "naik", 1.0), (0, "dentum", 1.8)]
    return []


KINDS = {
    "biasa": Kind(plain, ("kilau",), whips=True),
    "aksen": Kind(accent, shows="bergiliran", items=(2, 6)),
    "lantai": Kind(
        floor, ("kilau", "letak"), whips=True, title=(TITLE,), after=0.7, texts={"info 1": LINE}
    ),
    "intim": Kind(close, ("mengecil", "membuka"), whips=True),
    "foto": Kind(photo),
    "gelap": Kind(card, shows="kosong", title=(CARD,), rows=3, after=0.4, texts={"info 1": LINE}),
}
