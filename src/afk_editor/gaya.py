"""`afk gaya`: measure finished videos into a reusable style profile."""

import re
from datetime import date
from pathlib import Path

import numpy as np

from . import lembar, media, potongan, teks
from .alat import Gagal, ffmpeg, home, read_json, write_json

LABELS = {
    "shot_median": "panjang shot median (detik)",
    "potongan_per_menit": "potongan per menit",
    "transisi_porsi": "porsi transisi selain hard cut",
    "zoom_per_menit": "zoom per menit (termasuk kamera yang bergerak maju)",
    "teks_porsi": "porsi waktu dengan teks terang yang diam (batas bawah)",
    "teks_posisi": "posisi teks, 0 atas 1 bawah (perkiraan)",
    "teks_huruf": "huruf per baris teks (perkiraan)",
    "terang": "terang rata-rata (0-255)",
    "saturasi": "saturasi rata-rata (0-255)",
    "loudness": "loudness (LUFS)",
}
# Judged by the agent's eyes from the contact sheets (F04).
BY_EYE = ("font", "teks", "pembuka", "penutup", "b_roll")


def loudness(path: Path) -> dict | None:
    """Integrated loudness and true peak, or None when there is no measurable sound."""
    log = ffmpeg(
        ["-i", path, "-vn", "-af", "ebur128=peak=true:framelog=quiet", "-f", "null", "-"],
        "Mengukur loudness",
    )
    level = re.findall(r"I:\s+(-?[\d.]+) LUFS", log)
    peak = re.findall(r"Peak:\s+(-?[\d.]+|-inf) dBFS", log)
    if not level or float(level[-1]) <= -70:
        return None
    return {"lufs": float(level[-1]), "true_peak": float(peak[-1])}


def measure(path: Path, found: dict | None = None) -> tuple[dict, list[float]]:
    """All F04 numbers for one video, plus the moment of each shot's middle."""
    found = found or find(path)
    sound = loudness(path) if media.probe(path)["ada_suara"] else None
    values = {
        **pace(found),
        **teks.measure(found["looks"]),
        "loudness": sound["lufs"] if sound else None,
    }
    edges = [0, *sorted(found["cuts"] + found["soft"]), len(found["change"])]
    middles = [(a + b) / 2 / found["fps"] for a, b in zip(edges, edges[1:], strict=False)]
    return {name: values[name] for name in LABELS}, middles


def find(path: Path) -> dict:
    """The scan of one video with its cuts, transitions and zooms, as frame numbers."""
    seen = potongan.scan(path, media.probe(path))
    cuts, soft = potongan.cuts_and_transitions(seen)
    return seen | {"cuts": cuts, "soft": soft, "zooms": potongan.zooms(seen)}


def pace(found: dict, spans: list[tuple[int, int]] | None = None, edge: int = 0) -> dict:
    """Rhythm, camera and colour of some stretches of frames, or of the whole video.

    The change of picture where a stretch begins or ends, up to `edge` frames in, is not its own.
    """
    spans = spans or [(0, len(found["change"]))]

    def inside(frames: list[int]) -> list[int]:
        return [f for f in frames if any(a + edge < f < b - edge for a, b in spans)]

    cuts, soft = inside(found["cuts"]), inside(found["soft"])
    shots = []
    for a, b in spans:
        shots += np.diff([a, *(f for f in sorted(cuts + soft) if a < f < b), b]).tolist()
    seconds = sum(b - a for a, b in spans) / found["fps"]
    looked = [any(a <= frame < b for a, b in spans) for frame, _ in found["looks"]]

    def level(name: str) -> float | None:
        # Colour is sampled every few frames, so a very short stretch may hold no sample at all.
        return round(float(found[name][looked].mean()), 1) if any(looked) else None

    return {
        "shot_median": round(float(np.median(shots)) / found["fps"], 2),
        "potongan_per_menit": round((len(cuts) + len(soft)) / seconds * 60, 1),
        "transisi_porsi": round(len(soft) / max(len(cuts) + len(soft), 1), 2),
        "zoom_per_menit": round(len(inside(found["zooms"])) / seconds * 60, 1),
        "terang": level("terang"),
        "saturasi": level("saturasi"),
    }


def combine(measured: list[dict]) -> dict:
    result = {}
    for name in LABELS:
        known = [m[name] for m in measured if m[name] is not None]
        result[name] = round(float(np.median(known)), 2) if known else None
    return result


def profile_folder(name: str) -> Path:
    if not re.fullmatch(r"[\w -]+", name):
        raise Gagal(f"Nama profil '{name}' hanya boleh huruf, angka, spasi, dan tanda hubung.")
    return home() / "profil" / name


def load(name: str) -> dict:
    path = profile_folder(name) / "profil.json"
    if not path.exists():
        raise Gagal(f"Profil '{name}' belum ada. Buat dengan: afk gaya buat \"{name}\" <video>.")
    return read_json(path)


def _measure_all(videos: list[str], folder: Path) -> list[dict]:
    measured, tiles = [], []
    for text in videos:
        path = Path(text)
        if not path.is_file():
            raise Gagal(f"{path} tidak ada.")
        print(f"Mengukur {path.name}", flush=True)
        values, middles = measure(path)
        measured.append(values)
        size = media.fit(media.probe(path)["ukuran"], *lembar.TILE)
        # Evenly thinned to one sheet per video; the opening and ending always stay.
        picks = np.unique(np.linspace(0, len(middles) - 1, min(len(middles), 30)).round())
        tiles += [
            (
                media.frame_at(path, middles[int(i)], *size),
                f"{lembar.short_name(path.name)} {media.clock(middles[int(i)])}",
            )
            for i in picks
        ]
    for stale in folder.glob("gaya-*.jpg"):
        stale.unlink()
    lembar.draw_sheets(tiles, folder, "gaya")
    return measured


def create(name: str, videos: list[str]) -> dict:
    folder = profile_folder(name)
    measured = _measure_all(videos, folder / "lembar")
    old = read_json(folder / "profil.json") if (folder / "profil.json").exists() else {}
    profile = {
        "nama": name,
        "dibuat": date.today().isoformat(),
        "jumlah_video": len(measured),
        "ukuran": combine(measured),
        "per_video": measured,
        "mata": old.get("mata", dict.fromkeys(BY_EYE)),
        "aturan": old.get("aturan", []),
    }
    write_json(folder / "profil.json", profile)
    return profile


def merge(project: Path, name: str, references: list[str]) -> dict:
    """Project references win over the profile, and every value names its source (AC-10)."""
    base = None if name == "-" else load(name)
    if base is None and not references:
        raise Gagal("Belum ada profil dan belum ada referensi. Beri salah satunya.")
    values = {}
    if base:
        source = f"profil {name}"
        values = {k: {"nilai": v, "sumber": source} for k, v in base["ukuran"].items()}
    if references:
        names = ", ".join(Path(r).name for r in references)
        fresh = combine(_measure_all(references, project / "edit" / "lembar"))
        for key, value in fresh.items():
            if value is not None or key not in values:
                values[key] = {"nilai": value, "sumber": f"referensi {names}"}
    result = {
        "profil": base["nama"] if base else None,
        "ukuran": values,
        "mata": base["mata"] if base else dict.fromkeys(BY_EYE),
        "aturan": base["aturan"] if base else [],
    }
    write_json(project / "edit" / "gaya.json", result)
    return result


def correct(project: Path, name: str, topic: str, text: str) -> list[str]:
    """Remember a correction; the second project that needs it makes it a rule (AC-31)."""
    folder = profile_folder(name)
    path = folder / "koreksi.json"
    noted = read_json(path)["koreksi"] if path.exists() else []
    topic = topic.strip().lower()
    others = {n["proyek"] for n in noted if n["topik"] == topic} - {str(project)}
    noted.append(
        {
            "topik": topic,
            "teks": text,
            "proyek": str(project),
            "tanggal": date.today().isoformat(),
        }
    )
    write_json(path, {"koreksi": noted})
    if not others:
        topics = ", ".join(sorted({n["topik"] for n in noted}))
        return [f"Koreksi '{topic}' dicatat di profil {name}. Topik yang pernah ada: {topics}."]
    profile = load(name)
    rules = [r for r in profile["aturan"] if r["topik"] != topic]
    rules.append({"topik": topic, "teks": text, "tanggal": date.today().isoformat()})
    write_json(folder / "profil.json", profile | {"aturan": rules})
    count = len(others) + 1
    return [
        f"Koreksi '{topic}' sudah muncul di {count} proyek, jadi disimpan sebagai aturan gaya "
        f"{name}: {text}",
        "Beri tahu pengguna bahwa aturan ini sekarang berlaku di proyek berikutnya.",
    ]


def main(args) -> int:
    if args.aksi == "koreksi":
        project = Path(args.folder).resolve()
        merged = project / "edit" / "gaya.json"
        name = args.profil or (read_json(merged)["profil"] if merged.exists() else None)
        if not name:
            raise Gagal("Proyek ini tidak memakai profil. Tambahkan --profil <nama>.")
        load(name)
        print("\n".join(correct(project, name, args.topik, args.teks)))
        return 0
    if args.aksi == "buat":
        profile = create(args.nama, args.video)
        values = profile["ukuran"]
        print(f"Profil '{args.nama}' dari {profile['jumlah_video']} video:")
        print(f"Lembar gambarnya di {profile_folder(args.nama) / 'lembar'}.")
    elif args.aksi == "gabung":
        merged = merge(Path(args.folder).resolve(), args.nama, args.referensi)
        values = {k: f"{v['nilai']} ({v['sumber']})" for k, v in merged["ukuran"].items()}
    else:
        profile = load(args.nama)
        values = {**profile["ukuran"], "mata": profile["mata"], "aturan": profile["aturan"]}
    for key, value in values.items():
        print(f"- {LABELS.get(key, key)}: {value}")
    return 0
