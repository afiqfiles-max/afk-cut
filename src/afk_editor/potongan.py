"""Find hard cuts, softer transitions and zooms in a finished video."""

from pathlib import Path

import cv2
import numpy as np

from . import ambang, media

THUMB = 64


def scan(path: Path, info: dict) -> dict:
    """One decode pass: per-frame change, small thumbnails and sparse larger frames."""
    width, height = media.fit(info["ukuran"], 320, 320)
    small = media.fit(info["ukuran"], THUMB, THUMB)
    every = max(1, round(info["fps"] / ambang.ZOOM_FPS))
    change, thumbs, looks, previous = [], [], [], None
    light, colour = [], []
    for index, frame in enumerate(media.frames(path, info["fps"], width, height)):
        half = cv2.resize(frame, (width // 2, height // 2), interpolation=cv2.INTER_AREA)
        tone = cv2.cvtColor(half, cv2.COLOR_RGB2YCrCb).astype(np.int16)
        change.append(0.0 if previous is None else float(np.abs(tone - previous).mean()))
        previous = tone
        thumbs.append(cv2.resize(frame, small, interpolation=cv2.INTER_AREA))
        if index % every == 0:
            looks.append((index, cv2.cvtColor(frame, cv2.COLOR_RGB2GRAY)))
            light.append(float(tone[..., 0].mean()))
            colour.append(float(cv2.cvtColor(half, cv2.COLOR_RGB2HSV)[..., 1].mean()))
    return {
        "fps": info["fps"],
        "change": np.array(change),
        "thumbs": np.array(thumbs, np.float32),
        "looks": looks,
        "terang": np.array(light),
        "saturasi": np.array(colour),
    }


def _colour_jumps(thumbs: np.ndarray) -> np.ndarray:
    """Per-frame change of the colour make-up, which camera movement barely touches."""
    bins = np.clip(thumbs, 0, 255).astype(np.int64) // 32
    codes = (bins[..., 0] * 64 + bins[..., 1] * 8 + bins[..., 2]).reshape(len(thumbs), -1)
    counts = np.stack([np.bincount(c, minlength=512) for c in codes]) / codes.shape[1]
    counts = counts.reshape(-1, 8, 8, 8)
    for axis in (1, 2, 3):
        # Shared with the next bins, so a slow change of light is not a jump.
        sides = np.roll(counts, 1, axis) + np.roll(counts, -1, axis)
        counts = counts * 0.5 + sides * 0.25
    counts = counts.reshape(len(counts), -1)
    return np.r_[0.0, np.abs(np.diff(counts, axis=0)).sum(axis=1) / 2]


def _spikes(change: np.ndarray, colour: np.ndarray, fps: float) -> list[int]:
    reach = max(ambang.CUT_NEIGHBOURS, round(ambang.CUT_NEIGHBOUR_SECONDS * fps))
    found = []
    for i in range(1, len(change)):
        if change[i] < ambang.CUT_MIN_CHANGE:
            continue
        around = np.r_[max(1, i - reach) : i, i + 1 : min(len(change), i + 1 + reach)]
        # Low-rate footage in a faster file repeats frames; those say nothing about motion.
        fresh = around[change[around] > ambang.DUPLICATE_SHARE * change[i]]
        if len(fresh) > 1:
            around = fresh
        # The median ignores one neighbouring spike, so a two-frame flash is still seen.
        usual = np.median(change[around]) if len(around) else 0
        sharp = change[i] > ambang.CUT_RATIO * max(usual, 0.5)
        # In a fast montage both shots move, so the picture change alone hardly stands out.
        recoloured = (
            colour[i] > ambang.CUT_COLOUR
            and colour[i] > ambang.CUT_COLOUR_RATIO * (np.median(colour[around]) if usual else 0)
            and change[i] > ambang.CUT_MOVING_RATIO * usual
        )
        if sharp or recoloured:
            found.append(i)
    return found


def cuts_and_transitions(seen: dict) -> tuple[list[int], list[int]]:
    """Frame numbers of hard cuts (first frame of the new shot) and of softer transitions."""
    fps, thumbs = seen["fps"], seen["thumbs"]
    groups: list[list[int]] = []
    for spike in _spikes(seen["change"], _colour_jumps(thumbs), fps):
        near = groups and spike - groups[-1][-1] <= ambang.CUT_CLUSTER_SECONDS * fps
        # A run of very short shots is several cuts, not one endless transition.
        if near and spike - groups[-1][0] <= ambang.TRANSITION_SECONDS * fps:
            groups[-1].append(spike)
        else:
            groups.append([spike])
    cuts = [g[0] for g in groups if len(g) == 1]
    soft = [g[len(g) // 2] for g in groups if len(g) > 1]
    taken = np.zeros(len(thumbs), bool)
    for frame in cuts + soft:
        taken[frame] = True
    luma = thumbs.mean(axis=(1, 2, 3))
    blends = []
    for half in ambang.BLEND_HALF_SECONDS:
        k = max(2, round(half * fps))
        hits = []
        for t in range(2 * k, len(thumbs) - 2 * k):
            if taken[t - 2 * k : t + 2 * k + 1].any():
                continue
            before, after = thumbs[t - k], thumbs[t + k]
            gap = np.abs(before - after).mean()
            if gap < ambang.BLEND_MIN_CHANGE:
                continue
            off_line = np.abs(thumbs[t] - (before + after) / 2).mean()
            restless = max(
                np.abs(thumbs[t - 2 * k] - before).mean(), np.abs(thumbs[t + 2 * k] - after).mean()
            )
            dip = luma[t] < ambang.DIP_LUMA < min(luma[t - k], luma[t + k])
            blend = off_line < ambang.BLEND_MAX_ERROR * gap and restless < ambang.BLEND_STILL * gap
            if blend or dip:
                hits.append(t)
        # One lone match is coincidence in a pan; a dissolve holds over several frames.
        blends += [t for t in hits if {t - 1, t + 1} <= set(hits) or luma[t] < ambang.DIP_LUMA]
    for t in sorted(blends):
        if not soft or min(abs(t - s) for s in soft) > fps:
            soft.append(t)
    return cuts, sorted(soft)


def _scale(first: np.ndarray, second: np.ndarray) -> float | None:
    """Scale from one look to the next, when both show the same scene."""
    orb = cv2.ORB_create(400)
    (points_a, a), (points_b, b) = (orb.detectAndCompute(x, None) for x in (first, second))
    if a is None or b is None or min(len(a), len(b)) < 12:
        return None
    matches = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True).match(a, b)
    if len(matches) < 12:
        return None
    source = np.float32([points_a[m.queryIdx].pt for m in matches])
    target = np.float32([points_b[m.trainIdx].pt for m in matches])
    matrix, inliers = cv2.estimateAffinePartial2D(source, target, ransacReprojThreshold=2.0)
    if matrix is None or inliers.sum() < max(10, 0.4 * len(matches)):
        return None
    return float(np.hypot(matrix[0, 0], matrix[1, 0]))


def zooms(seen: dict) -> list[int]:
    """Frames where a push, pull or punch-in reaches the minimum scale change."""
    found, total = [], 1.0
    for (_, first), (frame, second) in zip(seen["looks"], seen["looks"][1:], strict=False):
        step = _scale(first, second)
        if step is None or abs(step - 1) < 0.002:
            total = 1.0
            continue
        moving = abs(total - 1) >= ambang.ZOOM_MIN_SCALE
        total *= step
        # Counted once per movement; the total resets when the picture rests or changes.
        if not moving and abs(total - 1) >= ambang.ZOOM_MIN_SCALE:
            found.append(frame)
    return found
