"""The highlight looks: what a plan may ask of them, what they show, and drawing them.

Each look is a module in `montase_alat` with its own kinds of shots. A plan chooses shots; it
never brings code. Every shot becomes a description that holds all its picture depends on, so
revising one leaves the others alone (AC-30).
"""

import os
import subprocess
import zlib
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import NamedTuple

import numpy as np

from . import ambang, brief, dinamis, edl, grafis, media, orang, subtitle
from .alat import Gagal
from .montase_alat import editorial, kinetik, konser, layar, majalah, perjalanan, recap
from .montase_alat.cahaya import accents
from .montase_alat.huruf import Type, missing, too_long
from .montase_alat.jenis import Kind

# Raised when a change here or in `montase_alat` would make cached pictures look different.
VERSION = 1
LOOKS = {
    "recap": recap,
    "konser": konser,
    "kinetik": kinetik,
    "perjalanan": perjalanan,
    "majalah": majalah,
    "editorial": editorial,
}
# These write the running time or let it move the light, so a shot also depends on its place.
CLOCKED = ("kinetik", "perjalanan", "majalah")
# Only this look melts one shot into the next, and only this one draws the speech itself.
MELTS, SPEAKS = "perjalanan", "editorial"
ITEM_KEYS = {"sumber", "masuk", "fokus", "zoom", "terang", "negatif"}
# Rows of a big word, in the types that are set tight enough to stack
STACKED = 2


def wanted(plan: dict) -> bool:
    return bool(plan.get("montase"))


def kind_of(plan: dict, cut: dict) -> Kind:
    return LOOKS[plan["montase"]].KINDS[cut["shot"]["jenis"]]


# --- what a plan may say ------------------------------------------------------------------


def _number(low: float, high: float):
    def check(value) -> str | None:
        fine = isinstance(value, (int, float)) and not isinstance(value, bool)
        return None if fine and low <= value <= high else f"harus angka {low} sampai {high}"

    return check


def _whole(low: int, high: int):
    def check(value) -> str | None:
        fine = isinstance(value, int) and not isinstance(value, bool) and low <= value <= high
        return None if fine else f"harus angka bulat {low} sampai {high}"

    return check


def _numbers(words: str, *limits: tuple[float, float]):
    def check(value) -> str | None:
        fine = isinstance(value, list) and len(value) == len(limits)
        if fine and not any(_number(*b)(v) for v, b in zip(value, limits, strict=True)):
            return None
        return f"harus {words}"

    return check


def _yes(value) -> str | None:
    return None if isinstance(value, bool) else "harus true atau false"


def _text(value) -> str | None:
    return None if isinstance(value, str) and value.strip() else "harus tulisan"


def _way(value) -> str | None:
    known = (*layar.WHIPS, "larut")
    return None if value in known else f"harus salah satu dari {', '.join(known)}"


def _translation(value) -> str | None:
    fine = isinstance(value, list) and all(
        isinstance(line, list)
        and len(line) == 3
        and not any(_number(0, 1e6)(v) for v in line[:2])
        and line[0] < line[1]
        and not _text(line[2])
        for line in value
    )
    return None if fine else 'harus daftar [detik mulai, detik selesai, "teks"] di klip asli'


LIMITS = ambang.SHOT_LIMITS
_SHARE = LIMITS["bagian gambar"]
_VIEW = _numbers(
    f"[kiri-kanan, atas-bawah, zoom 1-{ambang.ZOOM_MAX}, putar -{ambang.SHOT_TURN} sampai "
    f"{ambang.SHOT_TURN}]",
    _SHARE,
    _SHARE,
    LIMITS["zoom"],
    LIMITS["putar"],
)
CAMERA = {
    "dari": _VIEW,
    "ke": _VIEW,
    "masuk": _way,
    "keluar": _way,
    "lama": _number(*LIMITS["lama"]),
    "laju": _numbers(
        "[cepat, pelan, detik melambat]", LIMITS["laju"], LIMITS["laju"], LIMITS["melambat"]
    ),
    "terang": _number(*LIMITS["terang"]),
    "hentak": _number(*LIMITS["hentak"]),
    "lengkung": _yes,
    "bareng": _yes,
}
OWN = {
    "kilau": _yes,
    "letak": _numbers("[x 300-780, y 900-1560]", LIMITS["letak x"], LIMITS["letak y"]),
    "mengecil": _yes,
    "membuka": _yes,
    "bidang": _numbers("[kiri, atas, kanan, bawah], semuanya 0 sampai 1", *[_SHARE] * 4),
    "saat": _number(*LIMITS["saat"]),
    "detik": _number(*LIMITS["detik"]),
    "balik": _yes,
    "judul": _yes,
    "negatif": _yes,
    "rentang": _number(*LIMITS["rentang"]),
    "jumlah_pose": _whole(*LIMITS["jumlah_pose"]),
    "langit": _yes,
    "teks": _text,
    "tinggi": _number(*LIMITS["tinggi"]),
    "kata": _text,
    "kertas": _text,
    "merah": _yes,
    "nama": _text,
    "gambar": _text,
    "terjemahan": _translation,
}


def _items(kind: Kind, shot: dict, clips: dict) -> list[str]:
    low, high = kind.items
    items = shot.get("isi")
    if not high:
        return ["'isi' tidak dipakai di shot ini"] if items is not None else []
    if not isinstance(items, list) or not low <= len(items) <= high:
        many = str(low) if low == high else f"{low} sampai {high}"
        return [f"'isi' harus daftar {many} gambar"]
    wrong = []
    for n, item in enumerate(items, 1):
        name = f"'isi' ke-{n}"
        source = item.get("sumber") if isinstance(item, dict) else None
        if not isinstance(source, str) or source not in clips:
            wrong.append(f"{name} harus menyebut 'sumber' yang ada di inventaris")
            continue
        if clips[source].get("narasi"):
            wrong.append(f"{name}: {source} rekaman suara, tidak punya gambar")
        if odd := sorted(set(item) - ITEM_KEYS):
            wrong.append(f"{name}: {', '.join(odd)} tidak dikenal")
        last = clips[item["sumber"]]["durasi"]
        checks = {
            "masuk": _number(0, last),
            "fokus": _numbers("dua angka 0 sampai 1", _SHARE, _SHARE),
            "zoom": _number(1, ambang.ZOOM_MAX),
            "terang": CAMERA["terang"],
            "negatif": _yes,
        }
        for key, check in checks.items():
            if (key in item or key == "masuk") and (fault := check(item.get(key))):
                wrong.append(f"{name}: '{key}' {fault}")
    return wrong


def _shot(plan: dict, cut: dict, clips: dict) -> list[str]:
    """What is wrong with one shot, on its own."""
    kinds, shot = LOOKS[plan["montase"]].KINDS, cut.get("shot")
    asked = shot.get("jenis") if isinstance(shot, dict) else None
    if not isinstance(asked, str) or asked not in kinds:
        return [f"jenis shot '{asked}' tidak dikenal. Pilih dari {', '.join(kinds)}"]
    kind, wrong = kinds[asked], []
    if kind.shows in ("gerak", "diam") and clips[cut["sumber"]].get("narasi"):
        wrong.append(f"{cut['sumber']} rekaman suara, tidak punya gambar. Pilih klip lain")
    known = {key: OWN[key] for key in kind.keys}
    # Pages without footage and shots of several pictures have no camera of their own.
    if kind.shows in ("gerak", "diam"):
        known |= CAMERA
    if kind.asked:
        known["judul"] = _yes
    for key, value in shot.items():
        if key in ("jenis", "isi"):
            continue
        if key not in known:
            wrong.append(f"'{key}' tidak dipakai di shot '{shot['jenis']}'")
        elif fault := known[key](value):
            wrong.append(f"'{key}' {fault}")
    wrong += [f"shot '{shot['jenis']}' butuh '{k}'" for k in kind.needs if k not in shot]
    wrong += _items(kind, shot, clips)
    if "bidang" in shot and "bidang" in known and not wrong:
        left, top, right, bottom = shot["bidang"]
        if min(right - left, bottom - top) < ambang.FIELD_LEAST:
            wrong.append("'bidang' terlalu sempit, urutannya kiri, atas, kanan, bawah")
    if (
        kind.shows == "diam"
        and not wrong
        and shot.get("detik", 0) >= clips[cut["sumber"]]["durasi"]
    ):
        wrong.append("'detik' di luar klip")
    if not wrong:
        wrong += _timing(plan, cut, kind)
    if effects := {e["jenis"] for e in cut.get("efek", [])} - {"lambat", "cepat"}:
        wrong.append(f"efek {', '.join(sorted(effects))} tidak dipakai, gaya ini mengurusnya")
    return wrong


def _timing(plan: dict, cut: dict, kind: Kind) -> list[str]:
    """Fields that only work when the shot is long enough or its sound allows it."""
    shot, fps = cut["shot"], plan["fps"]
    count = edl.frame_count(cut, fps)
    wrong = []
    if shot.get("saat", 0) >= count / fps:
        wrong.append(f"'saat' harus sebelum shotnya habis, di {count / fps:.2f} detik")
    if kind.shows == "bergiliran" and count < len(shot["isi"]) * ambang.TURN_FRAMES:
        least = len(shot["isi"]) * ambang.TURN_FRAMES / fps
        wrong.append(
            f"{len(shot['isi'])} gambar butuh paling sedikit {least:.2f} detik. "
            "Panjangkan atau kurangi 'isi'"
        )
    if "laju" in shot and cut.get("suara", "asli") == "asli":
        wrong.append("'laju' membuat gambar lepas dari ucapan. Hapus, atau pakai suara lain")
    return wrong


def _joins(plan: dict) -> list[str]:
    """A whip out of one shot needs the same whip into the next (AC-54)."""
    wrong, cuts = [], plan["potongan"]
    for one, two in zip([None, *cuts], [*cuts, None], strict=True):
        leaves = one["shot"].get("keluar") if one else None
        enters = two["shot"].get("masuk") if two else None
        where = f"Potongan {(one or two)['id']}"
        if leaves == "larut":
            if plan["montase"] != MELTS:
                wrong.append(f"{where}: larut hanya ada di gaya {MELTS}.")
            elif two is None or enters:
                wrong.append(f"{where}: larut butuh potongan berikutnya tanpa 'masuk'.")
            elif edl.frame_count(two, plan["fps"]) < ambang.DISSOLVE * plan["fps"]:
                wrong.append(
                    f"{where}: larut butuh potongan berikutnya paling sedikit "
                    f"{ambang.DISSOLVE} detik."
                )
            continue
        if leaves != enters:
            wrong.append(
                f"{where}: sapuan 'keluar' ({leaves or 'tidak ada'}) harus sama dengan 'masuk' "
                f"potongan sesudahnya ({enters or 'tidak ada'})."
            )
        elif leaves:
            for cut in (one, two):
                if not kind_of(plan, cut).whips:
                    kind = cut["shot"]["jenis"]
                    wrong.append(f"Potongan {cut['id']}: shot '{kind}' tidak bisa disapu.")
    return wrong


def shape(project: Path, plan: dict, clips: dict) -> list[str]:
    """Faults that would trip the other rules, so they are named first."""
    if not wanted(plan):
        return (
            ["'shot' hanya untuk 'montase'."] if any("shot" in c for c in plan["potongan"]) else []
        )
    wrong = []
    if plan["jenis"] != "event":
        wrong.append("'montase' hanya untuk jenis event.")
    wide, tall = plan["ukuran"]
    if wide * layar.H != tall * layar.W:
        wrong.append("'montase' dibuat untuk 9:16. Pakai ukuran [1080, 1920].")
    for key in ("sisipan", "adegan", "gaya_gambar"):
        if plan.get(key):
            wrong.append(f"'{key}' tidak bisa bersama 'montase'.")
    if not isinstance(plan.get("judul"), str) or not plan["judul"].strip():
        wrong.append("'montase' butuh 'judul'. Pindah baris ditulis \\n.")
    for cut in plan["potongan"]:
        name = f"Potongan {cut['id']}"
        found = _shot(plan, cut, clips)
        wrong += [f"{name}: {fault}." for fault in found]
        picture = None if found else cut["shot"].get("gambar")
        if picture and not _asset(project, picture).is_file():
            wrong.append(f"{name}: gambar {picture} tidak ada di edit/aset.")
    if wrong := wrong or _joins(plan):
        return wrong
    return [
        f"Potongan {plan['potongan'][piece.cut]['id']}: {piece.source} habis di "
        f"{media.clock(clips[piece.source]['durasi'])}, shot ini butuh sampai "
        f"{media.clock(piece.end)}."
        for piece in shown(plan)
        if piece.end > clips[piece.source]["durasi"] + 1 / plan["fps"]
    ]


# --- what is written and what is seen -----------------------------------------------------


def _moment(shot: dict, kind: Kind, seconds: float) -> float:
    """When the light turns in a shot, chosen by the plan or by the look."""
    return shot.get("saat", round(seconds * kind.moment, 3))


def titled(kind: Kind, shot: dict) -> bool:
    return bool(kind.title) and bool(not kind.asked or shot.get("judul"))


def _shows_title(plan: dict, cut: dict) -> bool:
    return titled(kind_of(plan, cut), cut["shot"])


def _title_after(plan: dict, cut: dict) -> float:
    """Seconds into a shot until its title can be read."""
    kind = kind_of(plan, cut)
    turns = _moment(cut["shot"], kind, cut["jumlah"] / plan["fps"]) if kind.moment else 0
    return kind.after + turns


def title_times(plan: dict) -> list[float]:
    """Every second at which the title has become readable."""
    return [
        cut["awal"] / plan["fps"] + _title_after(plan, cut)
        for cut in edl.timeline(plan)
        if _shows_title(plan, cut)
    ]


def titles(plan: dict) -> list[str]:
    """The title fits, is there in time and stays long enough to be read (AC-52)."""
    wrong, rows, readable = [], plan["judul"].split("\n"), title_times(plan)
    for cut in edl.timeline(plan):
        if not _shows_title(plan, cut):
            continue
        kind, seconds = kind_of(plan, cut), cut["jumlah"] / plan["fps"]
        kinds = kind.title * kind.rows if len(kind.title) == 1 else kind.title
        after = _title_after(plan, cut)
        name = f"Potongan {cut['id']} ({cut['shot']['jenis']})"
        if len(rows) > len(kinds):
            wrong.append(f"{name}: judul paling banyak {len(kinds)} baris.")
        elif long := [r for r, k in zip(rows, kinds, strict=False) if too_long(r, k)]:
            wrong.append(f"{name}: judul '{long[0]}' terlalu panjang. Pecah atau pendekkan.")
        if seconds < after + ambang.TITLE_READ:
            least = after + ambang.TITLE_READ
            wrong.append(f"{name}: judul butuh paling sedikit {least:.1f} detik untuk terbaca.")
    # Another part of the film may be the one that shows it.
    if not readable and "bagian_ke" in plan:
        opens = plan["montase"] == "recap" and not edl.start(plan)
        if opens and edl.length(plan) > ambang.TITLE_BY:
            wrong.append(
                f"Nama acara harus terbaca paling lambat detik {ambang.TITLE_BY:.0f}. Pakai shot "
                "berjudul di bagian ini."
            )
        return wrong
    if not readable:
        kinds = [k for k, v in LOOKS[plan["montase"]].KINDS.items() if v.title]
        wrong.append(f"Judul belum pernah tampil. Shot yang memuatnya: {', '.join(kinds)}.")
    elif plan["montase"] == "recap" and not edl.start(plan) and readable[0] > ambang.TITLE_BY:
        wrong.append(
            f"Judul baru terbaca di {media.clock(readable[0])}. Nama acara harus terbaca "
            f"paling lambat detik {ambang.TITLE_BY:.0f}."
        )
    return wrong


def _written(plan: dict) -> list[tuple[str, str, Type | None]]:
    """Where, what and how set: every text a plan brings to the screen."""
    found = [("Judul", plan["judul"].replace("\n", " "), None)]
    settings: dict[int, Type] = {}
    for cut in plan["potongan"]:
        kind, name = kind_of(plan, cut), f"Potongan {cut['id']}"
        for key, setting in kind.texts.items():
            if key.startswith("info "):
                settings.setdefault(int(key[5:]), setting)
            elif key in cut["shot"]:
                found.append((name, cut["shot"][key], setting))
        lines = cut["shot"].get("terjemahan", [])
        found += [(name, line[2], editorial.LINE) for line in lines]
    for n, text in enumerate(plan.get("info", []), 1):
        found.append((f"Info ke-{n}", text, settings.get(n)))
    return found


def texts(project: Path, plan: dict, clips: dict) -> list[str]:
    wrong, items = [], []
    title_fonts = sorted({t.font for c in plan["potongan"] for t in kind_of(plan, c).title})
    shown = {k for c in plan["potongan"] for k in kind_of(plan, c).texts}
    for n in range(1, len(plan.get("info", [])) + 1):
        if f"info {n}" not in shown:
            wrong.append(f"Info ke-{n} tidak pernah tampil di shot yang dipilih. Hapus.")
    free = {grafis.plain(text): why for text, why in plan.get("bukan_fakta", {}).items()}
    for where, text, setting in _written(plan):
        if setting and text.count("\n") >= (STACKED if setting.leading < 1 else 1):
            wrong.append(f"{where}: tulisan '{text}' terlalu banyak baris.")
        elif setting and too_long(text, setting):
            wrong.append(f"{where}: tulisan '{text}' terlalu panjang untuk layar.")
        for font in [setting.font] if setting else title_fonts:
            if odd := missing(text, font):
                wrong.append(f"{where}: huruf '{odd}' tidak ada di font {font}. Ganti ejaannya.")
        why = free.get(grafis.plain(text))
        items.append({"teks": text, "fakta": f"bukan: {why}" if why else None})
    known = grafis.facts(project) | {
        grafis.plain(" ".join(w["kata"] for w in edl.spoken(project, plan, clips))): "ucapan"
    }
    return wrong + [
        fault.replace('tandai data-fakta="bukan: alasan"', "isi 'bukan_fakta' di edl.json")
        for fault in grafis.unproven(items, known)
    ]


class Shown(NamedTuple):
    """One stretch of a clip the viewer really sees."""

    cut: int
    source: str
    start: float
    end: float
    # When it comes on screen and for how long, in frames
    at: int
    count: int
    still: bool


def shown(plan: dict) -> list[Shown]:
    """The footage of the film in viewing order, inside shots with several pictures too."""
    fps, result = plan["fps"], []
    for number, cut in enumerate(edl.timeline(plan)):
        shot, how = cut["shot"], kind_of(plan, cut).shows
        at, count = cut["awal"], cut["jumlah"]
        begin, end = cut["masuk"], cut["masuk"] + count / fps * edl.speed(cut)

        def add(source, start, stop, still=False, number=number, at=at, count=count):
            result.append(Shown(number, source, start, stop, at, count, still))

        if how == "gerak":
            if "rentang" in shot:
                end = begin + shot["rentang"]
            if shot.get("keluar") == "larut":
                end += ambang.DISSOLVE * edl.speed(cut)
            reach = kind_of(plan, cut).beside
            add(cut["sumber"], max(0.0, begin - reach), end + reach)
        elif how == "diam":
            second = shot.get("detik", begin)
            add(cut["sumber"], second - 1 / fps, second + 1 / fps, True)
        elif how == "isi diam":
            for item in shot["isi"]:
                add(item["sumber"], item["masuk"] - 1 / fps, item["masuk"] + 1 / fps, True)
        elif how == "isi":
            for item in shot["isi"]:
                add(item["sumber"], item["masuk"], item["masuk"] + count / fps)
        elif how == "bergiliran":
            spans = recap.turns(count, len(shot["isi"]))
            for item, (first, last) in zip(shot["isi"], spans, strict=True):
                stop = item["masuk"] + (last - first) / fps
                add(item["sumber"], item["masuk"], stop, at=at + first, count=last - first)
    return result


def translated(plan: dict) -> set[int]:
    """Cuts whose captions are a translation, so no word on screen has to match a heard one."""
    return {n for n, cut in enumerate(plan["potongan"]) if "terjemahan" in cut.get("shot", {})}


def _asset(project: Path, name: str) -> Path:
    return project / "edit" / "aset" / Path(name).name


def pictures(project: Path, plan: dict) -> list[Path]:
    """The still pictures the shots use, so a replaced one counts as a changed plan."""
    shots = [cut.get("shot", {}) for cut in plan["potongan"]]
    names = {shot["gambar"] for shot in shots if "gambar" in shot}
    return [_asset(project, name) for name in sorted(names)]


def sources(plan: dict) -> set[str]:
    names = {cut["sumber"] for cut in plan["potongan"]}
    shots = [cut.get("shot", {}) for cut in plan["potongan"]]
    return (names | {item["sumber"] for s in shots for item in s.get("isi", [])}) - {edl.BLANK}


# --- shots that follow the song -----------------------------------------------------------


def _song_second(plan: dict, cut: dict) -> float:
    return plan["musik"].get("masuk", 0.0) + cut["awal"] / plan["fps"]


def out_of_tune(plan: dict) -> list[str]:
    """A singer's lips stay with the song (AC-51)."""
    wrong = []
    for cut in edl.timeline(plan):
        if not cut["shot"].get("bareng"):
            continue
        name = f"Potongan {cut['id']}"
        if not plan.get("musik"):
            wrong.append(f"{name}: 'bareng' butuh musik.")
        elif edl.speed(cut) != 1 or cut["shot"].get("laju"):
            wrong.append(f"{name}: shot 'bareng' tidak boleh dipercepat atau diperlambat.")
        elif abs(cut["masuk"] - _song_second(plan, cut)) > 1 / plan["fps"]:
            wrong.append(
                f"{name}: 'bareng' harus mulai di detik {_song_second(plan, cut):.2f} klipnya, "
                f"sama dengan detik lagu. Sekarang {cut['masuk']:.2f}."
            )
    return wrong


def retune(plan: dict) -> None:
    """After cuts moved, put the shots that follow the song back on it."""
    for cut, placed in zip(plan["potongan"], edl.timeline(plan), strict=True):
        if cut["shot"].get("bareng"):
            length = cut["keluar"] - cut["masuk"]
            cut["masuk"] = round(_song_second(plan, placed), 4)
            cut["keluar"] = round(cut["masuk"] + length, 4)


def problems(project: Path, plan: dict, clips: dict) -> list[str]:
    if not wanted(plan):
        return []
    return titles(plan) + texts(project, plan, clips) + out_of_tune(plan)


# --- descriptions -------------------------------------------------------------------------


def _footage(project: Path, plan: dict, clips: dict, lut, source: str, look=None) -> dict:
    clip = clips[source]
    return {
        "sumber": (project / source).as_posix(),
        "sha": clip["sha256"],
        "fps": min(clip["fps"], 60),
        "ukuran": clip["ukuran"],
        "hdr": clip["hdr"],
        "lut": lut,
        "warna": look,
        "simpan": (project / "edit" / "bagian" / "orang").as_posix(),
    } | media.standing(clip)


def _stretch(spec: dict, clip: dict, start: float, end: float) -> dict:
    """The seconds to decode, with room for the shutter and for shots that look back."""
    before, after = ambang.PANEL_APART * 2 + 0.1, ambang.DISSOLVE + 0.2
    span = max(0.0, start - before), min(clip["durasi"], end + after)
    return spec | {"awal": round(span[0], 4), "akhir": round(span[1], 4)}


def _lines(project: Path, plan: dict, cut: dict, number: int, words: list[dict], spelling: str):
    """What is said in this shot, in its own time: translated, or as it was heard."""
    if "terjemahan" in cut["shot"]:
        speed = edl.speed(cut)
        return [
            [(a - cut["masuk"]) / speed, (b - cut["masuk"]) / speed, text]
            for a, b, text in cut["shot"]["terjemahan"]
        ]
    mine, begin = [w for w in words if w["potongan"] == number], cut["awal"] / plan["fps"]
    groups = subtitle.captions(mine, spelling, 6, ambang.SUBTITLE_LETTERS - 10)
    times = subtitle.spans(groups, [begin + cut["jumlah"] / plan["fps"]])
    return [
        [round(a - begin, 3), round(b - begin, 3), " ".join(w["kata"] for w in group)]
        for (a, b), group in zip(times, groups, strict=True)
    ]


def describe(project: Path, plan: dict, clips: dict, looks, words=(), spelling="") -> tuple:
    """The film and its shots, each with all that shapes its picture."""
    lut = looks[0]
    lut = [lut.as_posix(), media.sha256(lut)] if lut else None
    fps, style, shots = plan["fps"], plan["montase"], []
    placed, before = edl.timeline(plan), edl.start(plan)
    for number, cut in enumerate(placed):
        asked, kind, clip = cut["shot"], kind_of(plan, cut), clips[cut["sumber"]]
        x, y = cut.get("fokus", [0.5, 0.5])
        speed, seconds = edl.speed(cut), cut["jumlah"] / fps
        way_in, way_out = asked.get("masuk"), asked.get("keluar")
        shot = {
            k: v for k, v in asked.items() if k not in ("masuk", "keluar", "bareng", "terjemahan")
        }
        shot |= {
            "dari": asked.get("dari", [x, y, 1.0, 0]),
            "ke": asked.get("ke", [x, y, 1.08, 0]),
            "datang": way_in,
            "pergi": None if way_out == "larut" else way_out,
            "mulai": cut["masuk"],
            "kecepatan": speed,
            "sinkron": cut.get("suara", "asli") == "asli" or bool(asked.get("bareng")),
            "T": seconds,
            "benih": zlib.crc32(str(cut["id"]).encode()) % 10,
            "awal": before + cut["awal"] if style in CLOCKED else 0,
            "pertama": number == 0 and before == 0,
            "terakhir": number == len(placed) - 1 and plan.get("penutup", True),
        }
        base = _footage(project, plan, clips, lut, cut["sumber"], cut.get("warna"))
        begin = cut["masuk"]
        end = begin + seconds * max(speed, 1.0 if speed > 1 - ambang.FILM_RATE_SLACK else speed)
        if kind.shows == "diam":
            begin = end = shot["detik"] = asked.get("detik", cut["masuk"])
        if "rentang" in kind.keys:
            shot["rentang"] = asked.get("rentang", round(cut["keluar"] - cut["masuk"], 4))
            shot["jumlah_pose"] = asked.get("jumlah_pose", 9)
            end = begin + shot["rentang"]
        shot["klip"] = _stretch(base, clip, begin, end)
        if "isi" in asked:
            shot["isi"] = [
                {
                    "jenis": "isi",
                    "mulai": item["masuk"],
                    "kecepatan": 1.0,
                    "sinkron": False,
                    "dari": [*item.get("fokus", [0.5, 0.5]), item.get("zoom", 1.0), 0],
                    "terang": item.get("terang"),
                    "negatif": item.get("negatif", False),
                    "klip": _stretch(
                        _footage(project, plan, clips, lut, item["sumber"]),
                        clips[item["sumber"]],
                        item["masuk"],
                        item["masuk"] + seconds,
                    ),
                }
                for item in asked["isi"]
            ]
        if kind.moment:
            shot["saat"] = _moment(asked, kind, seconds)
        if "gambar" in asked:
            picture = _asset(project, asked["gambar"])
            shot |= {"gambar": picture.as_posix(), "gambar_sha": media.sha256(picture)}
        if style == SPEAKS:
            shot["baris"] = _lines(project, plan, cut, number, list(words), spelling)
        if number and placed[number - 1]["shot"].get("keluar") == "larut":
            shot["sebelum"] = {k: v for k, v in shots[-1].items() if k != "sebelum"}
        shots.append(shot)
    film = {"gaya": style, "judul": plan["judul"], "info": plan.get("info", [])}
    accent = plan.get("warna_kunci")
    if accent and (turn := accents(LOOKS[style].ACCENT, accent)):
        film["rona"] = turn
    if style == "kinetik":
        film["jumlah"] = plan.get("sepanjang") or placed[-1]["awal"] + placed[-1]["jumlah"]
    return film, shots


# --- drawing ------------------------------------------------------------------------------


def frame(film: dict, shot: dict, k: int) -> np.ndarray:
    """Frame k of a shot, 0..1 in BGR. `layar.setup` chose the size."""
    look, t = LOOKS[film["gaya"]], k / ambang.OUTPUT_FPS
    image = look.KINDS[shot["jenis"]].draw(film, shot, t)
    if (before := shot.get("sebelum")) and t < ambang.DISSOLVE:
        share = layar.smooth(t / ambang.DISSOLVE)
        old = look.KINDS[before["jenis"]].draw(film, before, before["T"] + t)
        # Mixed as light, so bright parts win first, as in a film dissolve.
        mixed = np.clip(old, 0, 1) ** 2.2 * (1 - share) + np.clip(image, 0, 1) ** 2.2 * share
        image = mixed ** (1 / 2.2)
    image = look.finish(film, shot, image, t)
    if shot["terakhir"]:
        image = image * (1 - layar.smooth((t - shot["T"] + look.FADE + 0.05) / look.FADE))
    return np.clip(image, 0, 1)


def draw_chunk(film, shot, first: int, last: int, target: Path, size, draft: bool) -> None:
    layar.setup(size[0], draft, hues=film.get("rona"))
    part = target.with_name("sebagian-" + target.name)
    command = dinamis.writer(part, size, ambang.OUTPUT_FPS)
    with subprocess.Popen(command, stdin=subprocess.PIPE) as process:
        for k in range(first, last):
            image = (frame(film, shot, k) * 255 + 0.5).astype(np.uint8)
            process.stdin.write(image.tobytes())
        process.stdin.close()
        if process.wait():
            raise Gagal(f"Menggambar shot {shot['jenis']} gagal. Pesan ffmpeg ada di atas.")
    part.replace(target)


def notes(plan: dict) -> list[dict]:
    """The sounds of the look: air along every whip, a hit where a title lands."""
    found, fps, look = [], plan["fps"], LOOKS[plan["montase"]]
    for cut in edl.timeline(plan):
        at, shot, kind = cut["awal"] / fps, cut["shot"], kind_of(plan, cut)
        shot = shot | {"T": cut["jumlah"] / fps}
        if kind.moment:
            shot["saat"] = _moment(shot, kind, shot["T"])
        if shot.get("masuk"):
            found.append({"jenis": "angin", "mulai": at, "keras": 1.0})
        for second, name, loud in look.sounds(shot):
            found.append({"jenis": name, "mulai": at + second, "keras": loud})
    return found


def pieces(project: Path, plan: dict, clips: dict, looks, words, log) -> list[tuple]:
    """(file, first frame, frame count) in playing order, drawing only what is not there yet."""
    folder = project / "edit" / "bagian"
    folder.mkdir(parents=True, exist_ok=True)
    spelling = brief.load(project).get("Ejaan nama", "")
    film, shots = describe(project, plan, clips, looks, words, spelling)
    size, draft, done, jobs = plan["ukuran"], bool(plan.get("draf")), [], {}
    for shot in shots:
        count = round(shot["T"] * plan["fps"])
        for first in range(0, count, ambang.CHUNK_FRAMES):
            last = min(first + ambang.CHUNK_FRAMES, count)
            code = dinamis.code([VERSION, film, shot, first, last, size, draft])
            target = folder / f"{code}.mp4"
            done.append((target, 0, last - first))
            if not target.exists():
                jobs[target] = (film, shot, first, last, target, size, draft)
    if jobs:
        # Fetched here once, so the workers never race for it.
        orang.model_path()
        log(f"  menggambar {len(jobs)} bagian")
        with ProcessPoolExecutor(max(1, (os.cpu_count() or 4) * 2 // 3)) as pool:
            waiting = [pool.submit(draw_chunk, *job) for job in jobs.values()]
            for n, one in enumerate(waiting, 1):
                one.result()
                log(f"  bagian {n}/{len(jobs)}")
    return done
