"""Where the speaker is in every frame, so words can stand behind their head (AC-35)."""

import hashlib
import urllib.request
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np

from . import ambang
from .alat import Gagal, home

MODEL = "u2net_human_seg.onnx"
ADDRESS = f"https://github.com/danielgatis/rembg/releases/download/v0.0.0/{MODEL}"
DIGEST = "c09ddc2e0104f800e3e1bb4652583d1f"
SIDE = 320
# Raised when cut-outs would come out different, so old ones are made again
VERSION = 1


def model_path() -> Path:
    """The cut-out model, fetched once and checked against its published digest."""
    target = home() / "model" / MODEL
    if target.exists():
        return target
    target.parent.mkdir(parents=True, exist_ok=True)
    part = target.with_suffix(".unduh")
    print(f"Mengunduh model pemotong orang (176 MB) dari {ADDRESS}", flush=True)
    digest = hashlib.md5(usedforsecurity=False)
    try:
        with urllib.request.urlopen(ADDRESS, timeout=60) as reply, part.open("wb") as handle:
            while chunk := reply.read(1 << 20):
                handle.write(chunk)
                digest.update(chunk)
    except OSError as error:
        raise Gagal(f"Model pemotong orang gagal diunduh ({error}). Jalankan lagi.") from error
    if digest.hexdigest() != DIGEST:
        part.unlink()
        raise Gagal("Model pemotong orang rusak saat diunduh. Jalankan lagi.")
    part.replace(target)
    return target


@lru_cache(1)
def _session():
    import onnxruntime

    options = onnxruntime.SessionOptions()
    # Several stretches are followed at once, and each would otherwise claim every core.
    options.intra_op_num_threads = ambang.TRACK_THREADS
    return onnxruntime.InferenceSession(
        str(model_path()), options, providers=["CPUExecutionProvider"]
    )


def cut_out(image: np.ndarray) -> np.ndarray:
    """How much each pixel of a BGR picture belongs to a person, 0 to 1, at SIDE x SIDE."""
    small = cv2.resize(image, (SIDE, SIDE), interpolation=cv2.INTER_AREA)[..., ::-1]
    data = small.astype(np.float32) / max(int(small.max()), 1)
    data = (data - (0.485, 0.456, 0.406)) / (0.229, 0.224, 0.225)
    session = _session()
    name = session.get_inputs()[0].name
    batch = data.transpose(2, 0, 1)[None].astype(np.float32)
    return np.clip(session.run(None, {name: batch})[0][0, 0], 0, 1)


def head(mask: np.ndarray) -> tuple[float, float, float] | None:
    """Middle, top and width of the head as shares of the picture, from a whole-frame mask."""
    count, labels, stats, _ = cv2.connectedComponentsWithStats((mask > 0.5).astype(np.uint8))
    if count < 2:
        return None
    best = 1 + int(np.argmax(stats[1:, 4]))
    if stats[best, 4] < ambang.PERSON_MIN_SHARE * mask.size:
        return None
    body = labels == best
    middle = np.median(np.nonzero(body)[1])
    widest = np.percentile(np.nonzero(body)[1], 90) - np.percentile(np.nonzero(body)[1], 10)
    # A raised hand can be higher than the head, but not over the middle of the body.
    near = np.abs(np.arange(mask.shape[1]) - middle) <= max(widest * 0.35, 3)
    rows = np.flatnonzero((body & near).sum(axis=1) >= 2)
    top, size = rows[0], max(widest * 0.5, 4.0)
    for _ in range(6):
        upper = body[top : top + max(3, round(size * 1.2))]
        size = max(float(np.median(upper.sum(axis=1))), 4.0)
    centre = np.median(np.nonzero(body[top : top + max(3, round(size))])[1])
    height, width = mask.shape
    return float(centre / width), float(top / height), float(size / width)


def _spread(image: np.ndarray, known: np.ndarray, sigmas: tuple) -> np.ndarray:
    """Colours carried outwards from where they are known, nearest first."""
    result = np.zeros_like(image)
    left = np.ones(known.shape, np.float32)
    for sigma in sigmas:
        weight = cv2.GaussianBlur(known, (0, 0), sigma)
        colour = cv2.GaussianBlur(image * known[..., None], (0, 0), sigma)
        colour /= np.maximum(weight, 1e-5)[..., None]
        share = np.clip(weight / 0.12, 0, 1) * left
        result += colour * share[..., None]
        left = left - share
    return result + colour * left[..., None]


def lifted(image: np.ndarray, quick=False) -> np.ndarray:
    """The people of a BGR picture on a transparent ground, with clean edges, as BGRA.

    An edge pixel mixes person and background. Its share is solved from the colours on both
    sides, so no light of the old background comes along in front of new words.
    """
    height, width = image.shape[:2]
    mask = cv2.resize(cut_out(image), (width, height), interpolation=cv2.INTER_CUBIC)
    mask = np.clip((mask - 0.15) / 0.7, 0, 1).astype(np.float32)
    if quick:
        return np.dstack([image, (np.clip(mask, 0, 1) * 255).astype(np.uint8)])
    unit = min(width, height) / 1080

    def disc(size: float):
        side = max(3, round(size * unit) | 1)
        return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (side, side))

    def soft(values, sigma: float):
        return cv2.GaussianBlur(values, (0, 0), max(sigma * unit, 0.3))

    full = image.astype(np.float32) / 255
    # Dark hair can have the wall's colour, so the shape decides and pixels refine a thin rim.
    shape = (soft(mask, 3) > 0.5).astype(np.uint8)
    shape = cv2.morphologyEx(shape, cv2.MORPH_CLOSE, disc(25))
    inside = cv2.erode(shape, disc(17)).astype(np.float32)
    outside = 1 - cv2.dilate(shape, disc(13)).astype(np.float32)
    core = cv2.erode(shape, disc(13)).astype(np.float32)
    person = _spread(full, core, tuple(s * unit for s in (4, 10, 24)))
    behind = _spread(full, outside, tuple(s * unit for s in (5, 12, 28)))
    apart = person - behind
    distance = (apart * apart).sum(axis=2)
    solved = ((full - behind) * apart).sum(axis=2) / (distance + 0.003)
    sure = np.clip((distance - 0.02) / 0.06, 0, 1)
    outline = soft(shape.astype(np.float32), 2.2)
    alpha = np.clip((solved - 0.08) / 0.84, 0, 1) * 0.6 + outline * 0.4
    alpha = alpha * sure + outline * (1 - sure)
    alpha = np.maximum(alpha, soft(inside, 2.5)) * (1 - soft(outside, 2))
    alpha = np.clip(soft(alpha, 0.8), 0, 1)[..., None]
    own = np.clip((full - (1 - alpha) * behind) / np.maximum(alpha, 0.05), 0, 1)
    trust = np.clip((alpha - 0.5) / 0.45, 0, 1)
    colour = own * trust + person * (1 - trust)
    return (np.dstack([colour, alpha]) * 255 + 0.5).astype(np.uint8)


def smooth(values: np.ndarray, sigma: float) -> np.ndarray:
    """Gaussian over time for every column, holding the ends."""
    reach = max(1, round(3 * sigma))
    kernel = np.exp(-0.5 * (np.arange(-reach, reach + 1) / max(sigma, 1e-3)) ** 2)
    padded = np.pad(values, ((reach, reach), (0, 0)), mode="edge")
    columns = [np.convolve(c, kernel / kernel.sum(), "valid") for c in padded.T]
    return np.stack(columns, axis=1)


def median(values: np.ndarray, reach: int) -> np.ndarray:
    spans = (values[max(0, i - reach) : i + reach + 1] for i in range(len(values)))
    return np.array([np.median(s, axis=0) for s in spans])


def follow(load, count: int, fps: float, size: tuple[int, int]) -> dict | None:
    """Head place and mask over one stretch of film; None when nobody is in the picture.

    `load(i)` gives frame i as BGR and `size` is its (width, height). A first look at whole
    frames finds the person; a second look at a square around them gives the hair its edge.
    """
    width, height = size
    step = max(1, round(ambang.LOCATE_SECONDS * fps))
    looks = sorted({*range(0, count, step), count - 1})
    found = [(i, head(cut_out(load(i)))) for i in looks]
    seen = [(i, h) for i, h in found if h]
    if len(seen) < 0.6 * len(found):
        return None
    at = np.array([i for i, _ in seen], float)
    spots = median(np.array([h for _, h in seen]) * (width, height, width), 1)
    stride = max(1, round(fps / ambang.HEAD_FPS))
    frames = np.array(sorted({*range(0, count, stride), count - 1}))
    guess = np.stack([np.interp(frames, at, column) for column in spots.T], axis=1)
    side = float(np.clip(np.median(guess[:, 2]) * 3.4, 48, max(size)))
    boxes, masks, heads = [], [], []
    for i, (x, y, _) in zip(frames, guess, strict=True):
        left, top = x - side / 2, y - side * 0.28
        place = np.float32([[SIDE / side, 0, -left * SIDE / side], [0, SIDE / side, 0]])
        place[1, 2] = -top * SIDE / side
        crop = cv2.warpAffine(
            load(int(i)), place, (SIDE, SIDE), flags=cv2.INTER_AREA, borderMode=cv2.BORDER_REFLECT
        )
        mask = cut_out(crop)
        spot = head(mask)
        x2, y2 = (left + spot[0] * side, top + spot[1] * side) if spot else (x, y)
        boxes.append((left, top))
        masks.append((mask * 255).astype(np.uint8))
        heads.append((x2, y2, side / 3.4))
    pace = fps / stride
    return {
        "frame": frames,
        "kepala": smooth(median(np.array(heads), 3), 0.15 * pace),
        "kotak": np.array(boxes),
        "sisi": side,
        "lebar": smooth(median(guess[:, 2:], 3), 0.3 * pace)[:, 0],
        "topeng": np.array(masks),
    }
