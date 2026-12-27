"""Lay finished films under each other without colour, to see whether their styles still differ.

Usage: python scripts/banding_gaya.py film1.mp4 film2.mp4 ... --hasil banding.png
"""

import argparse
import sys
from pathlib import Path

import numpy as np
from PIL import Image

from afk_editor import media

MOMENTS = 14
TILE = (150, 267)
EDGE = 4


def row(path: Path) -> Image.Image:
    seconds = media.probe(path)["durasi"]
    wide, tall = TILE
    line = Image.new("L", (MOMENTS * (wide + EDGE), tall + EDGE), 255)
    for n in range(MOMENTS):
        frame = media.frame_at(path, (n + 0.5) * seconds / (MOMENTS + 1), wide, tall)
        line.paste(Image.fromarray(np.asarray(frame)).convert("L"), (n * (wide + EDGE), 0))
    return line


def compare(films: list[Path], target: Path) -> Path:
    rows = [row(film) for film in films]
    board = Image.new("L", (rows[0].width, sum(r.height for r in rows)), 255)
    for n, line in enumerate(rows):
        board.paste(line, (0, n * line.height))
    target.parent.mkdir(parents=True, exist_ok=True)
    board.save(target)
    return target


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("film", nargs="+", type=Path)
    parser.add_argument("--hasil", type=Path, default=Path("banding.png"))
    args = parser.parse_args(argv)
    print(compare(args.film, args.hasil))
    return 0


if __name__ == "__main__":
    sys.exit(main())
