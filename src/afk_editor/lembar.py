"""Contact sheets: numbered or timestamped tiles an agent or the user can read."""

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from . import ambang

TILE = (300, 200)
CAPTION = 24


def font(size: int):
    return ImageFont.load_default(size)


def draw_sheet(tiles: list[tuple[np.ndarray, str]], columns: int, target: Path) -> None:
    rows = -(-len(tiles) // columns)
    width, height = TILE[0], TILE[1] + CAPTION
    sheet = Image.new("RGB", (columns * width, rows * height), (18, 18, 18))
    draw = ImageDraw.Draw(sheet)
    for index, (frame, caption) in enumerate(tiles):
        x, y = index % columns * width, index // columns * height
        image = Image.fromarray(frame)
        image.thumbnail((TILE[0] - 4, TILE[1] - 2))
        sheet.paste(image, (x + (width - image.width) // 2, y + (TILE[1] - image.height) // 2))
        draw.text((x + 6, y + TILE[1] + 2), caption, fill=(240, 240, 240), font=font(17))
    target.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(target, quality=85)


def draw_sheets(tiles: list[tuple[np.ndarray, str]], folder: Path, stem: str) -> list[Path]:
    per_sheet = ambang.SHEET_COLUMNS * ambang.SHEET_ROWS
    made = []
    for start in range(0, len(tiles), per_sheet):
        target = folder / f"{stem}-{start // per_sheet + 1:02d}.jpg"
        draw_sheet(tiles[start : start + per_sheet], ambang.SHEET_COLUMNS, target)
        made.append(target)
    return made


def short_name(name: str, limit: int = 18) -> str:
    stem = Path(name).stem
    return stem if len(stem) <= limit else f"{stem[:8]}..{stem[-8:]}"
