"""`afk adegan`: one page that carries the whole film: speaker, words and graphics together.

The page is HTML with one timeline. Film frames and cut-outs of the speaker are layers in it, so
words can stand behind a head and every move gets the same shutter blur (AC-37, AC-42, AC-43).
"""

import hashlib
import json
import os
import re
import shutil
import subprocess
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor, as_completed
from pathlib import Path

import cv2
import numpy as np
from PIL import ImageColor

from . import ambang, brief, dinamis, edl, grafis, orang, panggung, subtitle, tumpukan
from .alat import Gagal, ffmpeg, read_json, run, write_json
from .cek import find_browser
from .media import sha256

TOOLS = Path(__file__).parent / "adegan_alat"
# Raised when a change here would make cached film frames look different.
VERSION = 3
# Where the first draft of a page puts its words, for a 1080x1920 film
STARTS = {
    "duduk": ("#near", 1010),
    "studio": ("#front", 1040),
    "tutorial": ("#front", 1080),
    "warna": ("#near", None),
    "podcast": ("#front", 1120),
    "mewah": ("#front", 1080),
}
# Room a block of three rows needs, and how far the camera pushes #near away from its centre
BLOCK_TALL = 340
CAMERA_CENTRE = 0.44
CAMERA_MOST = 1.34
# These two keep the light on the speaker and take it from the room.
DIMMED = {"duduk": "dim(0.45, 0.75);", "studio": "dim(0.6, 0.6);"}
COLOURS = re.compile(
    r"#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3,4})\b"
    r"|\b(?:rgba?|hsla?|hwb|lab|lch|oklab|oklch|color)\([^)]*\)"
)
NAMES = "|".join(sorted(set(ImageColor.colormap) - {"black", "white"}))
NAMED = re.compile(
    rf"(?:color|background|fill|stroke|shadow|border)[\w-]*[\"']?\s*[:=][^;`]*?\b({NAMES})\b", re.I
)
NEUTRAL = re.compile(r"rgba?\(\s*(0[\s,]+0[\s,]+0|255[\s,]+255[\s,]+255)\b")


def wanted(plan: dict) -> bool:
    return bool(plan.get("adegan"))


def folder(project: Path, plan: dict) -> Path:
    """Every part of a film with a page has its own folder: adegan-1, adegan-2, ...

    The part names it in `halaman`, so the page stays with its part when the order changes.
    """
    return project / "edit" / plan.get("halaman", "adegan")


def _of_part(plan: dict) -> str:
    return "" if plan.get("bagian_ke") is None else f" --bagian {plan['bagian_ke'] + 1}"


def page_of(project: Path, plan: dict) -> Path:
    path = folder(project, plan) / "index.html"
    if not path.is_file():
        raise Gagal(
            f'Halaman adegan belum ada. Buat dulu: afk adegan baru "{project}" <gaya>'
            f"{_of_part(plan)}"
        )
    return path


# --- what the page knows ------------------------------------------------------------------


def spoken(project: Path, plan: dict, clips: dict) -> list[list]:
    """[word, start, end] in film time, spelled the way the user wants it."""
    words = edl.spoken(project, plan, clips)
    spelled = brief.spell([w["kata"] for w in words], brief.load(project).get("Ejaan nama", ""))
    result = []
    for text, w in zip(spelled, words, strict=True):
        # A name heard as one word may be spelled as two; each gets its share of the time.
        parts, at = text.split(), w["mulai"]
        for part in parts:
            end = at + (w["selesai"] - w["mulai"]) * len(part) / len("".join(parts))
            result.append([part, round(at, 3), round(end, 3)])
            at = end
    return result


def joins(plan: dict) -> list[float]:
    """Where the picture jumps. A look without footage draws straight through its voice cuts."""
    if panggung.wanted(plan):
        return []
    return [p.start / plan["fps"] for p in edl.seen(plan)[1:]]


def facts_of_film(project: Path, plan: dict, clips: dict) -> dict:
    return {
        "durasi": edl.length(plan),
        "fps": plan["fps"],
        "ukuran": plan["ukuran"],
        "aman": [round(v) for v in grafis.safe_area(plan["ukuran"])],
        "sambungan": joins(plan),
        "kata": spoken(project, plan, clips),
    }


def follows_head(project: Path, plan: dict) -> bool:
    return bool(re.search(r"\bikut\s*:|\bheadAt\b", _script(project, plan)))


def _script(project: Path, plan: dict) -> str:
    return (folder(project, plan) / "gerak.js").read_text(encoding="utf-8")


def write_data(project: Path, plan: dict, clips: dict, looks, log=print) -> None:
    film = facts_of_film(project, plan, clips) | {"kepala": []}
    if follows_head(project, plan):
        film["kepala"] = heads(project, plan, clips, looks, log)
    text = f"window.FILM = {json.dumps(film, ensure_ascii=False)};\n"
    (folder(project, plan) / "assets" / "data.js").write_text(text, encoding="utf-8")


def code_of(project: Path, plan: dict, clips: dict) -> str:
    """Fingerprint of the page together with the cut and the words it was made for."""
    root = folder(project, plan)
    code = hashlib.sha1(json.dumps(facts_of_film(project, plan, clips)).encode())
    parts = [root / "index.html", root / "gerak.js"]
    parts += sorted(p for p in (root / "assets").rglob("*") if p.is_file())
    for file in parts:
        if file.name != "data.js" and file.is_file():
            code.update(file.relative_to(root).as_posix().encode())
            code.update(sha256(file).encode())
    return code.hexdigest()


# --- a new page ---------------------------------------------------------------------------


def start_height(size: list[int], host: str, wanted: int) -> int:
    """The style's own height, moved up where a wide or square frame has less room below."""
    wide, tall = size
    unit = min(wide, tall) / 1080
    lowest = tall * ambang.SAFE_BOTTOM
    if host == "#near":
        centre = tall * CAMERA_CENTRE
        lowest = centre + (lowest - centre) / CAMERA_MOST
    return round(min(wanted / 1920 * tall, lowest - BLOCK_TALL * unit) / unit)


def starter(words: list[list], style: str, size: list[int], with_text=True) -> str:
    """A first page that already shows every spoken word: small lines and one big word each."""
    known = [{"kata": w, "mulai": a, "selesai": b} for w, a, b in words]
    blocks, pushes = [], []
    for line in subtitle.captions(known, "", ambang.SCENE_WORDS, ambang.SCENE_LETTERS):
        said = [w["kata"].strip(".,?!") for w in line]
        key = max(range(len(said)), key=lambda i: len(said[i]))
        parts = [("c", said[:key]), ("h", said[key : key + 1]), ("c", said[key + 1 :])]
        rows = [
            f'["{kind}", {json.dumps(" ".join(t), ensure_ascii=False)}]' for kind, t in parts if t
        ]
        blocks.append(f"  [{', '.join(rows)}],")
        pushes.append(line[key]["mulai"])
    host, height = STARTS[style]
    options = f"{{ y: {start_height(size, host, height)} }}" if height else "{ ikut: true }"
    # Pushing in on every block would be a tic; every third one is a rhythm.
    chosen = ", ".join(f"{t:.2f}" for t in pushes[1::3])
    lines = [
        f"// Gaya {style}. Contoh lengkapnya: {(TOOLS / 'contoh' / f'{style}.js').as_posix()}",
        *([DIMMED[style]] if style in DIMMED else []),
        f"camera({{ kata: [{chosen}] }});",
    ]
    if with_text:
        lines += [f'talk("{host}", [', *blocks, f"], {options});"]
    return "\n".join(lines) + "\n"


def chosen(plan: dict, number: int | None) -> dict:
    """The part a page is for."""
    parts = edl.parts(plan)
    if "bagian" not in plan:
        if number is not None:
            raise Gagal("Rencana ini tidak punya 'bagian'. Hapus --bagian.")
        return plan
    if number is None or not 1 <= number <= len(parts):
        raise Gagal(f"Sebut bagiannya: --bagian 1 sampai {len(parts)}.")
    return parts[number - 1]


def new(project: Path, style: str, force=False, number: int | None = None) -> Path:
    film = edl.load(project)
    plan, clips = chosen(film, number), edl.inventory(project, film)
    if plan.get("montase"):
        raise Gagal(
            f"Gaya {plan['montase']} tidak memakai halaman adegan. Pilih bagian lain, atau hapus "
            "'montase' dulu."
        )
    target = folder(project, plan)
    if (target / "gerak.js").exists() and not force:
        raise Gagal(f"{target} sudah ada. Ubah gerak.js di sana, atau tambahkan --timpa.")
    if wrong := panggung.mismatch(plan | {"adegan": style}, clips):
        raise Gagal("\n".join(wrong))
    motion = style in edl.MOTION
    assets = target / "assets"
    assets.mkdir(parents=True, exist_ok=True)
    kit = panggung.TOOLS if motion else TOOLS
    look = (kit / "gaya" / f"{style}.css").read_text(encoding="utf-8")
    palette = re.search(r":root\s*\{\n(.*?)\n\}", look, re.S)[1]
    wide, tall = plan["ukuran"]
    values = {"LEBAR": wide, "TINGGI": tall, "DURASI": f"{edl.length(plan):g}"}
    values["PALET"] = "\n".join(f"      {line}" for line in palette.splitlines())
    for source, goal in (
        (kit / "halaman.html", target / "index.html"),
        (TOOLS / "dasar.css", assets / "dasar.css"),
    ):
        text = source.read_text(encoding="utf-8")
        for key, value in values.items():
            text = text.replace(f"__{key}__", str(value))
        goal.write_text(text, encoding="utf-8")
    (assets / "gaya.css").write_text(look, encoding="utf-8")
    shutil.copy2(TOOLS / "adegan.js", assets / "adegan.js")
    shutil.copy2(grafis.gsap(), assets / "gsap.min.js")
    shutil.copy2(tumpukan.font_file("sans"), assets / "Inter.woff2")
    shutil.copy2(tumpukan.font_file("kuas"), assets / "Kaushan.ttf")
    # The dynamic look already writes the words into the picture.
    with_text = plan.get("gaya_gambar") != "dinamis"
    words = spoken(project, plan, clips)
    if motion:
        panggung.furnish(assets, style)
        first = panggung.starter(words, style)
    else:
        first = starter(words, style, plan["ukuran"], with_text)
    (target / "gerak.js").write_text(first, encoding="utf-8")
    if number is not None:
        film["bagian"][number - 1] |= {"adegan": style, "halaman": target.name}
    else:
        film |= {"adegan": style}
    if style == "mewah":
        # The dynamic look writes the big words of this style, so they turn gold with the page.
        film.setdefault("warna_kunci", ambang.GOLD)
    edl.save(project, film)
    return target / "gerak.js"


# --- checks -------------------------------------------------------------------------------


def loose_colours(script: str) -> list[str]:
    """Colours written into the motion file, where changing the palette cannot reach them."""
    ids = {f"#{name}" for name in re.findall(r"""id=\\?["']([\w-]+)""", script)}
    ids |= set(re.findall(r"""(?:\$|querySelector(?:All)?)\(["'`](#[\w-]+)""", script))
    found = {c for c in COLOURS.findall(script) if c not in ids and not NEUTRAL.match(c)}
    return sorted(found | set(NAMED.findall(script)))


def unsaid(texts: list[dict], known: dict[str, str]) -> list[str]:
    """Words on screen that nobody says and that carry no mark (AC-43)."""
    heard = {word for key in known for word in key.split()}
    return [
        f"'{item['teks'][:60]}' tidak diucapkan. Pakai opsi 'tulis', atau beri "
        'data-fakta="bukan: alasan".'
        for item in texts
        if not item.get("fakta")
        and not item.get("tulis")
        and set(grafis.plain(item["teks"]).split()) - heard
    ]


def audit(project: Path, plan: dict, clips: dict, looks, log=print) -> dict:
    page = page_of(project, plan)
    write_data(project, plan, clips, looks, log)
    seen = grafis.look_at(page)
    notes = seen["catatan"]
    if notes is None:
        raise Gagal(f"Halaman adegan berhenti di tengah: {'; '.join(seen['galat'])}")
    known = sources(project, plan, clips)
    texts = grafis.read_texts(seen)
    find = panggung.faults if panggung.wanted(plan) else grafis.faults
    wrong = find(seen) + grafis.unproven(texts, known)
    wrong += [
        f"'{text}' tidak terdengar sesudah teks sebelumnya. Tulis persis seperti yang diucapkan, "
        "atau pakai 'tulis' untuk teks yang memang tidak diucapkan."
        for text in notes["hilang"]
    ]
    wrong += unsaid(texts, known)
    wrong += [
        f"'{word}' diucapkan di {at:.2f}, tetapi teksnya baru ada di {start:.2f} atau sudah pergi. "
        "Sesuaikan 'a' dan 'b'-nya."
        for word, at, start in notes["telat"]
    ]
    if abs(seen["durasi"] - edl.length(plan)) > 0.02:
        wrong.append(
            f"data-duration {seen['durasi']:g}, panjang video {edl.length(plan):g}. Samakan di "
            "index.html."
        )
    if found := loose_colours(_script(project, plan)):
        wrong.append(f"Warna {', '.join(found[:6])} ada di gerak.js. Pakai var(--...) dari palet.")
    if not seen["timbul"]:
        wrong.append(
            "Belum ada objek 3D atau berpendar. Pakai box3d, 'timbul', "
            "'pendar', atau tandai foto benda padat dengan data-timbul=\"alasan\"."
        )
    if wrong:
        raise Gagal("Halaman adegan ditolak:\n- " + "\n- ".join(wrong))
    found = {"kode": code_of(project, plan, clips), "catatan": notes, "teks": texts}
    write_json(folder(project, plan) / "cek.json", found)
    return found


def sources(project: Path, plan: dict, clips: dict) -> dict[str, str]:
    """What may stand on screen: the facts the user has a source for, and what is said."""
    whole = " ".join(w for w, _, _ in spoken(project, plan, clips))
    return grafis.facts(project) | {grafis.plain(whole): "ucapan di video"}


def problems(project: Path, plan: dict, clips: dict) -> list[str]:
    if not wanted(plan):
        return []
    again = f'Jalankan: afk adegan cek "{project}"'
    record = folder(project, plan) / "cek.json"
    if not (folder(project, plan) / "gerak.js").exists():
        return [
            f'Halaman adegan belum ada. Buat: afk adegan baru "{project}" {plan["adegan"]}'
            f"{_of_part(plan)}"
        ]
    if not record.exists():
        return [f"Halaman adegan belum dicek. {again}"]
    found = read_json(record)
    if found["kode"] != code_of(project, plan, clips):
        return [f"Halaman adegan atau potongannya berubah sejak dicek. {again}"]
    # A source can disappear from FAKTA.md without the page changing.
    return grafis.unproven(found["teks"], sources(project, plan, clips))


# --- film frames --------------------------------------------------------------------------


def stretches(project: Path, plan: dict, clips: dict, looks) -> list[dict]:
    """The film's stretches as the dynamic look describes them, without its camera and words."""
    drop = ("kamera", "tumpukan", "warna_kunci", "dorong_masuk", "dorong_keluar", "sebelum")
    result = []
    for spec, piece in zip(
        dinamis.describe(project, plan, clips, looks, []), edl.seen(plan), strict=True
    ):
        spec = {k: v for k, v in spec.items() if k not in drop}
        if (share := piece.item.get("mundur", 1)) < 1:
            # The footage fills a lower frame, so more of its width fits; `extend` does the rest.
            width, height = spec["ukuran"]
            spec |= {"ukuran": [width, round(height * share / 2) * 2], "tinggi": height}
        result.append(spec)
    return result


def heads(project: Path, plan: dict, clips: dict, looks, log=print) -> list[list[float]]:
    """Middle, top and width of the speaker's head in every frame of the film."""
    width, height = plan["ukuran"]
    specs = stretches(project, plan, clips, looks)
    dinamis.follow_people(project, [s for s in specs if s["bicara"]], log)
    result = []
    for spec in specs:
        speaker = dinamis.speaker_of(project, spec) if spec["bicara"] else None
        for k in range(spec["jumlah"]):
            if speaker is None:
                result.append([width / 2, height * 0.2, width * 0.24])
                continue
            where = dinamis.source_frame(spec, k)
            x, y = speaker.head(where)
            down = spare(spec)[0]
            result.append([round(float(v), 1) for v in (x, y + down, speaker.width(where))])
    return result


def tone(image: np.ndarray, spec: dict) -> np.ndarray:
    """A light finishing grade: a little more colour and contrast, blacks and whites kept."""
    full = image.astype(np.float32) / 255
    grey = full.mean(axis=2, keepdims=True)
    full = grey if spec["hitam_putih"] else grey + (full - grey) * 1.05
    full = full * 1.03 + 0.10 * (full - 0.5) * (1 - np.clip(np.abs(2 * full - 1), 0, 1))
    return np.repeat(full, 3, 2) if spec["hitam_putih"] else full


def recover(image: np.ndarray) -> np.ndarray:
    """Bring back edges of a speaker filmed wide and enlarged to an upright frame.

    Works on brightness only and skips the faintest differences, so noise and colour stay put.
    """
    colour = cv2.cvtColor(image.astype(np.float32), cv2.COLOR_BGR2YCrCb)
    light = cv2.bilateralFilter(colour[..., 0], 0, 0.018, 2.2)
    detail = np.zeros_like(light)
    for width, strength, faint in ambang.RECOVER:
        edge = light - cv2.GaussianBlur(light, (0, 0), width)
        detail += strength * np.sign(edge) * np.maximum(np.abs(edge) - faint, 0)
    colour[..., 0] = light + np.clip(detail, -ambang.RECOVER_MOST, ambang.RECOVER_MOST)
    return cv2.cvtColor(colour, cv2.COLOR_YCrCb2BGR)


def spare(spec: dict) -> tuple[int, int]:
    """Empty rows above and below a speaker who was moved back."""
    empty = spec.get("tinggi", spec["ukuran"][1]) - spec["ukuran"][1]
    above = round(empty * ambang.BACK_ABOVE)
    return above, empty - above


def extend(image: np.ndarray, above: int, below: int) -> np.ndarray:
    """Continue the picture past its top and bottom, melting from sharp to blurred.

    A wall runs on unnoticed, clothes do not, so the bottom also falls into the dark.
    """
    tall = image.shape[0]
    full = cv2.copyMakeBorder(image, above, below, 0, 0, cv2.BORDER_REFLECT_101)
    soft = cv2.GaussianBlur(cv2.resize(full, None, fx=0.125, fy=0.125), (0, 0), 9)
    soft = cv2.resize(soft, (full.shape[1], full.shape[0]), interpolation=cv2.INTER_CUBIC)
    rows = np.arange(full.shape[0], dtype=np.float32)
    reach = tall * ambang.BACK_MELT
    share = np.minimum(rows - above, above + tall - 1 - rows) / reach
    share = np.clip(share, 0, 1)
    share = (share * share * (3 - 2 * share))[:, None, None]
    fall = np.clip(
        (rows - above - tall * (1 - ambang.BACK_FALL)) / (tall * ambang.BACK_FALL + below), 0, 1
    )
    light = 1 - (1 - ambang.BACK_DARK) * (fall * fall * (3 - 2 * fall))[:, None, None]
    return (full * share + soft * (1 - share)) * light


def draw_film(project: Path, spec: dict, first: int, last: int, stem: str) -> None:
    """Film frames first to last of one stretch as pictures for the page."""
    cv2.setNumThreads(1)
    size = tuple(spec["ukuran"])
    start, end = (dinamis.source_frame(spec, k) for k in (first, last))
    footage = dinamis.Footage(project, spec, start, end)
    for k in range(first, last):
        target = Path(f"{stem}-{k:05d}.jpg")
        if target.exists():
            continue
        raw = np.clip(footage.moment(spec, k), 0, 255).astype(np.uint8)
        enlarged = size[0] > raw.shape[1] * 1.1
        image = cv2.resize(raw, size, interpolation=cv2.INTER_LANCZOS4)
        if not spec["grafis"]:
            image = tone(image, spec)
            crisp = 0.35 if enlarged else 0.12
            if enlarged and spec["bicara"]:
                image = recover(image)
            else:
                image += crisp * (image - cv2.GaussianBlur(image, (0, 0), 1.6))
            if spec["gelap"]:
                left = (spec["jumlah"] - k) / spec["fps"]
                image *= min(max(left / spec["gelap"], 0), 1)
            if "tinggi" in spec:
                image = extend(image, *spare(spec))
            image = np.clip(image * 255 + 0.5, 0, 255).astype(np.uint8)
        _save(target, image, [cv2.IMWRITE_JPEG_QUALITY, 95])


def _save(target: Path, image: np.ndarray, quality: list[int]) -> None:
    # OpenCV cannot write to every Windows path itself, so the bytes go through Python.
    data = cv2.imencode(target.suffix, image, quality)[1]
    part = target.with_suffix(".sebagian")
    part.write_bytes(data.tobytes())
    part.replace(target)


def cutout_name(name: str) -> str:
    return f"{name}-o{orang.VERSION}.webp"


def cut_people(pictures: list[Path], quick: bool) -> None:
    cv2.setNumThreads(2)
    for picture in pictures:
        image = cv2.imdecode(np.fromfile(picture, np.uint8), cv2.IMREAD_COLOR)
        target = picture.parent.parent / "orang" / cutout_name(picture.stem)
        _save(target, orang.lifted(image, quick), [cv2.IMWRITE_WEBP_QUALITY, 92])


def film_frames(project: Path, plan: dict, clips: dict, looks, log) -> list[str]:
    """The name of the picture behind every frame of the film, drawn where it is missing."""
    store = folder(project, plan) / "film"
    store.mkdir(parents=True, exist_ok=True)
    names, jobs = [], []
    for spec in stretches(project, plan, clips, looks):
        code = dinamis.code([VERSION, spec])
        names += [f"{code}-{k:05d}" for k in range(spec["jumlah"])]
        for first in range(0, spec["jumlah"], ambang.CHUNK_FRAMES):
            last = min(first + ambang.CHUNK_FRAMES, spec["jumlah"])
            if any(not (store / f"{code}-{k:05d}.jpg").exists() for k in range(first, last)):
                jobs.append((project, spec, first, last, str(store / code)))
    if jobs:
        log(f"  menyiapkan gambar, {len(jobs)} bagian")
        with ProcessPoolExecutor(_workers()) as pool:
            for one in [pool.submit(draw_film, *job) for job in jobs]:
                one.result()
    return names


def split_film(project: Path, pieces: list[tuple], plan: dict) -> list[str]:
    """The same for a film the dynamic look has already drawn, camera and big words included."""
    store = folder(project, plan) / "film"
    store.mkdir(parents=True, exist_ok=True)
    names = []
    for made, _, count in pieces:
        stem = f"{made.stem}-v{VERSION}"
        if not (store / f"{stem}-{count - 1:05d}.jpg").exists():
            # Browsers read every JPEG as BT.601.
            colours = "scale=in_color_matrix=bt709:out_color_matrix=bt601:out_range=pc"
            ffmpeg(
                ["-i", made, "-start_number", 0, "-vf", colours]
                + ["-pix_fmt", "yuvj444p", "-q:v", 2, store / f"{stem}-%05d.jpg"],
                "Memecah gambar",
            )
        names += [f"{stem}-{k:05d}" for k in range(count)]
    return names


def _workers() -> int:
    return max(1, min(ambang.SCENE_WORKERS, (os.cpu_count() or 4) // 2))


def cutouts(project: Path, names: list[str], notes: dict, plan: dict, log) -> list[str | None]:
    """The cut-out in front of every frame where the page puts words behind the speaker."""
    fps, root = plan["fps"], folder(project, plan)
    (root / "orang").mkdir(exist_ok=True)
    wanted_frames = {
        i
        for a, b in notes["depan"]
        for i in range(max(0, int(a * fps) - 1), min(len(names), int(b * fps) + 2))
    }
    # Nobody is seen behind a full page.
    wanted_frames -= {
        i for a, b in notes["tutup"] for i in range(int(a * fps) + 2, int(b * fps) - 1)
    }
    missing = [
        root / "film" / f"{name}.jpg"
        for name in dict.fromkeys(names[i] for i in sorted(wanted_frames))
        if not (root / "orang" / cutout_name(name)).exists()
    ]
    if missing:
        log(f"  memotong orang di {len(missing)} frame")
        orang.model_path()
        parts = [missing[i : i + 15] for i in range(0, len(missing), 15)]
        quick = bool(plan.get("draf"))
        with ProcessPoolExecutor(_workers()) as pool:
            for one in [pool.submit(cut_people, part, quick) for part in parts]:
                one.result()
    return [
        f"orang/{cutout_name(name)}" if i in wanted_frames else None for i, name in enumerate(names)
    ]


# --- render -------------------------------------------------------------------------------


def record(project: Path, job: dict, count: int, log) -> None:
    """Photograph the page frame by frame in several browsers at once."""
    target = Path(job["tujuan"])
    target.mkdir(parents=True, exist_ok=True)
    left = [i for i in range(count) if not (target / f"{i:05d}.jpg").exists()]
    size = ambang.SCENE_BATCH

    def one(part: list[int]) -> str | None:
        order = target / f"tugas-{part[0]:05d}.json"
        write_json(order, job | {"frame": part})
        try:
            done = run(["node", TOOLS / "rekam.mjs", order], timeout=ambang.SCENE_PATIENCE)
        except subprocess.TimeoutExpired:
            return f"Frame {part[0]}-{part[-1]} tidak selesai dalam {ambang.SCENE_PATIENCE} detik."
        order.unlink()
        return None if done.returncode == 0 else done.stderr.strip()[-800:]

    batches = [left[i : i + size] for i in range(0, len(left), size)]
    with ThreadPoolExecutor(_workers()) as pool:
        waiting = [pool.submit(one, part) for part in batches]
        for n, finished in enumerate(as_completed(waiting), 1):
            if fault := finished.result():
                for other in waiting:
                    other.cancel()
                raise Gagal(f"Halaman adegan gagal direkam:\n{fault}")
            log(f"  merekam {n}/{len(batches)}")


def pieces(project: Path, plan: dict, clips: dict, looks, drawn: list[tuple] | None, log):
    """The finished picture as one segment, and the notes of the page (sounds, cuts)."""
    whole = plan | {"ukuran": plan.get("ukuran_penuh", plan["ukuran"])}
    draft = bool(plan.get("draf"))
    page = page_of(project, plan)
    if draft:
        # A draft is there to be looked at, also while the page still has faults.
        write_data(project, whole, clips, looks, log)
        notes = grafis.look_at(page)["catatan"]
        if notes is None:
            raise Gagal(f'Halaman adegan galat. Jalankan: afk adegan cek "{project}"')
    else:
        notes = read_json(folder(project, plan) / "cek.json")["catatan"]
        write_data(project, whole, clips, looks, log)
    if panggung.wanted(plan):
        names = panggung.blank(folder(project, plan), round(edl.length(plan) * plan["fps"]))
    elif drawn is None:
        names = film_frames(project, plan, clips, looks, log)
    else:
        names = split_film(project, drawn, plan)
    fronts = cutouts(project, names, notes, plan, log)
    machine = [sha256(TOOLS / n) for n in ("rekam.mjs",)]
    code = dinamis.code([code_of(project, whole, clips), names, fronts, draft, machine])
    result = project / "edit" / "bagian" / f"{code}.mp4"
    count = len(names)
    if not result.exists():
        frames = folder(project, plan) / "frame" / code
        job = {
            "alat": (grafis.REPO / "package.json").as_posix(),
            "browser": find_browser(),
            "halaman": str(page),
            "tujuan": frames.as_posix(),
            "ukuran": whole["ukuran"],
            "fps": plan["fps"],
            "rana": ambang.SHUTTER,
            "langkah": ambang.BLUR_STEP,
            "paling": ambang.BLUR_MOST,
            "draf": draft,
            "gambar": names,
            "orang": fronts,
        }
        record(project, job, count, log)
        encode(frames, plan["fps"], count, plan["ukuran"], result)
        # The pictures are only a step on the way, and a minute of them is over a gigabyte.
        shutil.rmtree(frames)
    return [(result, 0, count)], notes


def encode(frames: Path, fps: float, count: int, size: list[int], result: Path) -> None:
    result.parent.mkdir(parents=True, exist_ok=True)
    part = result.with_name("sebagian-" + result.name)
    # Browser pictures are full-range BT.601; without the exact flags skin turns greenish.
    # Half of an even height can be odd, which H.264 does not take.
    colours = f"scale={size[0]}:{size[1]}:in_range=pc:in_color_matrix=bt601"
    colours += ":out_color_matrix=bt709:out_range=tv"
    colours += ":flags=accurate_rnd+full_chroma_int+full_chroma_inp+bicubic,format=yuv420p"
    ffmpeg(
        ["-framerate", fps, "-i", frames / "%05d.jpg", "-frames:v", count, "-vf", colours]
        + ["-c:v", "libx264", "-preset", "veryfast", "-crf", 12, "-g", 1, *dinamis.COLOUR, part],
        "Menyusun adegan",
    )
    part.replace(result)


def main(args) -> int:
    from . import render

    project = Path(args.folder).resolve()
    if args.aksi == "baru":
        print(f"Halaman: {new(project, args.gaya, args.timpa, args.bagian)}")
        print(
            "Isinya baru teks ucapan. Tambah halaman grafis sesuai referensi "
            f"{'panggung' if args.gaya in edl.MOTION else 'adegan'}.md."
        )
        return 0
    film = edl.load(project)
    clips = edl.inventory(project, film)
    pages = [part for part in edl.parts(film) if wanted(part)]
    if not pages:
        raise Gagal("Belum ada halaman adegan di rencana ini.")
    looks = render.looks_of(project, film, clips, brief.load(project))
    for part in pages:
        found = audit(project, part, clips, looks)
        print(
            f"Halaman {folder(project, part).name} lolos: {len(found['teks'])} teks, "
            f"{len(found['catatan']['bunyi'])} bunyi."
        )
    return 0
