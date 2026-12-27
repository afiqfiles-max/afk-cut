"""Estimate where on-screen text sits and how long it is, without reading it."""

import cv2
import numpy as np


def text_boxes(gray: np.ndarray) -> list[tuple[int, int, int, int]]:
    """Wide, stroke-dense regions with near-white ink: subtitles and titles."""
    height, width = gray.shape
    edges = cv2.morphologyEx(gray, cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8))
    strokes = ((edges > 90) & (cv2.dilate(gray, np.ones((3, 3), np.uint8)) > 200)).astype(np.uint8)
    joined = cv2.morphologyEx(strokes, cv2.MORPH_CLOSE, np.ones((3, max(9, width // 25)), np.uint8))
    outlines, _ = cv2.findContours(joined, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    boxes = []
    for outline in outlines:
        x, y, w, h = cv2.boundingRect(outline)
        density = strokes[y : y + h, x : x + w].mean()
        if w > 2.5 * h and 0.02 * height < h < 0.2 * height and w > 0.08 * width:
            if 0.25 < density < 0.95:
                boxes.append((x, y, w, h))
    return boxes


def measure(looks: list[tuple[int, np.ndarray]]) -> dict:
    """Share of time with text, its height on screen, and characters per line."""
    seen, previous = [], []
    for _, gray in looks:
        boxes = text_boxes(gray)
        # Real captions hold still between two looks; scene texture rarely does.
        steady = [b for b in boxes if any(np.abs(np.subtract(b, p)).max() < 6 for p in previous)]
        previous = boxes
        if steady:
            seen.append((gray.shape, steady))
    if not seen:
        return {"teks_porsi": 0.0, "teks_posisi": None, "teks_huruf": None}
    middle = [(y + h / 2) / shape[0] for shape, boxes in seen for _, y, _, h in boxes]
    # Capital height is about 0.7 em and an average letter about 0.5 em wide.
    letters = [w / (h / 0.7 * 0.5) for _, boxes in seen for _, _, w, h in boxes]
    return {
        "teks_porsi": round(len(seen) / len(looks), 2),
        "teks_posisi": round(float(np.median(middle)), 2),
        "teks_huruf": round(float(np.median(letters))),
    }
