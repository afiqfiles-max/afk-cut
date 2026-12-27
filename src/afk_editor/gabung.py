"""Several looks in one film: rules across its parts, and the joins between them (AC-56 to AC-59).

Every part is drawn by the engine of its own look, as if it were a film. Only the frames around
a join are drawn again here, from the finished pictures, so any two looks can meet.
"""

import subprocess
from pathlib import Path

import cv2
import numpy as np

from . import adegan, ambang, dinamis, edl, media, montase
from .alat import Gagal
from .montase_alat import layar

# Raised when a change here would make cached joins look different.
VERSION = 3


def name_of(part: dict) -> str:
    return f"Bagian {part['bagian_ke'] + 1} ({edl.look(part) or 'tanpa gaya'})"


def shape(plan: dict) -> list[str]:
    """How many looks, and what each part owes the film."""
    parts, wrong = edl.parts(plan), []
    looks = {edl.look(p) for p in parts} - {None}
    if len(looks) > ambang.LOOKS_MOST:
        wrong.append(
            f"Video ini memakai {len(looks)} gaya ({', '.join(sorted(looks))}), paling banyak "
            f"{ambang.LOOKS_MOST}."
        )
    elif len(looks) < ambang.LOOKS_LEAST:
        wrong.append("'bagian' untuk dua gaya atau lebih. Satu gaya: tulis 'potongan' langsung.")
    if len(parts) > ambang.PARTS_MOST:
        wrong.append(f"{len(parts)} bagian, paling banyak {ambang.PARTS_MOST}.")
    if plan.get("grafis"):
        wrong.append("'grafis' tidak bisa bersama 'bagian'. Buat halaman di bagian motion graphic.")
    lasts = round(ambang.WHIP_SECONDS * plan["fps"])
    for part in parts:
        name, way = name_of(part), part.get("sambung")
        if edl.look(part) is None:
            wrong.append(f"{name}: isi 'montase', 'adegan', atau 'gaya_gambar'.")
        if part.get("montase") and (part.get("adegan") or part.get("gaya_gambar")):
            wrong.append(f"{name}: satu bagian hanya memakai satu gaya.")
        elif part.get("gaya_gambar") and part["jenis"] != "talking head":
            wrong.append(f"{name}: 'gaya_gambar' hanya untuk talking head. Hapus dari bagian ini.")
        if not str(part.get("alasan", "")).strip():
            wrong.append(f"{name}: belum punya alasan memakai gaya itu.")
        if way is not None and way not in layar.WHIPS:
            wrong.append(f"{name}: 'sambung' harus salah satu dari {', '.join(layar.WHIPS)}.")
        elif way and not part["bagian_ke"]:
            wrong.append(f"{name}: bagian pertama tidak punya 'sambung'.")
        blank = any(c["sumber"] == edl.BLANK for c in part["potongan"])
        if blank and part.get("adegan") not in edl.MOTION:
            wrong.append(f"{name}: sumber '{edl.BLANK}' hanya untuk gaya motion graphic.")
        if any(item.get("sumber") == edl.BLANK for item in _laid_over(part)):
            wrong.append(f"{name}: sumber '{edl.BLANK}' tidak bisa jadi sisipan atau 'isi'.")
        # A join on either side of a part may not share frames.
        if round(edl.length(part) * plan["fps"]) < 2 * lasts:
            wrong.append(f"{name}: lebih pendek dari {2 * lasts / plan['fps']:.1f} detik.")
    if any(p.get("montase") for p in parts) and not any(_titled(p) for p in parts):
        wrong.append("Judul belum pernah tampil di bagian mana pun.")
    return wrong


def _laid_over(part: dict) -> list[dict]:
    """The clips shown on top of a cut or beside others in one shot."""
    shots = [c["shot"] for c in part["potongan"] if isinstance(c.get("shot"), dict)]
    inside = [i for s in shots if isinstance(s.get("isi"), list) for i in s["isi"]]
    return part.get("sisipan", []) + [i for i in inside if isinstance(i, dict)]


def _titled(part: dict) -> bool:
    """A page writes its own words; a highlight shows the title in some of its shots."""
    if not part.get("montase"):
        return True
    kinds = montase.LOOKS[part["montase"]].KINDS
    shots = [c.get("shot") for c in part["potongan"]]
    return any(
        (kind := kinds.get(shot.get("jenis"))) and montase.titled(kind, shot)
        for shot in shots
        if isinstance(shot, dict) and isinstance(shot.get("jenis"), str)
    )


def late_title(plan: dict) -> list[str]:
    """A film that opens with the recap look names the event in time, in whatever part (AC-52)."""
    parts = edl.parts(plan)
    if parts[0].get("montase") != "recap" or montase.title_times(parts[0]):
        return []
    times = [
        edl.start(part) / plan["fps"] + at
        for part in parts
        if part.get("montase")
        for at in montase.title_times(part)
    ]
    # A long opening without a title is refused as a part of its own.
    if not times or min(times) <= ambang.TITLE_BY or edl.length(parts[0]) > ambang.TITLE_BY:
        return []
    return [
        f"{name_of(parts[0])}: judul baru terbaca di {media.clock(min(times))}. Nama acara harus "
        f"terbaca paling lambat detik {ambang.TITLE_BY:.0f}."
    ]


def joins(plan: dict) -> list[float]:
    """Every second at which the picture jumps, inside the parts and between them."""
    found = []
    for part in edl.parts(plan):
        begin = edl.start(part) / plan["fps"]
        found += [begin] if begin else []
        found += [round(begin + at, 4) for at in adegan.joins(part)]
    return found


def spans(plan: dict, wanted) -> list[tuple[float, float]]:
    """The seconds of the parts that `wanted` picks."""
    return [
        (edl.start(p) / plan["fps"], edl.start(p) / plan["fps"] + edl.length(p))
        for p in edl.parts(plan)
        if wanted(p)
    ]


# --- joins ----------------------------------------------------------------------------------


def split(pieces: list[tuple], at: int) -> tuple[list[tuple], list[tuple]]:
    """The same pieces before and after a frame."""
    before, after = [], []
    for made, first, count in pieces:
        left = min(max(at, 0), count)
        if left:
            before.append((made, first, left))
        if count - left:
            after.append((made, first + left, count - left))
        at -= count
    return before, after


def _frames(pieces: list[tuple], size: list[int]):
    """The pictures of these pieces, one after the other, in BGR."""
    for made, first, count in pieces:
        for k, image in enumerate(media.frames(made, None, *size)):
            # Read to the end: ffmpeg complains when its pipe is closed early.
            if first <= k < first + count:
                yield image[..., ::-1]


def _surrounded(image: np.ndarray) -> np.ndarray:
    """The picture in the middle of its own blurred mirror image, a whole picture on each side.

    The whip shows what lies past the edge; a plain mirror would show words upside down.
    """
    height, width = image.shape[:2]
    small = cv2.resize(image, (width // 8, height // 8), interpolation=cv2.INTER_AREA)
    tall, wide = small.shape[:2]
    around = cv2.copyMakeBorder(small, tall, tall, wide, wide, cv2.BORDER_REFLECT)
    around = cv2.GaussianBlur(around, (0, 0), wide * ambang.EDGE_BLUR)
    whole = cv2.resize(around, (width * 3, height * 3), interpolation=cv2.INTER_LINEAR)
    # The last rows of the picture melt into it, so no frame line is seen.
    inside = np.zeros((height, width), np.float32)
    edge = max(1, round(width * ambang.EDGE_MELT))
    inside[edge:-edge, edge:-edge] = 1
    inside = cv2.blur(inside, (edge, edge))[..., None]
    middle = whole[height : height * 2, width : width * 2]
    middle[:] = (image * inside + middle * (1 - inside)).astype(np.uint8)
    return whole


def carried(image: np.ndarray, k: int, count: int, way: str, leaving: bool) -> np.ndarray:
    """Frame k of the end of one part, or of the beginning of the next, under the whip."""
    height, width = image.shape[:2]
    seconds, fps = count / ambang.OUTPUT_FPS, ambang.OUTPUT_FPS

    inner = layar.moved(-width, -height)
    # The camera measures in 1080 across; only a 9:16 film is then 1920 tall.
    tall = height / width * layar.W

    def move(at):
        come, go = (None, way) if leaving else (way, None)
        whip = layar.whip(at, seconds, come, go, seconds)
        x, y = whip["shift"]
        whip["shift"] = x, y * tall / layar.H
        return layar.camera((width, height), **whip, box=(0, 0, layar.W, tall)) @ inner

    return layar.expose(_surrounded(image), move, k / fps, cv2.BORDER_REPLICATE, False)


def _draw(pieces: list[tuple], way: str, leaving: bool, target: Path, plan: dict) -> None:
    size, count = plan["ukuran"], sum(p[2] for p in pieces)
    part = target.with_name("sebagian-" + target.name)
    command = dinamis.writer(part, size, plan["fps"])
    with subprocess.Popen(command, stdin=subprocess.PIPE) as process:
        for k, image in enumerate(_frames(pieces, size)):
            seen = carried(image, k, count, way, leaving)
            process.stdin.write((np.clip(seen, 0, 1) * 255 + 0.5).astype(np.uint8).tobytes())
        process.stdin.close()
        if process.wait():
            raise Gagal("Menggambar sambungan bagian gagal. Pesan ffmpeg ada di atas.")
    part.replace(target)


def connect(project: Path, plan: dict, drawn: list[list[tuple]], log) -> list[tuple]:
    """All parts in a row, with the frames around every whip drawn anew."""
    wide, tall = plan["ukuran"]
    lasts = round(ambang.WHIP_SECONDS * plan["fps"])
    layar.setup(wide, bool(plan.get("draf")), tall)
    film = list(drawn[0])
    for part, coming in zip(edl.parts(plan)[1:], drawn[1:], strict=True):
        way = part.get("sambung")
        if not way:
            film += coming
            continue
        log(f"  menyambung ke {name_of(part).lower()}")
        kept, tail = split(film, sum(p[2] for p in film) - lasts)
        head, rest = split(coming, lasts)
        for side, leaving in ((tail, True), (head, False)):
            code = dinamis.code([VERSION, [(p[0].name, *p[1:]) for p in side], way, leaving])
            target = project / "edit" / "bagian" / f"{code}.mp4"
            if not target.exists():
                _draw(side, way, leaving, target, plan)
            kept.append((target, 0, lasts))
        film = kept + rest
    return film
