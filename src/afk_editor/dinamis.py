"""The dynamic look: one flowing camera, real motion in every frame, words behind the head.

Every stretch of film gets a description that holds all it needs, in times of its own. The same
description always gives the same picture, so revising one stretch leaves the others alone (AC-30).
"""

import hashlib
import json
import os
import subprocess
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np

from . import ambang, edl, media, orang, tumpukan
from .alat import Gagal

# Raised when a change here would make cached pictures look different.
VERSION = 5
COLOUR = ["-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709"]
MIDDLE = (0.5, 0.47)
CHUNK = ambang.CHUNK_FRAMES


def wanted(plan: dict) -> bool:
    return plan.get("gaya_gambar") == "dinamis"


# --- what is shown when -------------------------------------------------------------------


def _speaks(piece: edl.Seen) -> bool:
    item = piece.item
    return piece.insert is None and item.get("suara", "asli") == "asli" and edl.speed(item) == 1


def _graphic(piece: edl.Seen) -> bool:
    return piece.item["sumber"].startswith(edl.GRAPHICS)


def _same_shot(one: edl.Seen, two: edl.Seen, fps: float) -> bool:
    """Two stretches of one take with only a pause or a slip taken out between them."""
    if not (_speaks(one) and _speaks(two)) or one.item["sumber"] != two.item["sumber"]:
        return False
    gap = edl.footage(two, fps)[0] - edl.footage(one, fps)[1]
    return 0 <= gap < ambang.SAME_SHOT_SECONDS


def join(one: edl.Seen, two: edl.Seen, plan: dict) -> tuple[float, bool]:
    """How hard the camera pushes through a join, and whether the pictures melt."""
    if _graphic(one) or _graphic(two) or _same_shot(one, two, plan["fps"]):
        return 0.0, False
    voices = [plan["potongan"][p.cut].get("suara", "asli") == "asli" for p in (one, two)]
    push = ambang.PUSH if voices[0] == voices[1] else ambang.PUSH_STRONG
    return push, all(voices)


def place_stacks(plan: dict, groups: list[dict]) -> tuple[list[list[dict]], list[str]]:
    """The stacks of every stretch in its own times, and the stacks that cross a join."""
    fps, pieces = plan["fps"], edl.seen(plan)
    spans = [(p.start / fps, (p.start + p.count) / fps) for p in pieces]
    placed, wrong = [[] for _ in pieces], []
    for group in groups:
        first, last = group["isi"][0]["mulai"], group["isi"][-1]["mulai"]
        home = next((n for n, (a, b) in enumerate(spans) if a <= (first + last) / 2 < b), None)
        if home is None:
            continue
        begin, end = spans[home]
        if group["kecil"]:
            # A caption follows its words over a join, but not past the last one of them.
            said = group["isi"][-1]["selesai"]
            here = [n for n, (a, b) in enumerate(spans) if a < said - 1e-3 and b > first]
        elif first < begin - 0.12 or last > end - 0.08 or group["isi"][-1]["selesai"] > end + 0.12:
            words = " ".join(i["teks"] for i in group["isi"])
            wrong.append(
                f"Teks besar '{words}' melewati sambungan gambar di "
                f"{media.clock(begin if first < begin - 0.12 else end)}. Pecah tumpukannya, "
                "atau geser sambungannya."
            )
            continue
        else:
            here = [home]
        for n in here:
            begin, end = spans[n]
            local = tumpukan.lay_out(group)
            local["isi"] = [{**i, "mulai": round(i["mulai"] - begin, 3)} for i in local["isi"]]
            local["mulai"] = round(group["mulai"] - begin, 3)
            local["selesai"] = round(min(group["selesai"], end) - begin, 3)
            placed[n].append(local)
    return placed, wrong


def camera(length: float, stacks: list[dict], speaks: bool, push=0.0) -> list[tuple[float, float]]:
    """(time, log zoom) keys: always drifting in, punching on key words, never parked."""
    base = float(np.log(ambang.CAMERA_START if speaks else ambang.CAMERA_START_TOUR))
    # The push into this stretch starts from further out, and there must be picture there.
    base = max(base, push - ambang.EDGE_SPARE)
    keys = [(0.0, base)]

    def go(at: float, level: float) -> None:
        at = max(at, keys[-1][0] + 0.05)
        if at < length:
            keys.append((round(at, 3), round(level, 4)))

    def drifted(at: float) -> float:
        slope = min(ambang.CAMERA_DRIFT, ambang.CAMERA_DRIFT_MOST / max(length, 0.1))
        return keys[-1][1] + slope * max(at - keys[-1][0], 0)

    for stack in stacks:
        if stack["kecil"]:
            continue
        start = stack["mulai"]
        # The way back out needs room, or the next join would turn the camera around.
        rested = start - keys[-1][0] > ambang.CAMERA_REST and start + 0.9 < length
        if not stack["tukar"] and keys[-1][1] > base + 0.1 and rested:
            go(start - 0.1, drifted(start - 0.1))
            go(start + 0.35, base + 0.01)
        big = [i for i in stack["isi"] if i["gaya"] == "kunci"]
        for word in big[:1]:
            level = drifted(word["mulai"] - 0.1)
            go(word["mulai"] - 0.1, level)
            go(word["mulai"] + 0.28, min(level + ambang.CAMERA_PUNCH, base + ambang.CAMERA_MOST))
    keys.append((round(max(length, keys[-1][0] + 0.05), 3), round(drifted(length), 4)))
    return keys


@lru_cache(64)
def _curve(keys: tuple) -> tuple[np.ndarray, np.ndarray]:
    """The keys as one smooth line that keeps its slope before the first and after the last."""
    at, level = np.array(keys).T
    times = np.arange(at[0] - 1, at[-1] + 1, 1 / 240)
    line = np.interp(times, at, level)
    slopes = np.diff(level) / np.diff(at)
    line = np.where(times < at[0], level[0] + slopes[0] * (times - at[0]), line)
    line = np.where(times > at[-1], level[-1] + slopes[-1] * (times - at[-1]), line)
    return times, orang.smooth(line[:, None], ambang.CAMERA_SOFTEN * 240)[:, 0]


def _push(u: float) -> float:
    return max(u, 0) ** 3 if u <= 1 else 1 + 3 * (u - 1)


def log_zoom(spec: dict, t: float, joins=True) -> float:
    """The camera at a moment; at a join both sides move the same way at the same speed (AC-36)."""
    times, line = _curve(tuple(map(tuple, spec["kamera"])))
    level = float(np.interp(t, times, line))
    if joins:
        left = spec["jumlah"] / spec["fps"] - t
        level += spec["dorong_keluar"] * _push(1 - left / ambang.PUSH_SECONDS)
        level -= spec["dorong_masuk"] * _push(1 - t / ambang.PUSH_SECONDS)
    return level


def describe(project: Path, plan: dict, clips: dict, looks, groups: list[dict]) -> list[dict]:
    """One self-contained description per stretch of film."""
    lut, gains = looks
    fps, pieces = plan["fps"], edl.seen(plan)
    stacks, _ = place_stacks(plan, groups)
    joins = [join(a, b, plan) for a, b in zip(pieces, pieces[1:], strict=False)]
    pushes = [0.0, *(push for push, _ in joins), 0.0]
    specs = []
    for n, piece in enumerate(pieces):
        item, clip = piece.item, clips[piece.item["sumber"]]
        drawn = _graphic(piece)
        speaks = _speaks(piece) and not drawn
        path = camera(piece.count / fps, stacks[n], speaks, pushes[n])
        still = edl.effect(item, "zoom")
        dark = edl.effect(item, "gelap")
        ends = piece.skip + piece.count == edl.frame_count(item, fps)
        specs.append(
            {
                "versi": VERSION,
                "sumber": item["sumber"],
                "sha": clip["sha256"],
                "hdr": clip["hdr"],
                "ukuran_sumber": clip["ukuran"],
                "fps_sumber": min(clip["fps"], 60),
                "durasi_sumber": clip["durasi"],
                "ukuran": plan["ukuran"],
                "fps": fps,
                "masuk": item["masuk"],
                "laju": edl.speed(item),
                "lewati": piece.skip,
                "jumlah": piece.count,
                "seluruh": edl.frame_count(item, fps),
                "melengkung": item.get("suara") == "bisu" and edl.speed(item) >= 1,
                "bicara": speaks,
                "hitam_putih": bool(edl.effect(item, "hitam_putih")),
                "gelap": dark.get("durasi", 0.8) if dark and ends else 0,
                "besar": still["ke"] if still else 1.0,
                "fokus": item.get("fokus", [0.5, 0.5]),
                "warna": item.get("warna"),
                "warna_klip": gains.get(item["sumber"]),
                "lut": [lut.as_posix(), media.sha256(lut)] if lut else None,
                "tumpukan": stacks[n],
                "warna_kunci": plan.get("warna_kunci"),
                # A finished graphic is shown exactly as it was made.
                "grafis": drawn,
                "kamera": [(0.0, 0.0), (piece.count / fps, 0.0)] if drawn else path,
                "dorong_masuk": pushes[n],
                "dorong_keluar": pushes[n + 1],
                "draf": bool(plan.get("draf")),
            }
            | media.standing(clip)
        )
    before = [None, *(old if melt else None for old, (_, melt) in zip(specs, joins, strict=False))]
    return [{**spec, "sebelum": old} for spec, old in zip(specs, before, strict=True)]


# --- footage ------------------------------------------------------------------------------


def source_frame(spec: dict, k: float) -> float:
    """The source frame, with fraction, that belongs to frame k of this stretch."""
    rate, total = spec["fps_sumber"], spec["seluruh"]
    share = (spec["lewati"] + k) / total
    if spec["melengkung"] and 0 <= share <= 1:
        share += ambang.RAMP * np.sin(2 * np.pi * share) / (2 * np.pi)
    span = total / spec["fps"] * spec["laju"] * rate
    return round(spec["masuk"] * rate) + share * span


def work_size(spec: dict) -> tuple[int, int]:
    """Big enough for the zoom to stay sharp, never bigger than what was filmed."""
    (width, height), (wide, tall) = spec["ukuran"], spec["ukuran_sumber"]
    filmed = min(wide / width, tall / height) / spec["besar"]
    scale = min(max(filmed, 0.25), ambang.WORK_SCALE)
    return round(width * scale / 2) * 2, round(height * scale / 2) * 2


def decode(project: Path, spec: dict, first: int, count: int, size: tuple[int, int]):
    """BGR frames `first` onwards of the source, cropped to the shape of the film."""
    (width, height), (x, y), rate = spec["ukuran"], spec["fokus"], spec["fps_sumber"]
    shape, close = width / height, spec["besar"]
    chain = ["yadif=deint=interlaced", *spec.get("tegak", []), *media.to_rec709(spec["hdr"])]
    if spec["lut"]:
        chain.append("lut3d=file='" + spec["lut"][0].replace(":", "\\:") + "'")
    chain += [
        f"fps={rate}:start_time=0",
        f"crop='min(iw,ih*{shape})/{close}':'min(ih,iw/{shape})/{close}'"
        f":'(iw-ow)*{x}':'(ih-oh)*{y}':exact=1",
        f"scale={size[0]}:{size[1]}:flags=lanczos,setsar=1",
    ]
    if spec["warna_klip"]:
        red, green, blue = spec["warna_klip"]
        chain.append(f"colorchannelmixer=rr={red}:gg={green}:bb={blue}")
    if look := spec["warna"]:
        chain.append(
            f"eq=brightness={look.get('terang', 0)}:contrast={look.get('kontras', 1)}"
            f":saturation={look.get('saturasi', 1)}"
        )
    # A quarter frame early, so rounding can never start one frame late.
    command = ["ffmpeg", "-v", "error", "-nostdin", "-ss", f"{max(first - 0.25, 0) / rate:.5f}"]
    command += ["-i", str(project / spec["sumber"]), "-an", "-vf", ",".join(chain)]
    command += ["-frames:v", str(count), "-pix_fmt", "bgr24", "-f", "rawvideo", "-"]
    bytes_each = size[0] * size[1] * 3
    with subprocess.Popen(command, stdout=subprocess.PIPE, stdin=subprocess.DEVNULL) as process:
        while len(data := process.stdout.read(bytes_each)) == bytes_each:
            yield np.frombuffer(data, np.uint8).reshape(size[1], size[0], 3)


def distinct(change: np.ndarray) -> np.ndarray:
    """Frames that show something new, given how much each differs from the one before.

    Footage converted from a lower rate repeats frames; a still scene does not count as that,
    because there the neighbours barely change either.
    """
    keep, reach = [0], ambang.REPEAT_REACH
    for i in range(1, len(change)):
        near = change[max(1, i - reach) : i + reach + 1]
        moves = near[near < ambang.SCENE_CHANGE].max(initial=0)
        if change[i] >= ambang.REPEAT_CHANGE * min(1, moves):
            keep.append(i)
    return np.array(keep)


def jumps(change: np.ndarray, keep: np.ndarray) -> np.ndarray:
    """Frames that start another shot, also when it looks much like the one before."""
    found, reach = change > ambang.SCENE_CHANGE, ambang.REPEAT_REACH
    # Repeated frames change nothing and would make every real frame look like a cut.
    real = change[keep]
    for n in range(1, len(keep)):
        near = np.concatenate([real[max(1, n - reach) : n], real[n + 1 : n + reach + 1]])
        usual = max(near.max(initial=0), ambang.JUMP_CHANGE / ambang.JUMP_RATIO)
        found[keep[n]] |= real[n] > ambang.JUMP_RATIO * usual
    return found


class Footage:
    """A run of source frames, held small in memory, that can be asked for any moment."""

    def __init__(self, project: Path, spec: dict, low: float, high: float):
        self.size = work_size(spec)
        self.first = max(0, int(low) - 4)
        count = int(np.ceil(high)) + 5 - self.first
        self.frames, small = [], []
        for frame in decode(project, spec, self.first, count, self.size):
            self.frames.append(cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 97])[1])
            grey = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            small.append(cv2.resize(grey, (96, 160), interpolation=cv2.INTER_AREA).astype(np.int16))
        if not self.frames:
            raise Gagal(f"Gambar {spec['sumber']} di {media.clock(spec['masuk'])} tidak terbaca.")
        change = [255.0] + [
            float(np.abs(b - a).mean()) for a, b in zip(small, small[1:], strict=False)
        ]
        self.change = np.array(change)
        self.keep = distinct(self.change)
        self.cuts = jumps(self.change, self.keep)
        # What the old picture runs into after its cut may belong to another shot.
        self.last = len(self.frames) - 1
        cut = source_frame(spec, spec["jumlah"] - 1) - self.first
        for i in range(max(int(cut) + 1, 1), len(self.frames)):
            if self.cuts[i]:
                self.last = i - 1
                break
        self.load = lru_cache(12)(self._load)
        self.flow = lru_cache(4)(self._flow)

    def _load(self, i: int) -> np.ndarray:
        return cv2.imdecode(self.frames[i], cv2.IMREAD_COLOR)

    def _flow(self, i: int, j: int) -> tuple[np.ndarray, np.ndarray] | None:
        """Motion from one frame to the other and back, or nothing where the two disagree."""
        method = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
        one, two = (cv2.cvtColor(self.load(n), cv2.COLOR_BGR2GRAY) for n in (i, j))
        there, back = method.calc(one, two, None), method.calc(two, one, None)
        gap = np.abs(self._moved(i, there, 0.5) - self._moved(j, back, 0.5)).mean(axis=2)
        cells = np.sort(cv2.resize(gap, (24, 40), interpolation=cv2.INTER_AREA).ravel())
        return None if cells[-48:].mean() > ambang.FLOW_MISMATCH else (there, back)

    def _moved(self, i: int, move: np.ndarray, part: float) -> np.ndarray:
        height, width = move.shape[:2]
        across, down = np.meshgrid(np.arange(width, dtype="f4"), np.arange(height, dtype="f4"))
        return cv2.remap(
            self.load(i),
            (across - part * move[..., 0]).astype(np.float32),
            (down - part * move[..., 1]).astype(np.float32),
            cv2.INTER_LINEAR,
            borderMode=cv2.BORDER_REPLICATE,
        ).astype(np.float32)

    def at(self, position: float) -> np.ndarray:
        """Real frames where they exist, motion between them where they do not."""
        place = min(max(position - self.first, 0), self.last)
        k = int(np.searchsorted(self.keep, place + 1e-3, "right")) - 1
        i = int(self.keep[max(k, 0)])
        j = int(self.keep[k + 1]) if k + 1 < len(self.keep) else i
        share = (place - i) / (j - i) if j > i else 0.0
        if j == i or j > self.last or share < 0.04 or share > 0.96:
            return self.load(j if share > 0.96 and j <= self.last else i).astype(np.float32)
        if self.cuts[i + 1 : j + 1].any():
            return self.load(i).astype(np.float32)
        flow = self.flow(i, j)
        if flow is None:
            return self.load(i if share < 0.5 else j).astype(np.float32)
        old, new = self._moved(i, flow[0], share), self._moved(j, flow[1], 1 - share)
        return old * np.float32(1 - share) + new * np.float32(share)

    def moment(self, spec: dict, k: float) -> np.ndarray:
        """What the open shutter sees in frame k of the film."""
        where = source_frame(spec, k)
        if spec["laju"] <= ambang.FAST_FOOTAGE or spec["draf"]:
            return self.at(where)
        reach = spec["laju"] * spec["fps_sumber"] * ambang.SHUTTER
        return sum(self.at(where + reach * o) for o in (-0.4, -0.2, 0, 0.2, 0.4)) / 5


# --- people -------------------------------------------------------------------------------


def code(parts) -> str:
    return hashlib.sha1(json.dumps(parts, sort_keys=True).encode()).hexdigest()[:16]


def track_path(project: Path, spec: dict) -> Path:
    keys = ("versi", "sha", "masuk", "laju", "lewati", "jumlah", "seluruh", "fps")
    keys += ("besar", "fokus", "warna", "warna_klip", "lut")
    keys += ("tegak",) if "tegak" in spec else ()
    # A half-size draft follows the same head, so only the shape of the picture counts.
    shape = round(spec["ukuran"][0] / spec["ukuran"][1], 3)
    name = f"kepala-{code([shape, *(spec[k] for k in keys)])}.npz"
    return project / "edit" / "bagian" / name


def track(project: Path, spec: dict) -> None:
    """Follow the speaker through one stretch and keep the result beside the segments."""
    target = track_path(project, spec)
    if target.exists():
        return
    width, height = spec["ukuran"]
    size = (ambang.TRACK_WIDTH, round(ambang.TRACK_WIDTH * height / width / 2) * 2)
    tail = ambang.MELT_SECONDS * spec["fps"]
    first = max(0, int(source_frame(spec, 0)) - 1)
    count = int(np.ceil(source_frame(spec, spec["jumlah"] + tail))) + 2 - first
    frames = [
        cv2.imencode(".jpg", f, [cv2.IMWRITE_JPEG_QUALITY, 95])[1]
        for f in decode(project, spec, first, count, size)
    ]
    found = None
    if frames:
        found = orang.follow(
            lambda i: cv2.imdecode(frames[i], cv2.IMREAD_COLOR),
            len(frames),
            spec["fps_sumber"],
            size,
        )
    part = target.with_name("sebagian-" + target.name)
    if found:
        np.savez_compressed(part, **found | {"frame": found["frame"] + first})
    else:
        np.savez_compressed(part, frame=np.zeros(0))
    part.replace(target)


def follow_people(project: Path, people: list[dict], log) -> None:
    """Find the speaker in every stretch that was not followed before."""
    missing = {track_path(project, s): s for s in people}
    missing = [s for path, s in missing.items() if not path.exists()]
    if not missing:
        return
    # Fetched here once, so the workers never race for it.
    orang.model_path()
    log(f"  mencari pembicara di {len(missing)} bagian")
    (project / "edit" / "bagian").mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(max(1, min(3, (os.cpu_count() or 4) // 4))) as pool:
        for _ in pool.map(track, [project] * len(missing), missing):
            pass


def speaker_of(project: Path, spec: dict) -> "Speaker | None":
    with np.load(track_path(project, spec)) as saved:
        data = {key: saved[key] for key in saved.files}
    if not len(data["frame"]):
        return None
    scale = spec["ukuran"][0] / ambang.TRACK_WIDTH
    return Speaker(spec, data | {k: data[k] * scale for k in ("kepala", "kotak", "sisi", "lebar")})


class Speaker:
    def __init__(self, spec: dict, data: dict):
        self.spec, self.data = spec, data
        steps = np.median(np.diff(data["frame"])) if len(data["frame"]) > 1 else 1
        pace = spec["fps_sumber"] / max(steps, 1)
        self.near = data["kepala"][:, :2]
        self.tall = ambang.HEAD_TALL * float(data["kepala"][0, 2])
        self.slow = orang.smooth(self.near, 0.4 * pace)

    def _between(self, values: np.ndarray, position: float) -> np.ndarray:
        return np.array([np.interp(position, self.data["frame"], c) for c in values.T])

    def head(self, position: float) -> np.ndarray:
        return self._between(self.near, position)

    def width(self, position: float) -> float:
        return float(np.interp(position, self.data["frame"], self.data["lebar"]))

    def focus(self, position: float) -> np.ndarray:
        return self._between(self.slow, position)

    def cover(self, position: float, view: np.ndarray, size: tuple[int, int]) -> np.ndarray:
        """The speaker's shape in the finished picture, 0 to 1."""
        frames = self.data["frame"]
        j = int(np.clip(np.searchsorted(frames, position, "right") - 1, 0, len(frames) - 1))
        after = min(j + 1, len(frames) - 1)
        span = frames[after] - frames[j]
        share = float(np.clip((position - frames[j]) / span, 0, 1)) if span else 0.0
        result = np.zeros(size[::-1], np.float32)
        unit = float(self.data["sisi"]) / orang.SIDE
        for n, part in ((j, 1 - share), (after, share)):
            if part < 0.02:
                continue
            left, top = self.data["kotak"][n]
            place = view @ np.array([[unit, 0, left], [0, unit, top], [0, 0, 1]])
            shape = self.data["topeng"][n].astype(np.float32) / 255
            result += part * cv2.warpAffine(shape, place.astype(np.float32), size)
        # A firm edge keeps letters from showing through the hair.
        return np.clip((result - 0.25) / 0.5, 0, 1)


# --- one finished frame -------------------------------------------------------------------


def _settle(u: float) -> float:
    return 1 - (1 - min(max(u, 0.0), 1.0)) ** 3


@lru_cache(2)
def _shade(width: int, height: int) -> tuple[np.ndarray, np.ndarray]:
    down, across = np.mgrid[0:height, 0:width].astype(np.float32)
    far = np.hypot((across - width / 2) / (width * 0.95), (down - height / 2) / (height * 0.62))
    edge = np.clip(1 - 0.62 * np.clip(far - 0.42, 0, 2) ** 1.35, 0.3, 1)[..., None]
    top = (1 - 0.20 * np.clip(1 - down / (height * 0.42), 0, 1) ** 0.8)[..., None]
    return edge, top


TONES = np.interp(np.arange(256), [0, 18, 64, 128, 196, 255], [0, 8, 50, 122, 204, 250])


def grade(image: np.ndarray, spec: dict) -> np.ndarray:
    height, width = image.shape[:2]
    edge, top = _shade(width, height)
    if spec["hitam_putih"]:
        grey = image @ np.array([0.10, 0.55, 0.35], np.float32)
        grey = np.clip((grey - 122) * 1.45 + 112, 0, 255)
        if spec["warna_kunci"]:
            # Pale key words have to read over white walls and dark cupboards alike.
            grey = grey * ambang.KEY_DIM_BW
        return np.repeat(grey[..., None], 3, 2) * edge
    cool = np.clip(image * np.array([1.05, 1.0, 0.955], np.float32), 0, 255)
    toned = TONES.astype(np.float32)[cool.astype(np.uint8)]
    light = toned.mean(axis=2, keepdims=True)
    toned = light + (toned - light) * (1.0 if spec["bicara"] else 1.12)
    return toned * edge * (top if spec["bicara"] else 1)


def smear(image: np.ndarray, growth: float, centre: tuple[float, float]) -> np.ndarray:
    """Shutter blur of the zoom: every point travels along its own line to the centre."""
    if abs(growth) < 0.0015:
        return image
    count = int(np.clip(abs(growth) * 225, 3, 26))
    total = np.zeros_like(image)
    size = (image.shape[1], image.shape[0])
    for i in range(count):
        scale = float(np.exp(growth * ((i + 0.5) / count - 0.5)))
        turn = cv2.getRotationMatrix2D(centre, 0, scale)
        total += cv2.warpAffine(image, turn, size, borderMode=cv2.BORDER_REFLECT)
    return total / count


def travel(stack: dict, word: dict, beside: bool, t: float) -> tuple[float, float, float, float]:
    """Sideways and upward offset, size and opacity of one word at a moment."""
    since = max(t - word["mulai"] + 0.02, 0)
    arrived = 1.0 if stack["tukar"] else _settle(since / 0.28)
    shift, lift, grow = 0.0, 0.0, 1.0
    if stack["tukar"]:
        grow = 1.10 - 0.10 * _settle(since / 0.18)
    elif not stack["kecil"] and beside:
        shift = (1 - arrived) * 150
    elif not stack["kecil"]:
        lift = (1 - arrived) * 80
    gone = 0.0 if stack["putus"] else min(max((t - stack["selesai"] + 0.04) / 0.13, 0), 1)
    lift -= gone**2 * 70 if not stack["kecil"] else 0
    return shift, lift, grow, min(1.0, arrived * 1.05) * (1 - gone)


class Shot:
    """One stretch of film, ready to be drawn at any of its frames."""

    def __init__(self, project: Path, spec: dict, first: int, last: int):
        self.spec = spec
        self.footage = Footage(project, spec, source_frame(spec, first), source_frame(spec, last))
        self.speaker = speaker_of(project, spec) if spec["bicara"] else None

    def _place(self, stack: dict) -> tuple[float, float | None, float]:
        """Scale of a stack, its height when not behind the head, and the zoom it was set for."""
        spec = self.spec
        width, height = spec["ukuran"]
        unit = min(width, height) / 1080
        moment = (stack["isi"][-1]["mulai"] + stack["selesai"]) / 2
        zoom = float(np.exp(log_zoom(spec, moment, joins=False)))
        if stack["kecil"]:
            return unit, height * ambang.CAPTION_POSITION, zoom
        if not self.speaker:
            return min(unit, 0.5 * height / stack["tinggi"]), height * 0.52, zoom
        where = source_frame(spec, moment * spec["fps"])
        focus, head = self.speaker.focus(where), self.speaker.head(where)
        top = head[1] * zoom - (zoom - 1) * focus[1]
        room = top + ambang.HEAD_DIP * unit - ambang.SAFE_TOP * height
        scale = min(1.0, room / (stack["tinggi"] * unit))
        if scale >= ambang.STACK_MIN_SCALE:
            return unit * scale, None, zoom
        # No room above the head: in front of the chest, clear of the face.
        lowest = ambang.SAFE_BOTTOM * height
        room = lowest - (top + self.speaker.tall * zoom + ambang.STACK_MARGIN * unit)
        scale = min(1.0, max(room / (stack["tinggi"] * unit), ambang.STACK_LEAST_SCALE))
        return unit * scale, lowest, zoom

    def _leans(self, stack: dict) -> bool:
        """Whether the head is on the right half of the picture when the stack is read."""
        moment = (stack["isi"][-1]["mulai"] + stack["selesai"]) / 2
        head = self.speaker.head(source_frame(self.spec, moment * self.spec["fps"]))
        return bool(head[0] > self.spec["ukuran"][0] / 2)

    def write(self, image: np.ndarray, t: float, zoom: float, head, hold) -> None:
        width, height = self.spec["ukuran"]
        usual = ambang.KEY_COLOUR_BW if self.spec["hitam_putih"] else ambang.KEY_COLOUR
        colour = self.spec["warna_kunci"] or usual
        if self.spec["warna_kunci"] and self.spec["hitam_putih"]:
            # A deep colour sinks into a grey picture, so it is lifted towards white.
            parts = [int(colour[i : i + 2], 16) for i in (0, 2, 4)]
            colour = "".join(f"{round(v + (255 - v) * ambang.KEY_LIFT_BW):02X}" for v in parts)
        for stack in self.spec["tumpukan"]:
            end = stack["selesai"]
            if t < stack["mulai"] - 0.021 or t >= end + (0 if stack["putus"] else 0.14):
                continue
            size, y, set_for = self._place(stack)
            behind = y is None
            size *= zoom / set_for
            if behind:
                x = width / 2 + (head[0] - width / 2) * 0.45
                y = head[1] + ambang.HEAD_DIP * size
            else:
                x = width / 2
            # The row beside the head takes the side the head leaves free.
            turn = -1 if behind and self._leans(stack) else 1
            across = [i["x"] * (turn if i["samping"] else 1) for i in stack["isi"]]
            half = [i["lebar"] / 2 for i in stack["isi"]]
            left = x + min(a - h for a, h in zip(across, half, strict=True)) * size
            right = x + max(a + h for a, h in zip(across, half, strict=True)) * size
            margin = ambang.STACK_MARGIN * min(width, height) / 1080
            if right - left < width - 2 * margin:
                x += max(0, margin - left) - max(0, right - (width - margin))
            else:
                x += (width - left - right) / 2
            for n, word in enumerate(stack["isi"]):
                since = t - word["mulai"] + 0.02
                if since < 0:
                    continue
                drawn = tumpukan.sprite(word["teks"], word["gaya"], word["ukuran"], colour)
                beside = bool(n) and stack["isi"][n - 1]["y"] == word["y"]
                moving = since < 0.32 or t > end - 0.06
                count = ambang.WORD_MOMENTS if moving and not self.spec["draf"] else 1
                clean, total = image.copy(), np.zeros_like(image)
                for i in range(count):
                    # The shutter is open around the frame, so a moving word is drawn along its way.
                    now = t + ambang.SHUTTER * ((i + 0.5) / count - 0.5)
                    shift, lift, grow, shown = travel(stack, word, beside, now)
                    canvas = clean.copy()
                    tumpukan.put(
                        canvas,
                        drawn,
                        x + (across[n] + shift) * size,
                        y - (word["y"] + lift) * size,
                        size * grow,
                        shown,
                        hold if behind else None,
                    )
                    total += canvas
                image[:] = total / count

    def draw(self, k: float) -> np.ndarray:
        spec, t = self.spec, k / self.spec["fps"]
        width, height = spec["ukuran"]
        where = source_frame(spec, k)
        raw = self.footage.moment(spec, k)
        zoom = float(np.exp(log_zoom(spec, t)))
        focus = (width * MIDDLE[0], height * MIDDLE[1])
        if self.speaker:
            focus = tuple(map(float, self.speaker.focus(where)))
        left, top = (zoom - 1) * focus[0], (zoom - 1) * focus[1]
        view = np.array([[zoom, 0, -left], [0, zoom, -top]])
        scale = width / raw.shape[1]
        place = np.float32([[scale * zoom, 0, -left], [0, scale * zoom, -top]])
        image = cv2.warpAffine(
            raw, place, (width, height), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT
        )
        image = image.astype(np.float32)
        if not spec["grafis"]:
            # Enlarged footage needs its edges back; sharp footage only a touch.
            crisp = 0.55 if scale > 1.1 else 0.2
            sharp = image + crisp * (image - cv2.GaussianBlur(image, (0, 0), 2.2))
            image = grade(np.clip(sharp, 0, 255), spec).astype(np.float32)
        head = hold = None
        if self.speaker and spec["tumpukan"]:
            near = self.speaker.head(where)
            head = (near[0] * zoom - left, near[1] * zoom - top)
            hold = self.speaker.cover(where, view, (width, height))
        self.write(image, t, zoom, head, hold)
        speed = (log_zoom(spec, t + 0.004) - log_zoom(spec, t - 0.004)) / 0.008
        if not spec["draf"]:
            image = smear(image, speed * ambang.SHUTTER, focus)
        if spec["gelap"]:
            left_over = (spec["jumlah"] - k) / spec["fps"]
            image *= min(max(left_over / spec["gelap"], 0), 1)
        return image


def melted(old: np.ndarray, new: np.ndarray, t: float) -> np.ndarray:
    """The old picture, still moving, burns into the new one with a warm light leak."""
    share = min(max(t / ambang.MELT_SECONDS, 0), 1)
    share = share * share * (3 - 2 * share)
    mixed = new * share + old * (1 - share)
    height, width = new.shape[:2]
    down, across = np.mgrid[0:height, 0:width].astype(np.float32)
    far = np.hypot((across - width * 0.95) / width, (down - height * 0.2) / height)
    glow = np.clip(1.15 - far, 0, 1)[..., None]
    heat = np.sin(np.pi * min(1, (t + 0.03) / (ambang.MELT_SECONDS + 0.06)))
    warm = np.array([55, 90, 232], np.float32) / 255
    return 255 - (255 - mixed) * (1 - glow * heat * warm * 0.6)


def writer(target: Path, size: tuple[int, int], fps: float) -> list[str]:
    command = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24"]
    command += ["-s", f"{size[0]}x{size[1]}", "-r", str(fps), "-i", "-", "-vf"]
    command += ["scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264"]
    command += ["-preset", "veryfast", "-crf", "14", "-g", "1", "-threads", "1"]
    return [*command, *COLOUR, str(target)]


def draw_steady(project: Path, spec: dict, target: Path) -> None:
    """One shot at the film's frame rate, with the moments between its frames rebuilt."""
    cv2.setNumThreads(1)
    part = target.with_name("sebagian-" + target.name)
    command = writer(part, tuple(spec["ukuran"]), spec["fps"])
    with subprocess.Popen(command, stdin=subprocess.PIPE) as process:
        for first in range(0, spec["jumlah"], CHUNK):
            last = min(first + CHUNK, spec["jumlah"])
            footage = Footage(project, spec, source_frame(spec, first), source_frame(spec, last))
            for k in range(first, last):
                image = np.clip(footage.moment(spec, k), 0, 255).astype(np.uint8)
                process.stdin.write(image.tobytes())
        process.stdin.close()
        if process.wait():
            raise Gagal(f"Menyamakan gerak {spec['sumber']} gagal. Pesan ffmpeg ada di atas.")
    part.replace(target)


def draw_chunk(project: Path, spec: dict, first: int, last: int, target: Path) -> None:
    """Frames first to last of one stretch as an all-keyframe file."""
    cv2.setNumThreads(1)
    fps, (width, height) = spec["fps"], spec["ukuran"]
    shot = Shot(project, spec, first, last)
    melt = round(ambang.MELT_SECONDS * fps) if spec.get("sebelum") and first == 0 else 0
    old = None
    if melt:
        before = spec["sebelum"]
        old = Shot(project, before, before["jumlah"], before["jumlah"] + melt)
    part = target.with_name("sebagian-" + target.name)
    with subprocess.Popen(writer(part, (width, height), fps), stdin=subprocess.PIPE) as process:
        for k in range(first, last):
            image = shot.draw(k)
            if old and k < melt:
                image = melted(old.draw(old.spec["jumlah"] + k), image, k / fps)
            process.stdin.write(np.clip(image, 0, 255).astype(np.uint8).tobytes())
        process.stdin.close()
        if process.wait():
            raise Gagal(f"Menggambar {spec['sumber']} gagal. Pesan ffmpeg ada di atas.")
    part.replace(target)


def pieces(project: Path, plan: dict, clips: dict, looks, groups: list[dict], log) -> list[tuple]:
    """(file, first frame, frame count) in playing order, drawing only what is not there yet."""
    folder = project / "edit" / "bagian"
    folder.mkdir(parents=True, exist_ok=True)
    specs = describe(project, plan, clips, looks, groups)
    # Keyed by file, because one shot used twice is drawn once.
    done, jobs = [], {}
    for spec in specs:
        for first in range(0, spec["jumlah"], ambang.CHUNK_FRAMES):
            last = min(first + ambang.CHUNK_FRAMES, spec["jumlah"])
            target = folder / f"{code([spec, first, last])}.mp4"
            done.append((target, 0, last - first))
            if not target.exists():
                jobs[target] = (project, spec, first, last, target)
    cores = os.cpu_count() or 4
    follow_people(project, [s for s in specs if s["bicara"]], log)
    if jobs:
        log(f"  menggambar {len(jobs)} bagian")
        with ProcessPoolExecutor(max(1, cores * 2 // 3)) as pool:
            waiting = [pool.submit(draw_chunk, *job) for job in jobs.values()]
            for n, one in enumerate(waiting, 1):
                one.result()
                log(f"  bagian {n}/{len(jobs)}")
    return done
