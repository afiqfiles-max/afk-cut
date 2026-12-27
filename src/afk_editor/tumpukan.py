"""Big words in stacks: when each one appears, where it sits, and how it is drawn (AC-35)."""

import sys
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from . import ambang, brief, subtitle
from .alat import Gagal, home

STYLES = ("kunci", "tegas", "biasa", "kuas")
CAPS = ("kunci", "tegas", "kuas")
FONTS = {
    "sans": ("Inter.woff2", "Inter*.ttf", "Inter*.otf", "Montserrat*.ttf"),
    "kuas": ("KaushanScript*.ttf", "KaushanScript*.otf"),
}
WEIGHTS = {"kunci": 900, "tegas": 900, "biasa": 680, "kecil": 640}
SPACING = {"kunci": -0.045, "tegas": -0.045, "biasa": -0.03, "kecil": -0.02, "kuas": 0.0}


def font_folders() -> list[Path]:
    user = Path.home()
    folders = [home() / "font"]
    if sys.platform == "win32":
        folders += [user / "AppData/Local/Microsoft/Windows/Fonts", Path("C:/Windows/Fonts")]
    elif sys.platform == "darwin":
        folders += [user / "Library/Fonts", Path("/Library/Fonts")]
    else:
        folders += [user / ".local/share/fonts", Path("/usr/share/fonts")]
    return [f for f in folders if f.is_dir()]


@lru_cache(4)
def font_file(kind: str) -> str:
    for pattern in FONTS[kind]:
        for folder in font_folders():
            if found := sorted(folder.rglob(pattern)):
                return str(found[0])
    name = {"sans": "Inter", "kuas": "Kaushan Script"}[kind]
    raise Gagal(f"Huruf {name} belum ada. Pasang dari Google Fonts (gratis), lalu jalankan lagi.")


@lru_cache(256)
def font(style: str, size: int):
    face = ImageFont.truetype(font_file("kuas" if style == "kuas" else "sans"), size)
    if style != "kuas":
        try:
            face.set_variation_by_axes([WEIGHTS[style]])
        except OSError:
            # A static font has one weight and is used as it is.
            return face
    return face


def spots(text: str, style: str, size: int) -> tuple[list[float], float]:
    """Where every letter starts, with the style's own spacing, and the total width."""
    face, tracking = font(style, size), SPACING[style] * size
    places = [0.0]
    for letter, after in zip(text, text[1:] + " ", strict=True):
        step = face.getlength(letter + after) - face.getlength(after)
        places.append(places[-1] + step + tracking)
    return places[:-1], places[-1] - tracking


def width_of(text: str, style: str, size: int) -> float:
    return spots(text, style, size)[1]


def _joined(text: str) -> str:
    return "".join(brief.plain(w) for w in text.split())


def _find(heard: list[str], goal: str, first: int) -> tuple[int, int] | None:
    """The words from `first` on that together are the goal, or None."""
    while first < len(heard) and not heard[first]:
        first += 1
    said, last = "", first
    while last < len(heard) and len(said) < len(goal):
        said += heard[last]
        last += 1
    return (first, last) if goal and said == goal else None


def _in_a_row(heard: list[str], goals: list[str], at: int) -> list[tuple[int, int]] | None:
    """The first place after `at` where all goals are said one right after the other."""
    for start in range(at, len(heard)):
        found, here = [], start
        for goal in goals:
            if not (span := _find(heard, goal, here)):
                break
            found.append(span)
            here = span[1]
        if len(found) == len(goals):
            return found
    return None


def match(plan: dict, words: list[dict], spelling: str) -> tuple[list[dict], list[str]]:
    """Every stack with the moment each of its words is spoken, and what does not fit.

    Stacks follow the speech, so each search goes on from the word where the last one ended.
    """
    spelled = brief.spell([w["kata"] for w in words], spelling)
    heard = [brief.plain(w) for w in spelled]
    groups, wrong, used, at = [], [], set(), 0
    for number, stack in enumerate(plan.get("teks_besar", []), 1):
        goals = [_joined(text) for text, _ in stack]
        spans = _in_a_row(heard, goals, at)
        if not spans:
            lost = [
                f"'{text}'"
                for (text, _), goal in zip(stack, goals, strict=True)
                if not _in_a_row(heard, [goal], at)
            ]
            wrong.append(
                f"Teks besar ke-{number}: {', '.join(lost)} tidak ditemukan di ucapan sesudah "
                "tumpukan sebelumnya. Tulis persis seperti yang diucapkan."
                if lost
                else f"Teks besar ke-{number}: ada kata lain yang terucap di antara barisnya. "
                "Masukkan kata itu, atau pecah tumpukannya."
            )
            continue
        at = spans[-1][1]
        items = []
        for (text, style), (first, last) in zip(stack, spans, strict=True):
            used |= set(range(first, last))
            items.append(
                {
                    "teks": text.upper() if style in CAPS else text,
                    "gaya": style,
                    "mulai": words[first]["mulai"],
                    "selesai": words[last - 1]["selesai"],
                }
            )
        groups.append({"isi": items, "kecil": False})
    if plan.get("teks") is not False:
        groups += _captions(words, spelled, used)
    groups.sort(key=lambda g: g["isi"][0]["mulai"])
    for group, after in zip(groups, [*groups[1:], None], strict=False):
        group["mulai"], last = group["isi"][0]["mulai"], group["isi"][-1]["selesai"]
        group["tukar"] = group.get("tukar", False)
        group["selesai"] = last + ambang.STACK_HOLD
        group["putus"] = False
        if after:
            begins = after["isi"][0]["mulai"]
            lone = len(after["isi"]) == 1 and after["isi"][0]["gaya"] == "kunci"
            # One key word straight after another takes its place, as a cut.
            after["tukar"] = lone and begins - last < ambang.SWAP_GAP
            # Small lines sit in one place, where a fade would mix two of them.
            both = group["kecil"] and after["kecil"] and group["selesai"] >= begins
            group["putus"] = after["tukar"] or both
            group["selesai"] = min(group["selesai"], begins)
    return groups, wrong


def _captions(words: list[dict], spelled: list[str], used: set[int]) -> list[dict]:
    """Speech no stack covers, as small lines.

    A word or two said in one breath with a stack only joins it to the next, and is left out.
    """
    found, run = [], []

    def touches(one: int, two: int) -> bool:
        near = 0 <= one and two < len(words) and (one in used or two in used)
        return near and words[two]["mulai"] - words[one]["selesai"] < ambang.CAPTION_GAP

    for i in range(len(words) + 1):
        more = i < len(words) and i not in used
        paused = run and more and words[i]["mulai"] - run[-1]["selesai"] >= ambang.CAPTION_GAP
        if more and not paused:
            run.append({**words[i], "kata": spelled[i]})
            continue
        spoken = [w for w in run if w["kata"]]
        joining = touches(i - len(run) - 1, i - len(run)) or touches(i - 1, i)
        if len(spoken) >= ambang.CAPTION_MIN_RUN or (spoken and not joining):
            for line in subtitle.captions(spoken, "", 2, ambang.CAPTION_LETTERS):
                text = " ".join(w["kata"] for w in line).strip(".,?!")
                one = {"teks": text, "gaya": "kecil", "mulai": line[0]["mulai"]}
                found.append({"isi": [{**one, "selesai": line[-1]["selesai"]}], "kecil": True})
        run = [{**words[i], "kata": spelled[i]}] if more else []
    return found


def lay_out(group: dict) -> dict:
    """Sizes and places of the words, in 1080-wide pixels around the stack's own origin.

    y counts up from the baseline of the lowest big row; x counts from the middle.
    """
    rows: list[list[dict]] = []
    for item in group["isi"]:
        style = item["gaya"]
        size = ambang.WORD_SIZES[style]
        most = ambang.WORD_WIDTHS.get(style, ambang.ROW_WIDTH)
        size = int(min(size, size * most / width_of(item["teks"], style, size)))
        word = {**item, "ukuran": size, "lebar": width_of(item["teks"], style, size)}
        big = style in ambang.WORD_WIDTHS
        row = rows[-1] if rows else None
        if row and not big and row[0]["gaya"] not in ambang.WORD_WIDTHS:
            gap = 24
            if sum(w["lebar"] + gap for w in row) + word["lebar"] <= ambang.ROW_WIDTH:
                row.append(word)
                continue
        rows.append([word])
    heights = [max(w["ukuran"] for w in row) for row in rows]
    last = len(rows) - 1
    base = [0.0] * len(rows)
    for n in range(last - 1, -1, -1):
        hangs = any(set(w["teks"]) & set("gjpqy") for w in rows[n])
        base[n] = base[n + 1] + 0.73 * heights[n + 1] + 34 + (0.12 * heights[n] if hangs else 0)
    widest = max(sum(w["lebar"] for w in row) + 24 * (len(row) - 1) for row in rows)
    placed, side = [], -1
    for n, row in enumerate(rows):
        wide = sum(w["lebar"] for w in row) + 24 * (len(row) - 1)
        small, shift = row[0]["gaya"] not in ambang.WORD_WIDTHS, 0.0
        # A plain last row would vanish behind the head, so it goes all the way to one side.
        plain = all(w["gaya"] == "biasa" for w in row)
        beside = plain and n == last and last > 0
        if beside:
            shift = max((widest - wide) / 2, ambang.HEAD_CLEAR + wide / 2)
        elif small and last > 0:
            shift = side * (widest - wide) * 0.4
            side = -side
        x = shift - wide / 2
        for word in row:
            spot = {"x": x + word["lebar"] / 2, "y": base[n], "samping": beside}
            placed.append({**word, **spot})
            x += word["lebar"] + 24
    return {**group, "isi": placed, "tinggi": base[0] + 0.73 * heights[0], "lebar": widest}


def texture(colour: str) -> np.ndarray:
    """Soft folds from a deep to a full shade, so a key word is not a flat fill. BGR."""
    full = np.array([int(colour[i : i + 2], 16) for i in (4, 2, 0)], np.float32)
    noise = np.random.default_rng(7).random((5, 9)).astype(np.float32)
    folds = cv2.resize(noise, (1200, 520), interpolation=cv2.INTER_CUBIC)
    folds = np.clip((folds - folds.min()) / np.ptp(folds), 0, 1)[..., None]
    return full * (0.45 + 0.55 * folds)


@lru_cache(128)
def sprite(text: str, style: str, size: int, colour: str):
    """One word: its colours, its shape, its shadow, and where its baseline is."""
    face = font(style, size)
    places, wide = spots(text, style, size)
    pad = round(size * 0.45)
    width, height, base = round(wide) + 2 * pad + 2, round(size * 1.25) + 2 * pad, pad + size
    shape = np.zeros((height, width), np.uint8)
    # The brush letters are thin next to the heavy ones, so they get a stroke of their own.
    stroke = round(size * 0.02) if style == "kuas" else 0
    for x, letter in zip(places, text, strict=True):
        layer = Image.new("L", (width, height))
        ImageDraw.Draw(layer).text(
            (pad + x, base), letter, font=face, fill=255, anchor="ls", stroke_width=stroke
        )
        shape = np.maximum(shape, np.array(layer))
    alpha = shape.astype(np.float32) / 255
    if style == "kunci":
        fill = cv2.resize(texture(colour), (width, height)).astype(np.float32)
    else:
        fill = np.full((height, width, 3), 252, np.float32)
    wide_shadow = cv2.GaussianBlur(alpha, (0, 0), size * 0.10) * 0.55
    shadow = np.maximum(wide_shadow, cv2.GaussianBlur(alpha, (0, 0), size * 0.03) * 0.35)
    return fill, alpha, shadow * (0.45 if style == "kunci" else 1), base


def put(image, word, x, y, scale, opacity, hold) -> None:
    """Draw one sprite into a float picture; `hold` marks what stays in front of it."""
    fill, alpha, shadow, base = word
    height, width = image.shape[:2]
    left, top = x - alpha.shape[1] / 2 * scale, y - base * scale
    x0, x1 = max(0, int(left)), min(width, int(left + alpha.shape[1] * scale + 2))
    y0, y1 = max(0, int(top)), min(height, int(top + alpha.shape[0] * scale + 2))
    if x1 <= x0 or y1 <= y0 or opacity <= 0:
        return
    place = np.float32([[scale, 0, left - x0], [0, scale, top - y0]])
    size = (x1 - x0, y1 - y0)
    ink = cv2.warpAffine(alpha, place, size)[..., None] * opacity
    dark = cv2.warpAffine(shadow, place, size)[..., None] * opacity
    colours = cv2.warpAffine(fill, place, size, borderMode=cv2.BORDER_REPLICATE)
    if hold is not None:
        free = 1 - hold[y0:y1, x0:x1, None]
        ink, dark = ink * free, dark * free
    part = image[y0:y1, x0:x1]
    part *= (1 - dark) * (1 - ink)
    part += colours * ink
