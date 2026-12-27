"""`afk musik`: map the beats of a song, or find one that may legally be used."""

import json
import re
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import librosa
import numpy as np

from . import ambang, media
from .alat import Gagal, home, read_json, write_json

API = "https://api.openverse.org/v1/audio/"
AGENT = {"User-Agent": "Mozilla/5.0 (compatible; free media search script)"}
NAMES = {"cc0": "CC0", "pdm": "domain publik", "by": "CC BY"}
WITHOUT = (
    "Pakai suara asli saja: tulis 'Musik: tanpa musik' di BRIEF.md, lalu sebut saat "
    "menyerahkan bahwa musiknya belum ada."
)


def beat_map(song: Path) -> dict:
    """Beats, phrases and energy of a song, in seconds from its start."""
    if not song.is_file():
        raise Gagal(f"File musik {song} tidak ada.")
    rate, hop = 22050, 256
    samples = media.audio(song, rate)
    if len(samples) < rate or np.abs(samples).max() < 1e-4:
        raise Gagal(f"{song.name} kosong atau terlalu pendek untuk dipetakan.")
    onset = librosa.onset.onset_strength(y=samples, sr=rate, hop_length=hop)
    tempo, found = librosa.beat.beat_track(onset_envelope=onset, sr=rate, hop_length=hop)
    around = [onset[max(0, f - 2) : f + 3].max() for f in found]
    clarity = float(np.median(around) / (np.mean(onset) + 1e-9)) if len(found) else 0.0
    beats = [settle(samples, rate, f * hop / rate) for f in found]
    energy = []
    for start in range(0, len(beats) - 1, 4):
        end = beats[min(start + 4, len(beats) - 1)]
        part = samples[round(beats[start] * rate) : round(end * rate)]
        energy.append(float(np.sqrt(np.mean(part**2))) if len(part) else 0.0)
    top = max(energy, default=0) or 1
    return {
        "berkas": str(song),
        "sha256": media.sha256(song),
        "durasi": round(len(samples) / rate, 3),
        "bpm": round(float(np.atleast_1d(tempo)[0]), 1),
        "jelas": len(beats) >= 8 and clarity >= ambang.BEAT_CLARITY,
        "kejelasan": round(clarity, 2),
        "beat": [round(b, 3) for b in beats],
        "akhir_frasa": [round(b, 3) for b in beats[:: ambang.BEATS_PER_PHRASE]][1:],
        "energi_per_4_beat": [round(e / top, 2) for e in energy],
    }


def settle(samples: np.ndarray, rate: int, at: float) -> float:
    """The tracker reports energy-frame times; the hit itself is where the level leaps."""
    size = rate // 200
    start = max(0, round((at - 0.06) * rate))
    part = samples[start : round((at + 0.06) * rate)]
    steps = len(part) // size
    if steps < 4:
        return at
    level = np.sqrt((part[: steps * size].reshape(steps, size) ** 2).mean(axis=1))
    rise = np.diff(level)
    best = int(np.argmax(rise))
    if rise[best] <= 0.25 * level.max():
        return at
    return (start + (best + 1) * size) / rate


def current_map(project: Path, plan: dict) -> dict:
    """The saved beat map, rebuilt when the plan points at another song."""
    song = song_path(project, plan["musik"]["berkas"])
    saved = project / "edit" / "beat.json"
    if saved.exists() and song.is_file():
        found = read_json(saved)
        if found["sha256"] == media.sha256(song):
            return found
    found = beat_map(song)
    write_json(saved, found)
    return found


def fetch(url: str, limit: int = ambang.MUSIC_MAX_BYTES, what="musik", without=WITHOUT) -> bytes:
    if not url.startswith("https://"):
        raise Gagal(f"Alamat {what} {url} bukan https, jadi tidak diambil. {without}")
    try:
        with urllib.request.urlopen(
            urllib.request.Request(url, headers=AGENT), timeout=ambang.MUSIC_TIMEOUT
        ) as answer:
            data = answer.read(limit + 1)
    except (urllib.error.URLError, TimeoutError, ConnectionError) as error:
        raise Gagal(f"Pencarian {what} gagal ({error}). Coba lagi nanti. {without}") from error
    if len(data) > limit:
        raise Gagal(f"File {what} lebih besar dari {limit // 10**6} MB. Pilih yang lain.")
    return data


def ask(address: str) -> dict:
    try:
        return json.loads(fetch(address))
    except json.JSONDecodeError as error:
        raise Gagal(f"Jawaban Openverse tidak terbaca. {WITHOUT}") from error


def allowed(item: dict) -> bool:
    """Checked again here: the search filter is a request, not a promise (AC-19)."""
    return (
        item.get("license") in ambang.MUSIC_LICENSES
        and bool(item.get("url"))
        and bool(item.get("foreign_landing_url"))
        and (item["license"] != "by" or bool(item.get("creator")))
    )


def search(words: str) -> list[dict]:
    query = {"q": words, "license": ",".join(ambang.MUSIC_LICENSES), "page_size": 20}
    found = ask(f"{API}?{urllib.parse.urlencode(query)}").get("results", [])
    return [
        item
        for item in found
        if allowed(item) and (item.get("duration") or 0) / 1000 >= ambang.MUSIC_MIN_SECONDS
    ]


def one_line(text) -> str:
    return re.sub(r"[\s|]+", " ", str(text or "tidak disebut")).strip()


def credit(item: dict, name: str) -> str:
    version = f" {item['license_version']}" if item.get("license_version") else ""
    lines = [
        f"## {name}",
        "",
        f"- Judul: {one_line(item.get('title'))}",
        f"- Pembuat: {one_line(item.get('creator'))}",
        f"- Lisensi: {NAMES[item['license']]}{version} ({one_line(item.get('license_url'))})",
        f"- Tautan: {one_line(item['foreign_landing_url'])}",
    ]
    return "\n".join(lines) + "\n"


def take(project: Path, ident: str) -> Path:
    if not re.fullmatch(r"[0-9a-f-]{36}", ident):
        raise Gagal(f"'{ident}' bukan id dari hasil 'afk musik cari'.")
    item = ask(f"{API}{ident}/")
    if not allowed(item):
        raise Gagal(
            f"Lisensi '{item.get('license')}' tidak boleh dipakai. "
            "Yang diterima hanya CC0, domain publik, dan CC BY. Pilih lagu lain."
        )
    suffix = re.sub(r"\W", "", str(item.get("filetype") or "mp3"))[:4]
    stem = re.sub(r"[^A-Za-z0-9]+", "-", one_line(item.get("title"))).strip("-")[:40] or "lagu"
    target = home() / "musik" / f"{stem}-{ident[:8]}.{suffix}"
    target.parent.mkdir(parents=True, exist_ok=True)
    if not target.exists():
        temp = target.with_name("sebagian-" + target.name)
        temp.write_bytes(fetch(item["url"]))
        temp.replace(target)
    page = project / "edit" / "KREDIT.md"
    page.parent.mkdir(parents=True, exist_ok=True)
    text = page.read_text(encoding="utf-8") if page.exists() else "# Kredit musik\n"
    if f"## {target.name}\n" not in text:
        page.write_text(f"{text}\n{credit(item, target.name)}", encoding="utf-8")
    return target


def uncredited(project: Path, plan: dict) -> bool:
    """A downloaded song without its credit may not be handed over."""
    return downloaded(project, plan) is not None and credit_of(project, plan) is None


def song_path(project: Path, name: str) -> Path:
    """A song is named relative to the footage folder, or by its full path."""
    path = Path(name)
    return path if path.is_absolute() else project / path


def downloaded(project: Path, plan: dict) -> str | None:
    """The library name of this song if it came from the search, even when copied since."""
    music = plan.get("musik")
    if not music:
        return None
    song = song_path(project, music["berkas"])
    if not song.is_file():
        return song.name if song.parent == home() / "musik" else None
    for known in sorted((home() / "musik").glob("*")):
        if known == song or (
            known.stat().st_size == song.stat().st_size
            and media.sha256(known) == media.sha256(song)
        ):
            return known.name
    return None


def credit_of(project: Path, plan: dict) -> str | None:
    """Only the lines about the song that is really used."""
    page = project / "edit" / "KREDIT.md"
    name = downloaded(project, plan)
    if name is None or not page.exists():
        return None
    found = re.search(
        rf"^## {re.escape(name)}\n.*?(?=^## |\Z)", page.read_text(encoding="utf-8"), re.M | re.S
    )
    return found[0].strip() if found else None


def main(args) -> int:
    if args.aksi == "peta":
        project = Path(args.folder).resolve()
        song = song_path(project, args.lagu)
        found = beat_map(song if song.is_file() else Path(args.lagu).resolve())
        write_json(project / "edit" / "beat.json", found)
        print(f"{found['bpm']} BPM, {len(found['beat'])} beat, {found['durasi']:.1f} detik.")
        print(f"Akhir frasa: {', '.join(media.clock(t) for t in found['akhir_frasa'])}")
        print(f"Energi per 4 beat: {found['energi_per_4_beat']}")
        if not found["jelas"]:
            print("Beat lagu ini tidak jelas, jadi potongan tidak dipaksa mengikutinya.")
    elif args.aksi == "cari":
        found = search(args.kata)
        if not found:
            raise Gagal(f"Tidak ada musik yang cocok dan boleh dipakai. {WITHOUT}")
        for item in found:
            print(
                f"{item['id']}  {media.clock(item['duration'] / 1000)}  "
                f"{NAMES[item['license']]}  {one_line(item.get('title'))} - "
                f"{one_line(item.get('creator'))}"
            )
    else:
        target = take(Path(args.folder).resolve(), args.id)
        print(f"Musik: {target}\nKreditnya sudah masuk edit/KREDIT.md.")
    return 0
