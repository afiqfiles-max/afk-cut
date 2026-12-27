"""`afk baca <folder>`: inventory, proxies, transcripts, contact sheets and scores."""

import fnmatch
import hashlib
import os
import re
import shutil
from pathlib import Path

import cv2
import numpy as np

from . import ambang, brief, lembar, media, transkrip
from .alat import Gagal, ffmpeg, read_json, write_json


class Log:
    """Progress on screen and in edit/log.txt, so a background run can be read later."""

    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path

    def __call__(self, text: str) -> None:
        print(text, flush=True)
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(text + "\n")


# Raised when a score is measured differently, so old folders are read again
SCORE_VERSION = 2


def find_clips(folder: Path) -> list[Path]:
    if not folder.is_dir():
        raise Gagal(f"Folder {folder} tidak ada.")

    def natural(path: Path):
        text = path.relative_to(folder).as_posix().lower()
        return [(int(p), "") if p.isdigit() else (0, p) for p in re.split(r"(\d+)", text)]

    clips = [
        path
        for path in folder.rglob("*")
        if path.is_file()
        and path.suffix.lower() in media.VIDEO_SUFFIXES
        and path.relative_to(folder).parts[0] != "edit"
        and not path.name.startswith("._")
    ]
    if not clips:
        formats = ", ".join(sorted(s[1:].upper() for s in media.VIDEO_SUFFIXES))
        raise Gagal(f"Tidak ada video di {folder}. Format yang didukung: {formats}.")
    return sorted(clips, key=natural)


def clip_id(relative: str) -> str:
    stem = re.sub(r"[^A-Za-z0-9_-]+", "-", Path(relative).stem).strip("-") or "klip"
    return f"{stem[:40]}-{hashlib.sha1(relative.encode()).hexdigest()[:6]}"


def check_disk(folder: Path, clips: list[Path]) -> None:
    need = ambang.DISK_FACTOR * sum(clip.stat().st_size for clip in clips)
    free = shutil.disk_usage(folder).free
    if free < need:
        gb = 1024**3
        raise Gagal(
            f"Sisa disk {free / gb:.1f} GB, butuh {need / gb:.1f} GB. "
            f"Kosongkan {(need - free) / gb:.1f} GB lagi, lalu jalankan ulang."
        )


def make_proxy(source: Path, info: dict, target: Path) -> None:
    """Small constant-rate copy. VFR is resolved here so sound cannot drift (EC-02)."""
    width, height = info["ukuran"]
    small = media.fit([width, height], 10_000, min(ambang.PROXY_HEIGHT, height))
    chain = media.to_rec709(info["hdr"]) + media.upright(info)
    chain += [f"fps={info['fps']}:start_time=0", f"scale={small[0]}:{small[1]}", "format=yuv420p"]
    temp = target.with_name("sebagian-" + target.name)
    target.parent.mkdir(parents=True, exist_ok=True)
    ffmpeg(
        ["-i", source, "-map", "0:v:0", "-map", "0:a:0?", "-vf", ",".join(chain)]
        + ["-c:v", "libx264", "-preset", "veryfast", "-crf", 26, "-g", 25]
        + ["-c:a", "aac", "-b:a", "128k", "-af", "aresample=async=1:first_pts=0", temp],
        f"Membuat proxy {source.name}",
    )
    os.replace(temp, target)


def sharpness(gray: np.ndarray) -> float:
    """The sharpest part of the picture: a face in focus before a plain wall is not blurry."""
    edges = cv2.Laplacian(gray, cv2.CV_64F)
    rows = np.array_split(edges, ambang.SHARP_TILES, axis=0)
    tiles = [t.var() for row in rows for t in np.array_split(row, ambang.SHARP_TILES, axis=1)]
    return float(np.mean(sorted(tiles)[-2:]))


def score_picture(proxy: Path, info: dict) -> list[dict]:
    """Sharpness and motion per second. They only rank candidates; the agent decides."""
    width, height = media.fit(info["ukuran"], 320, 320)
    previous, per_second = None, {}
    for index, frame in enumerate(media.frames(proxy, ambang.SCORE_FPS, width, height)):
        gray = cv2.cvtColor(frame, cv2.COLOR_RGB2GRAY)
        saturation = cv2.cvtColor(frame, cv2.COLOR_RGB2HSV)[..., 1].mean()
        shake = 0.0
        if previous is not None:
            shift, _ = cv2.phaseCorrelate(previous.astype(np.float32), gray.astype(np.float32))
            shake = float(np.hypot(*shift))
        motion = 0.0 if previous is None else float(cv2.absdiff(previous, gray).mean())
        per_second.setdefault(index // ambang.SCORE_FPS, []).append(
            (sharpness(gray), motion, shake, gray.mean(), saturation)
            + tuple(np.percentile(gray, (1, 99)))
        )
        previous = gray
    names = ("tajam", "gerak", "goyang", "terang", "saturasi", "hitam", "putih")
    return [
        {"detik": second}
        | {n: round(float(v), 2) for n, v in zip(names, np.mean(rows, axis=0), strict=True)}
        for second, rows in per_second.items()
    ]


def score_sound(samples: np.ndarray) -> tuple[list[float], list[str]]:
    levels = media.decibels(samples, step=1.0)
    problems = []
    if levels.max() < ambang.SILENT_DB:
        problems.append("suara kosong")
    else:
        power = np.abs(np.fft.rfft(samples[: media.AUDIO_RATE * 60])) ** 2
        hertz = np.fft.rfftfreq(min(len(samples), media.AUDIO_RATE * 60), 1 / media.AUDIO_RATE)
        if power[hertz < 120].sum() > ambang.WIND_LOW_SHARE * power.sum():
            problems.append("berangin atau berdengung keras")
    return [round(float(v), 1) for v in levels], problems


def picture_problems(info: dict, scores: list[dict]) -> list[str]:
    problems = []
    if info["suara_lebih"] > ambang.SOUND_TAIL_SECONDS:
        problems.append(f"suara {info['suara_lebih']:.1f} detik lebih panjang dari gambar")
    if info["lonjong"]:
        problems.append("piksel lonjong, ditampilkan {}x{}".format(*info["ukuran"]))
    if info.get("putar"):
        problems.append(f"diputar: {info['putar']}")
    if info["fps_berubah"]:
        problems.append("frame rate berubah-ubah, disamakan")
    if info["hdr"]:
        problems.append(f"{info['hdr']}, dikonversi ke Rec.709")
    elif scores:
        black = np.median([s["hitam"] for s in scores])
        white = np.median([s["putih"] for s in scores])
        saturation = np.median([s["saturasi"] for s in scores])
        if (
            black > ambang.LOG_MIN_BLACK
            and white < ambang.LOG_MAX_WHITE
            and saturation < ambang.LOG_MAX_SATURATION
        ):
            problems.append("mungkin log, tanyakan LUT-nya")
    return problems


def _is_named(relative: str, pattern: str) -> bool:
    # A plain comparison first: square brackets in a real file name are a pattern to fnmatch.
    forms = (relative, relative.rpartition("/")[2])
    return pattern in forms or any(fnmatch.fnmatch(form, pattern) for form in forms)


def wanted_turns(asked: list[list[str]], names: list[str]) -> dict[str, str]:
    """Clip -> direction, from `--putar kanan MAH0944*.MP4`; a later one wins."""
    turns = {}
    for direction, *patterns in asked:
        if direction not in media.TURNS:
            raise Gagal(f"Arah '{direction}' tidak dikenal. Pilih: {', '.join(media.TURNS)}.")
        if not patterns:
            raise Gagal(f"Sebut nama klipnya, misalnya: --putar {direction} MAH0944*.MP4")
        for pattern in patterns:
            found = [n for n in names if _is_named(n.lower(), pattern.lower())]
            if not found:
                raise Gagal(f"Tidak ada klip bernama '{pattern}'.")
            turns |= dict.fromkeys(found, direction)
    return turns


def read_picture(
    source: Path, relative: str, edit: Path, old: dict | None, log, turn: str | None = None
) -> dict:
    """Proxy, scores and problems of one clip, reused while the file is unchanged."""
    stat = source.stat()
    signature = [stat.st_size, stat.st_mtime_ns, SCORE_VERSION]
    ident = clip_id(relative)
    proxy = edit / "proxy" / f"{ident}.mp4"
    scores_file = edit / "proxy" / f"{ident}.skor.json"
    words_file = edit / "transkrip" / f"{ident}.json"
    same = bool(old) and old.get("tanda") == signature
    before = (old or {}).get("putar") or "tidak"
    turn = turn or before
    info = None
    # An interrupted run can leave a proxy turned another way than the inventory says.
    made = read_json(scores_file).get("putar", before) if scores_file.exists() else None
    if same and turn == before == made and proxy.exists():
        if "lonjong" in old:
            return old
        # Read before pixel shape was noticed; only stretched footage has to be made again.
        info = media.probe(source)
        if not info["lonjong"]:
            return {**old, "lonjong": False}
    log(f"  proxy dan skor {relative}")
    info = media.turned(info or media.probe(source), turn)
    scores_file.unlink(missing_ok=True)
    make_proxy(source, info, proxy)
    scores = score_picture(proxy, info)
    if not scores:
        raise Gagal(f"{source.name} tidak punya frame yang bisa dibaca.")
    problems, levels = picture_problems(info, scores), []
    if info["ada_suara"]:
        levels, sound_problems = score_sound(media.audio(proxy))
        problems += sound_problems
    else:
        problems.append("tanpa suara")
    write_json(scores_file, {"putar": turn, "gambar": scores, "suara_db": levels})
    if not same:
        # Turning a picture leaves its words, and corrections made to them, as they were.
        words_file.unlink(missing_ok=True)
    return {
        "id": ident,
        "tanda": signature,
        "sha256": media.sha256(source),
        **info,
        "skor": {
            name: round(float(np.median([s[name] for s in scores])), 1)
            for name in ("tajam", "gerak", "goyang", "terang", "saturasi")
        }
        | {"suara_db": round(float(np.median(levels)), 1) if levels else None},
        "masalah": problems,
    }


def read_speech(relative: str, entry: dict, edit: Path, options: dict, log) -> dict:
    """The entry with its word count, transcribing only when nothing reusable exists."""
    ident = entry["id"]
    proxy = edit / "proxy" / f"{ident}.mp4"
    words_file = edit / "transkrip" / f"{ident}.json"
    voiced = entry["ada_suara"] and "suara kosong" not in entry["masalah"]
    if voiced and options["transkrip"]:
        key = {"bahasa": options["bahasa"], "istilah": options["istilah"]}
        key["versi"] = transkrip.VERSION
        if not words_file.exists() or read_json(words_file).get("kunci") != key:
            log(f"  transkrip {relative}")
            samples = media.audio(proxy)
            result = transkrip.transcribe(samples, options["bahasa"], options["istilah"])
            text = transkrip.as_text(relative, result)
            words_file.parent.mkdir(parents=True, exist_ok=True)
            words_file.with_suffix(".txt").write_text(text, encoding="utf-8")
            write_json(words_file, {"kunci": key, "klip": relative, **result})
        words = sum(len(p["kata"]) for p in read_json(words_file)["bagian"])
        return {**entry, "kata": words}
    return entry


def make_sheets(edit: Path, clips: dict[str, dict], log) -> list[str]:
    folder = edit / "lembar"
    budget = ambang.MAX_SHEETS * ambang.SHEET_COLUMNS * ambang.SHEET_ROWS
    total = sum(c["durasi"] for c in clips.values())
    step = max(ambang.SHEET_MIN_INTERVAL, total / max(budget - len(clips), 1))
    roomy = ambang.SHEET_MIN_TILES * len(clips) + total / step <= budget
    tiles = []
    for relative, clip in clips.items():
        size = media.fit(clip["ukuran"], *lembar.TILE)
        proxy = edit / "proxy" / f"{clip['id']}.mp4"
        # The bundled caption font has Latin glyphs only (EC-14).
        name = lembar.short_name(relative) if relative.isascii() else clip["id"]
        # A short clip can still hide a second shot or a blur, so it is seen more than once.
        least = clip["durasi"] / ambang.SHEET_MIN_TILES if roomy else step
        for moment in media.seconds_grid(clip["durasi"], min(step, least)):
            try:
                frame = media.frame_at(proxy, moment, *size)
            except Gagal as error:
                log(f"  dilewati di lembar: {error}")
                continue
            tiles.append((frame, f"{name} {media.clock(moment)}"))
    for stale in folder.glob("lembar-*.jpg"):
        stale.unlink()
    return [path.name for path in lembar.draw_sheets(tiles[:budget], folder, "lembar")]


def main(args) -> int:
    folder = Path(args.folder).resolve()
    clips = find_clips(folder)
    check_disk(folder, clips)
    edit = folder / "edit"
    log = Log(edit / "log.txt")
    index_file = edit / "inventaris.json"
    index = {"klip": {}, "gagal": {}, "tanda_lembar": None}
    if index_file.exists():
        index |= read_json(index_file)
    options = {
        "bahasa": args.bahasa,
        "istilah": args.istilah,
        "transkrip": not args.tanpa_transkrip,
    }
    names = [source.relative_to(folder).as_posix() for source in clips]
    turns = wanted_turns(args.putar, names)
    if options["transkrip"]:
        # Checked before hours of proxy work, not after it.
        transkrip.laptop()
    done, failed = {}, {}

    def save(**extra) -> None:
        kept = {k: v for k, v in index["klip"].items() if k not in failed}
        write_json(index_file, {**index, "klip": {**kept, **done}, "gagal": failed, **extra})

    for number, source in enumerate(clips, 1):
        relative = source.relative_to(folder).as_posix()
        log(f"[{number}/{len(clips)}] {relative}")
        try:
            # Saved after each step, so a killed run resumes from the last one (EC-09).
            old = index["klip"].get(relative)
            done[relative] = read_picture(source, relative, edit, old, log, turns.get(relative))
            save()
            done[relative] = read_speech(relative, done[relative], edit, options, log)
        except Gagal as error:
            done.pop(relative, None)
            failed[relative] = str(error)
            log(f"  dilewati: {error}")
        save()
    if not done:
        raise Gagal(f"Tidak ada klip yang bisa dibaca di {folder}. Lihat {edit / 'log.txt'}.")
    sheets = sorted(p.name for p in (edit / "lembar").glob("lembar-*.jpg"))
    drawn_from = {
        k: v["tanda"] + [v[key] for key in ("lonjong", "putar") if v.get(key)]
        for k, v in done.items()
    }
    if not sheets or index["tanda_lembar"] != drawn_from:
        log("Membuat lembar gambar")
        sheets = make_sheets(edit, done, log)
    brief.write_template(folder)
    save(folder=str(folder), lembar=sheets, klip=done, tanda_lembar=drawn_from)
    log(f"{len(done)} klip terbaca, {len(failed)} gagal. Lembar gambar: {len(sheets)}.")
    return 0
