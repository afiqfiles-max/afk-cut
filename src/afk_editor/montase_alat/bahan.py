"""Footage of one shot: any moment of it, the people in it, and how its ground moves."""

import hashlib
import json
import math
import os
import subprocess
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np

from .. import ambang, media, orang
from ..alat import Gagal, read_json
from . import layar
from .cahaya import colour, paint
from .layar import kept

# Raised when cut-outs or tracks would come out different.
PEOPLE_VERSION = 1


class Clip:
    """The stretch of a file one shot needs, held small in memory. Frames count from its start."""

    def __init__(self, spec: dict):
        self.spec, self.fps = spec, spec["fps"]
        self.name = Path(spec["sumber"]).name
        big = max(spec["ukuran"])
        shrink = min(1, ambang.FOOTAGE_SIDE * (0.5 if layar.DRAFT else 1) / big)
        self.width, self.height = (round(v * shrink / 2) * 2 for v in spec["ukuran"])
        self.first = max(0, int(spec["awal"] * self.fps))
        count = math.ceil(spec["akhir"] * self.fps) + 1 - self.first
        quality = [cv2.IMWRITE_JPEG_QUALITY, 97]
        self.stored = [cv2.imencode(".jpg", f, quality)[1] for f in self._decode(count)]
        if not self.stored:
            raise Gagal(f"Gambar {self.name} di {media.clock(spec['awal'])} tidak terbaca.")
        self.count = len(self.stored)
        self.frame = lru_cache(12)(self._frame)
        # What a frame looks like, however long the stretch around it is.
        self.code = [PEOPLE_VERSION, self.width, self.fps]
        self.code += [spec[key] for key in ("sha", "hdr", "lut", "warna")]
        self.code += spec.get("tegak", [])

    def _decode(self, count: int):
        chain = ["yadif=deint=interlaced", *self.spec.get("tegak", [])]
        chain += media.to_rec709(self.spec["hdr"])
        if self.spec["lut"]:
            chain.append("lut3d=file='" + self.spec["lut"][0].replace(":", "\\:") + "'")
        chain.append(f"fps={self.fps}:start_time=0")
        chain.append(f"scale={self.width}:{self.height}:flags=lanczos,setsar=1")
        if look := self.spec["warna"]:
            chain.append(
                f"eq=brightness={look.get('terang', 0)}:contrast={look.get('kontras', 1)}"
                f":saturation={look.get('saturasi', 1)}"
            )
        # A quarter frame early, so rounding can never start one frame late.
        start = max(self.first - 0.25, 0) / self.fps
        command = ["ffmpeg", "-v", "error", "-nostdin", "-ss", f"{start:.5f}"]
        command += ["-i", self.spec["sumber"], "-an", "-vf", ",".join(chain)]
        command += ["-frames:v", str(count), "-pix_fmt", "bgr24", "-f", "rawvideo", "-"]
        size = self.width * self.height * 3
        with subprocess.Popen(command, stdout=subprocess.PIPE, stdin=subprocess.DEVNULL) as process:
            while len(data := process.stdout.read(size)) == size:
                yield np.frombuffer(data, np.uint8).reshape(self.height, self.width, 3)

    def _frame(self, i: int) -> np.ndarray:
        return cv2.imdecode(self.stored[i], cv2.IMREAD_COLOR)

    def near(self, i: float) -> int:
        return int(layar.clamp(round(i), 0, self.count - 1))

    def index(self, seconds: float) -> float:
        """The frame, with fraction, at a second of the source file."""
        return seconds * self.fps - self.first

    def at(self, i: float, pace=1.0) -> np.ndarray:
        """The picture at frame i. `pace` is how many source frames one film frame moves on."""
        if pace > ambang.FAST_FRAMES and not layar.DRAFT:
            reach = pace * ambang.OUTPUT_FPS * ambang.SHUTTER
            steps = int(layar.clamp(round(reach) + 1, 2, 8))
            spots = [i + reach * (k / (steps - 1) - 0.5) for k in range(steps)]
            seen = sum(self.frame(self.near(k)).astype(np.float32) for k in spots)
            return (seen / steps).astype(np.uint8)
        low = int(layar.clamp(math.floor(i), 0, self.count - 1))
        share = i - low
        if pace > ambang.WHOLE_FRAMES or not 0.08 <= share <= 0.92 or low + 1 >= self.count:
            return self.frame(self.near(i))
        return between(self.frame(low), self.frame(low + 1), share)


def between(one: np.ndarray, two: np.ndarray, share: float) -> np.ndarray:
    """A picture between two pictures, following the movement."""
    height, width = one.shape[:2]
    k = 480 / max(height, width)
    small = [cv2.resize(p, None, fx=k, fy=k, interpolation=cv2.INTER_AREA) for p in (one, two)]
    small = [cv2.cvtColor(p, cv2.COLOR_BGR2GRAY) for p in small]
    method = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    flow = cv2.resize(method.calc(*small, None), (width, height)) / k
    x, y = np.meshgrid(np.arange(width, dtype="f4"), np.arange(height, dtype="f4"))

    def shifted(image, part):
        a, b = x - part * flow[..., 0], y - part * flow[..., 1]
        return cv2.remap(
            image,
            a.astype(np.float32),
            b.astype(np.float32),
            cv2.INTER_LINEAR,
            borderMode=cv2.BORDER_REFLECT,
        )

    return cv2.addWeighted(shifted(one, share), 1 - share, shifted(two, share - 1), share, 0)


@kept(8)
def _clip(spec: str) -> Clip:
    return Clip(json.loads(spec))


def clip(spec: dict) -> Clip:
    return _clip(json.dumps(spec, sort_keys=True))


# --- where a shot is in its source --------------------------------------------------------


def _ramp(shot: dict, t: float) -> tuple[float, float]:
    """Way gone and speed at t of a shot that lands fast and settles; 1 is its slow speed."""
    fast, slow, ease = shot["laju"]
    fall = math.exp(-t / ease)
    return slow * t + (fast - slow) * ease * (1 - fall), slow + (fast - slow) * fall


def source(shot: dict, t: float) -> tuple[float, float]:
    """The source frame at t seconds of the shot, and how many frames one film frame moves on."""
    footage = clip(shot["klip"])
    pace = shot["kecepatan"] * footage.fps / ambang.OUTPUT_FPS
    start = footage.index(shot["mulai"])
    if shot.get("laju"):
        whole, _ = _ramp(shot, shot["T"])
        gone, speed = _ramp(shot, t)
        far = shot["T"] * shot["kecepatan"] * footage.fps
        return start + far * gone / whole, far * speed / whole / ambang.OUTPUT_FPS
    if not shot["sinkron"] and abs(pace - 1) < ambang.FILM_RATE_SLACK:
        # 24 fps film plays frame for frame: 4% faster is invisible, a doubled frame is not.
        pace = 1.0
    return start + pace * ambang.OUTPUT_FPS * t, pace


def shot_move(shot: dict, size, box=None, follow=None):
    """The camera of a shot as a function of time; box may move too."""
    start, end = shot["dari"], shot["ke"]

    def move(x: float) -> np.ndarray:
        share = x / shot["T"]
        if shot.get("lengkung"):
            share = layar.speed_up(share)
        cx, cy, zoom, turn = layar.mix(start, end, share)
        if follow:
            cx += follow(x)
        inside = layar.clamp(x, 0, shot["T"])
        lasts = shot.get("lama", ambang.WHIP_SECONDS)
        carried = layar.whip(inside, shot["T"], shot.get("datang"), shot.get("pergi"), lasts)
        punch = 1 + shot.get("hentak", 0) * math.exp(-max(x, 0) * 9)
        return layar.camera(
            size,
            (cx, cy),
            zoom * carried["zoom"] * punch,
            turn + carried["turn"],
            carried["shift"],
            box(x) if callable(box) else box,
        )

    return move


def record(shot: dict, t: float, box=None, follow=None, edge=cv2.BORDER_REFLECT_101):
    """The footage at t on the canvas, its camera, and the number of its source frame."""
    footage = clip(shot["klip"])
    at, pace = source(shot, t)
    move = shot_move(shot, (footage.width, footage.height), box, follow)
    result = layar.expose(footage.at(at, pace), move, t, edge)
    if shot.get("terang"):
        result = np.power(np.clip(result, 0, 1), shot["terang"])
    return result, move, footage.near(at)


# --- people -------------------------------------------------------------------------------


def _saved(footage: Clip, what: list, suffix: str) -> Path:
    name = hashlib.sha1(json.dumps([footage.code, *what]).encode()).hexdigest()[:20]
    return Path(footage.spec["simpan"]) / f"{name}{suffix}"


def _write(target: Path, data: bytes) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    part = target.with_suffix(f".{os.getpid()}.tmp")
    part.write_bytes(data)
    try:
        part.replace(target)
    except PermissionError:
        # Another worker made the same file and is reading it.
        part.unlink()


def _pixels(area, width: int, height: int) -> list[int]:
    return [round(v * s) for v, s in zip(area, (width, height, width, height), strict=True)]


def _largest(mask: np.ndarray) -> np.ndarray | None:
    """Left, top, width, height of the biggest connected shape."""
    count, _, stats, _ = cv2.connectedComponentsWithStats((mask > 0.5).astype(np.uint8))
    if count < 2:
        return None
    best = stats[1 + int(np.argmax(stats[1:, 4]))]
    return best[:4] if best[4] >= ambang.PERSON_LEAST * mask.size else None


def person(footage: Clip, i: int, area=(0, 0, 1, 1), spare=0.35) -> np.ndarray:
    """Cut-out of the person in frame i, 0..1: found roughly first, then looked at close by."""
    target = _saved(footage, ["orang", footage.first + i, area, spare, layar.DRAFT], ".png")
    if target.exists():
        data = np.frombuffer(target.read_bytes(), np.uint8)
        return cv2.imdecode(data, cv2.IMREAD_GRAYSCALE).astype(np.float32) / 255
    image = footage.frame(i)
    height, width = image.shape[:2]
    x0, y0, x1, y1 = _pixels(area, width, height)
    rough = cv2.resize(orang.cut_out(image[y0:y1, x0:x1]), (x1 - x0, y1 - y0))
    found, result = _largest(rough), np.zeros((height, width), np.uint8)
    if found is not None:
        left, top, wide, tall = found
        side = max(wide, tall) * (1 + 2 * spare) / 2
        x, y = x0 + left + wide / 2, y0 + top + tall / 2
        a, b = int(max(0, x - side)), int(min(width, x + side))
        c, d = int(max(0, y - side)), int(min(height, y + side))
        result[c:d, a:b] = orang.lifted(image[c:d, a:b], quick=layar.DRAFT)[..., 3]
    _write(target, cv2.imencode(".png", result)[1].tobytes())
    return result.astype(np.float32) / 255


def front(shot: dict, move, i: int, t: float) -> np.ndarray:
    """The person of a shot on the canvas, seen through the same camera as the picture."""
    mask = person(clip(shot["klip"]), i, tuple(shot.get("bidang", (0, 0, 1, 1))))
    flat = np.repeat((mask * 255).astype(np.uint8)[..., None], 3, axis=2)
    return layar.expose(flat, move, t, cv2.BORDER_CONSTANT, crisp=False)[..., 0]


def bounds(mask: np.ndarray) -> tuple[float, float, float, float] | None:
    y, x = np.nonzero(mask > 0.5)
    if len(x) < ambang.PERSON_LEAST * mask.size:
        return None
    (left, right), (top, bottom) = np.percentile(x, (1, 99)), np.percentile(y, (1, 99))
    return float(left), float(top), float(right), float(bottom)


def still(shot: dict, spec: dict, seconds: float, area=(0, 0, 1, 1)):
    """One frame with its person: picture, cut-out and box. Stops when nobody is there."""
    footage = clip(spec)
    i = footage.near(footage.index(seconds))
    mask = person(footage, i, tuple(area))
    box = bounds(mask)
    if box is None:
        raise Gagal(
            f"Shot '{shot['jenis']}' butuh orang yang terlihat jelas, tetapi di {footage.name} "
            f"{media.clock(seconds)} tidak ada. Pilih detik atau jenis shot lain."
        )
    return footage.frame(i), mask, box


def lifted(image: np.ndarray, mask: np.ndarray) -> np.ndarray:
    return paint(mask, image.astype(np.float32) / 255)


def _steady(found: list, sigma: float) -> np.ndarray:
    return orang.smooth(orang.median(np.array(found, float), 1), sigma)


def track(shot: dict, step=3):
    """Box around the person as shares of the picture, for any source frame of the shot."""
    footage, area = clip(shot["klip"]), tuple(shot.get("bidang", (0, 0, 1, 1)))
    first, last = (footage.near(source(shot, x)[0]) for x in (0, shot["T"]))
    target = _saved(footage, ["jejak", footage.first, first, last, area, step], ".json")
    if target.exists():
        saved = read_json(target)
    else:
        at, boxes = [], []
        for i in range(first, min(last + step, footage.count - 1) + 1, step):
            image = footage.frame(i)
            x0, y0, x1, y1 = _pixels(area, footage.width, footage.height)
            found = _largest(orang.cut_out(image[y0:y1, x0:x1]))
            if found is not None:
                left, top, wide, tall = found / orang.SIDE
                w, h = area[2] - area[0], area[3] - area[1]
                box = [area[0] + left * w, area[1] + top * h]
                boxes.append([*box, box[0] + wide * w, box[1] + tall * h])
                at.append(i)
        saved = {"frame": at, "kotak": boxes}
        _write(target, json.dumps(saved).encode())
    if len(saved["frame"]) < 2:
        raise Gagal(
            f"Shot 'lacak' tidak menemukan orang di {footage.name} "
            f"{media.clock(shot['mulai'])}. Pilih detik atau jenis shot lain."
        )
    boxes = _steady(saved["kotak"], 1.6)
    return lambda i: np.array([np.interp(i, saved["frame"], column) for column in boxes.T])


def head_path(shot: dict, step=6):
    """Where the speaker's head is over time, as a share of the width, calm as a tripod."""
    footage = clip(shot["klip"])
    first, last = (footage.near(source(shot, x)[0]) for x in (0, shot["T"]))
    target = _saved(footage, ["kepala", footage.first, first, last, step], ".json")
    if target.exists():
        saved = read_json(target)
    else:
        saved = {"frame": [], "x": []}
        for i in sorted({*range(first, last + 1, step), last}):
            if found := orang.head(orang.cut_out(footage.frame(i))):
                saved["frame"].append(i)
                saved["x"].append(found[0])
        _write(target, json.dumps(saved).encode())
    if not saved["frame"]:
        return lambda t: shot["dari"][0]
    path = _steady([[x] for x in saved["x"]], 1.7)[:, 0]
    return lambda t: float(np.interp(source(shot, t)[0], saved["frame"], path))


def ground(shot: dict) -> tuple[int, np.ndarray]:
    """How the background moves from the first frame on, so words can lie on the floor."""
    return _ground(json.dumps(shot, sort_keys=True))


@kept(2)
def _ground(text: str) -> tuple[int, np.ndarray]:
    shot = json.loads(text)
    footage = clip(shot["klip"])
    first, last = (int(source(shot, x)[0]) for x in (0, shot["T"]))
    k = min(ambang.GROUND_SIDE / max(footage.width, footage.height), 1.0)

    def small(i: int) -> np.ndarray:
        grey = cv2.cvtColor(footage.frame(footage.near(i)), cv2.COLOR_BGR2GRAY)
        return cv2.resize(grey, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)

    whole, before = np.eye(3), small(first)
    path = [whole]
    for i in range(first + 1, last + 3):
        now = small(i)
        spots = cv2.goodFeaturesToTrack(before, 500, 0.01, 9)
        step = None
        if spots is not None:
            size = {"winSize": (25, 25), "maxLevel": 4}
            there, ok, _ = cv2.calcOpticalFlowPyrLK(before, now, spots, None, **size)
            ok = ok[:, 0] == 1
            if ok.sum() >= 8:
                step, _ = cv2.estimateAffinePartial2D(
                    spots[ok] / k, there[ok] / k, ransacReprojThreshold=2.0
                )
        if step is not None:
            whole = np.vstack([step, [0, 0, 1]]) @ whole
        path.append(whole)
        before = now
    return first, np.array(path)


@kept(8)
def picture(path: str) -> np.ndarray:
    """A still from edit/aset, in grey."""
    data = np.frombuffer(Path(path).read_bytes(), np.uint8)
    found = cv2.imdecode(data, cv2.IMREAD_GRAYSCALE)
    if found is None:
        raise Gagal(f"{Path(path).name} bukan gambar yang bisa dibuka.")
    return found.astype(np.float32) / 255


def rim(mask: np.ndarray, code: str, share=0.007) -> np.ndarray:
    """A pale edge around a cut-out figure."""
    side = max(3, round(share * max(mask.shape)))
    disc = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (side, side))
    edge = np.clip(cv2.GaussianBlur(cv2.dilate(mask, disc), (0, 0), 1), 0, 1)
    return paint(edge, np.broadcast_to(colour(code), (*mask.shape, 3)))
