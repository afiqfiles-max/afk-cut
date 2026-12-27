"""`afk aset`: find a photo or texture that may legally be used, and keep its credit (AC-48)."""

import html
import json
import re
import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np

from . import ambang, lembar, musik
from .alat import Gagal

API = "https://commons.wikimedia.org/w/api.php"
SUFFIXES = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp"}
PICTURES = {".jpg", ".jpeg", ".png", ".webp", ".avif", ".gif"}
WITHOUT = "Pakai foto dari pengguna, atau gambar bentuknya dengan CSS atau SVG."


def ask(**query) -> list[dict]:
    query |= {
        "action": "query",
        "format": "json",
        "formatversion": 2,
        "prop": "imageinfo",
        "iiprop": "url|size|mime|extmetadata",
    }
    address = f"{API}?{urllib.parse.urlencode(query)}"
    for turn in range(ambang.ASSET_TRIES):
        try:
            found = json.loads(musik.fetch(address, what="gambar", without=WITHOUT))
        except json.JSONDecodeError as error:
            raise Gagal(f"Jawaban Wikimedia Commons tidak terbaca. {WITHOUT}") from error
        # A busy search answers with an error that would otherwise look like "nothing found".
        if "error" not in found:
            break
        time.sleep(ambang.ASSET_WAIT * (turn + 1))
    else:
        reason = found["error"].get("info", "tanpa keterangan")
        raise Gagal(
            f"Wikimedia Commons sedang tidak melayani ({reason}) "
            "Coba lagi sebentar, atau pakai kata yang lebih khusus."
        )
    pages = found.get("query", {}).get("pages", [])
    pages = [p for p in pages if p.get("imageinfo")]
    return sorted(pages, key=lambda p: p.get("index", 0))


def about(page: dict, key: str) -> str:
    """One line of the page's description, without its markup."""
    value = page["imageinfo"][0].get("extmetadata", {}).get(key, {}).get("value", "")
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", str(value)))).strip()


def licence(page: dict) -> str | None:
    """CC0, public domain or CC BY; anything else is None."""
    code = about(page, "License").lower()
    if code.startswith("cc0") or code == "cc-zero":
        return "CC0"
    if re.match(r"(cc-)?pd\b", code):
        return "domain publik"
    if re.fullmatch(r"cc-by(-\d\.\d)?(-[a-z]{2})?", code) and not code.endswith(("sa", "nc", "nd")):
        return "CC BY"
    return None


def allowed(page: dict) -> bool:
    info = page["imageinfo"][0]
    kind = licence(page)
    return (
        kind is not None
        and info.get("mime") in SUFFIXES
        # Trademarks and recognisable people keep rights that a free licence does not lift.
        and not about(page, "Restrictions")
        and (kind != "CC BY" or bool(about(page, "Artist")))
    )


def search(words: str) -> list[dict]:
    found = ask(
        generator="search",
        gsrsearch=f"{words} filetype:bitmap",
        gsrnamespace=6,
        gsrlimit=ambang.ASSET_RESULTS,
        iiurlwidth=ambang.ASSET_SMALL,
    )
    return [
        page
        for page in found
        if allowed(page)
        and max(page["imageinfo"][0]["width"], page["imageinfo"][0]["height"])
        >= ambang.ASSET_MIN_SIDE
    ]


def picture(page: dict) -> bytes:
    info = page["imageinfo"][0]
    address = info.get("thumburl") or info["url"]
    data = musik.fetch(address, ambang.ASSET_MAX_BYTES, "gambar", WITHOUT)
    if cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR) is None:
        raise Gagal(f"{name_of(page)} bukan gambar yang bisa dibuka. Pilih yang lain.")
    return data


def tile(page: dict) -> np.ndarray:
    found = cv2.imdecode(np.frombuffer(picture(page), np.uint8), cv2.IMREAD_COLOR)
    wide, tall = lembar.TILE
    scale = min(wide / found.shape[1], tall / found.shape[0])
    size = (max(1, round(found.shape[1] * scale)), max(1, round(found.shape[0] * scale)))
    small = cv2.cvtColor(cv2.resize(found, size, interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2RGB)
    board = np.zeros((tall, wide, 3), np.uint8)
    top, left = (tall - size[1]) // 2, (wide - size[0]) // 2
    board[top : top + size[1], left : left + size[0]] = small
    return board


def name_of(page: dict) -> str:
    return re.sub(r"^File:|\.\w+$", "", page["title"])


def credit(page: dict, name: str) -> str:
    return "\n".join(
        [
            f"## {name}",
            "",
            f"- Judul: {name_of(page)}",
            f"- Pembuat: {about(page, 'Artist') or 'tidak disebut'}",
            f"- Lisensi: {licence(page)} ({about(page, 'LicenseUrl') or 'tanpa syarat'})",
            f"- Tautan: {page['imageinfo'][0]['descriptionurl']}",
            "",
        ]
    )


def take(project: Path, ident: str) -> Path:
    if not re.fullmatch(r"\d{1,12}", ident):
        raise Gagal(f"'{ident}' bukan nomor dari hasil 'afk aset cari'.")
    found = ask(pageids=ident, iiurlwidth=ambang.ASSET_WIDTH)
    if not found:
        raise Gagal(f"Gambar {ident} tidak ada di Wikimedia Commons. Cari lagi.")
    page = found[0]
    if not allowed(page):
        raise Gagal(
            f"'{name_of(page)}' tidak boleh dipakai: lisensinya bukan CC0, domain publik, atau "
            "CC BY, atau ada hak merek atau orang di dalamnya. Pilih gambar lain."
        )
    stem = re.sub(r"[^A-Za-z0-9]+", "-", name_of(page)).strip("-")[:40] or "gambar"
    name = f"{stem}-{ident}.{SUFFIXES[page['imageinfo'][0]['mime']]}"
    target = project / "edit" / "aset" / name
    target.parent.mkdir(parents=True, exist_ok=True)
    if not target.exists():
        target.write_bytes(picture(page))
    text = credits(project) or "# Kredit\n"
    if f"## {name}\n" not in text:
        page_file(project).write_text(f"{text}\n{credit(page, name)}", encoding="utf-8")
    return target


def page_file(project: Path) -> Path:
    return project / "edit" / "KREDIT.md"


def credits(project: Path) -> str:
    page = page_file(project)
    return page.read_text(encoding="utf-8") if page.exists() else ""


def uncredited(project: Path) -> list[str]:
    """Pictures of this film that no line of KREDIT.md explains."""
    text = credits(project)
    folders = [project / "edit" / "aset", *(project / "edit").glob("adegan*/assets/foto")]
    names = {p.name for folder in folders if folder.is_dir() for p in folder.iterdir()}
    names = {n for n in names if Path(n).suffix.lower() in PICTURES}
    return sorted(n for n in names if not re.search(rf"^(## |- ){re.escape(n)}(:|$)", text, re.M))


def to_mention(project: Path) -> list[str]:
    """Makers who ask to be named: the CC BY pictures."""
    parts = re.split(r"^## ", credits(project), flags=re.M)[1:]
    lines = []
    for part in parts:
        found = dict(re.findall(r"^- (\w+): (.*)$", part, re.M))
        if (project / "edit" / "aset" / part.split("\n")[0]).exists() and found.get(
            "Lisensi", ""
        ).startswith("CC BY"):
            lines.append(f"- {found['Judul']} oleh {found['Pembuat']}, {found['Tautan']}")
    return lines


def main(args) -> int:
    project = Path(args.folder).resolve()
    if args.aksi == "ambil":
        target = take(project, args.id)
        print(f"Gambar: {target}\nKreditnya sudah masuk edit/KREDIT.md.")
        return 0
    found = search(args.kata)
    if not found:
        raise Gagal(f"Tidak ada gambar yang cocok dan boleh dipakai. Coba kata lain. {WITHOUT}")
    with ThreadPoolExecutor(4) as pool:
        tiles = list(pool.map(tile, found))
    labels = [str(page["pageid"]) for page in found]
    folder = project / "edit" / "lembar"
    folder.mkdir(parents=True, exist_ok=True)
    sheets = lembar.draw_sheets(list(zip(tiles, labels, strict=True)), folder, "aset")
    for page in found:
        info = page["imageinfo"][0]
        size = f"{info['width']}x{info['height']}"
        print(f"{page['pageid']}  {size}  {licence(page)}  {name_of(page)}")
    print(f"Lihat dulu gambarnya di {sheets[0]}, lalu: afk aset ambil <folder> <nomor>")
    return 0
