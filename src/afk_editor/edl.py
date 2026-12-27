"""edl.json: the cut list, its place on the timeline, and the words it carries."""

import re
from pathlib import Path
from typing import NamedTuple

from . import ambang
from .alat import Gagal, read_json, write_json

EFFECTS = ("zoom", "lambat", "cepat", "larut", "kilat", "gelap", "hitam_putih")
LOOKS = ("dinamis",)
# Looks of a scene page, `afk adegan`
SCENES = ("duduk", "studio", "tutorial", "warna", "podcast", "mewah")
# Looks of a page without footage, drawn to a voice over
MOTION = ("kolase", "gelap", "aplikasi", "huruf", "brand", "infografis")
PAGES = SCENES + MOTION
# Highlight looks, drawn by `montase`
MONTAGES = ("recap", "konser", "kinetik", "perjalanan", "majalah", "editorial")
SOFT = ("larut", "kilat")
SOUNDS = ("asli", "latar", "bisu")
# Rendered full-screen graphics are used like clips, under this folder
GRAPHICS = "edit/grafis"
# A source without picture or sound, for a drawn part that nobody speaks over
BLANK = "kosong"
BLANK_SECONDS = 600.0
# What a part of a film brings itself; everything else is said once for the whole film
PART_KEYS = {"montase", "adegan", "gaya_gambar", "teks_besar", "judul", "info"}
PART_KEYS |= {"bukan_fakta", "potongan", "sisipan", "sambung", "alasan", "halaman"}


def _number(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _misshapen_item(name: str, item, needed: tuple) -> list[str]:
    if not isinstance(item, dict):
        return [f"{name} harus berupa objek."]
    wrong = [f"{name}: '{k}' harus angka detik." for k in needed if not _number(item.get(k))]
    if not isinstance(item.get("sumber"), str):
        wrong.append(f"{name}: 'sumber' harus nama file.")
    effects = item.get("efek", [])
    if not isinstance(effects, list) or not all(isinstance(e, dict) for e in effects):
        return [*wrong, f"{name}: 'efek' harus daftar objek."]
    for one in effects:
        for key in ("dari", "ke", "durasi", "kecepatan"):
            if key in one and not _number(one[key]):
                wrong.append(f"{name}: '{key}' di efek {one.get('jenis')} harus angka.")
        # A pace of nothing has no length, and every rule after this asks for the length.
        if one.get("jenis") in ("lambat", "cepat") and (
            "kecepatan" not in one or _number(one["kecepatan"]) and one["kecepatan"] <= 0
        ):
            example = "0.5" if one["jenis"] == "lambat" else "2"
            wrong.append(
                f"{name}: efek {one['jenis']} butuh 'kecepatan' di atas 0, misalnya {example}."
            )
    focus = item.get("fokus", [0.5, 0.5])
    if not (isinstance(focus, list) and len(focus) == 2 and all(map(_number, focus))):
        wrong.append(f"{name}: 'fokus' harus dua angka 0 sampai 1, misalnya [0.5, 0.4].")
    elif not all(0 <= v <= 1 for v in focus):
        wrong.append(f"{name}: 'fokus' harus di antara 0 dan 1.")
    back = item.get("mundur", 1)
    if not _number(back) or not ambang.BACK_LEAST <= back <= 1:
        wrong.append(f"{name}: 'mundur' harus angka {ambang.BACK_LEAST} sampai 1.")
    colour = item.get("warna", {})
    if not isinstance(colour, dict) or not all(map(_number, colour.values())):
        wrong.append(f"{name}: 'warna' harus objek angka: terang, kontras, saturasi.")
    return wrong


def misshapen(plan: dict) -> list[str]:
    """Wrong types, found before any rule trips over them."""
    wrong = []
    if plan.get("fps") != ambang.OUTPUT_FPS:
        wrong.append(f"'fps' harus {ambang.OUTPUT_FPS}, untuk semua video.")
    if plan.get("adegan") is not None and plan["adegan"] not in PAGES:
        wrong.append(f"'adegan' harus salah satu dari {', '.join(PAGES)}.")
    key = plan.get("warna_kunci")
    if key is not None and not (isinstance(key, str) and re.fullmatch(r"[0-9A-Fa-f]{6}", key)):
        wrong.append(
            "'warna_kunci' harus enam angka heksadesimal tanpa #, di dalam tanda kutip, "
            'misalnya "C2953F".'
        )
    size = plan.get("ukuran")
    if not (isinstance(size, list) and len(size) == 2 and all(isinstance(v, int) for v in size)):
        wrong.append("'ukuran' harus dua angka bulat, misalnya [1080, 1920].")
    elif any(v < 2 or v % 2 for v in size):
        wrong.append("'ukuran' harus angka genap.")
    for key, needed in (
        ("potongan", ("masuk", "keluar")),
        ("sisipan", ("masuk", "keluar", "mulai")),
        ("dibuang", ("masuk", "keluar")),
    ):
        items = plan.get(key, [])
        if not isinstance(items, list):
            wrong.append(f"'{key}' harus berupa daftar.")
            continue
        for n, item in enumerate(items, 1):
            wrong += _misshapen_item(f"{key} ke-{n}", item, needed)
    graphics = plan.get("grafis", [])
    if not isinstance(graphics, list) or not all(
        isinstance(g, dict) and isinstance(g.get("nama"), str) and _number(g.get("mulai"))
        for g in graphics
    ):
        wrong.append("'grafis' harus daftar objek dengan 'nama' dan 'mulai'.")
    if not isinstance(plan.get("potongan"), list) or any(
        not isinstance(c, dict) or not isinstance(c.get("id"), (int, str)) for c in plan["potongan"]
    ):
        wrong.append("Tiap potongan harus punya 'id'.")
    wrong += _misshapen_stacks(plan) + _misshapen_montage(plan)
    return wrong + _misshapen_sound(plan.get("musik")) + _misshapen_text(plan.get("teks"))


def _misshapen_stacks(plan: dict) -> list[str]:
    look, stacks = plan.get("gaya_gambar"), plan.get("teks_besar", [])
    wrong = []
    if look is not None and look not in LOOKS:
        wrong.append(f"'gaya_gambar' hanya mengenal {', '.join(LOOKS)}. Hapus untuk gaya biasa.")
    if not isinstance(stacks, list) or not all(
        isinstance(stack, list)
        and stack
        and all(
            isinstance(w, list) and len(w) == 2 and all(isinstance(v, str) and v for v in w)
            for w in stack
        )
        for stack in stacks
    ):
        example = '[["ini rumah", "biasa"], ["BARU", "kunci"]]'
        wrong.append(f"'teks_besar' harus daftar tumpukan, tiap tumpukan seperti {example}.")
    elif stacks and look is None:
        wrong.append("'teks_besar' hanya untuk 'gaya_gambar': 'dinamis'.")
    return wrong


def _misshapen_montage(plan: dict) -> list[str]:
    wrong, info, free = [], plan.get("info", []), plan.get("bukan_fakta", {})
    if plan.get("montase") is not None and plan["montase"] not in MONTAGES:
        wrong.append(f"'montase' harus salah satu dari {', '.join(MONTAGES)}.")
    if not isinstance(info, list) or not all(isinstance(t, str) and t.strip() for t in info):
        wrong.append("'info' harus daftar tulisan.")
    if not isinstance(free, dict) or not all(isinstance(v, str) and v for v in free.values()):
        wrong.append("'bukan_fakta' harus objek: tulisan di layar dan alasannya.")
    return wrong


def _misshapen_sound(music) -> list[str]:
    if music is None:
        return []
    if not (isinstance(music, dict) and isinstance(music.get("berkas"), str)):
        return ["'musik' harus objek dengan 'berkas'."]
    return [
        f"'{key}' di musik harus angka."
        for key in ("masuk", "selisih_db")
        if key in music
        if not _number(music[key])
    ]


def _misshapen_text(look) -> list[str]:
    if look is None or look is False:
        return []
    if not isinstance(look, dict):
        return ["'teks' harus objek gaya subtitle, atau false untuk mematikannya."]
    wrong = [
        f"'{k}' di teks harus angka." for k in ("posisi", "ukuran") if not _number(look.get(k, 1))
    ]
    for key in ("warna", "warna_sorotan"):
        value = look.get(key)
        if value is not None and not re.fullmatch(r"[0-9A-Fa-f]{6}", str(value)):
            wrong.append(f"'{key}' di teks harus kode warna enam huruf, misalnya FFFFFF.")
    marked = look.get("sorotan", [])
    if not isinstance(marked, list) or not all(isinstance(w, str) for w in marked):
        wrong.append("'sorotan' di teks harus daftar kata.")
    return wrong


def flat(plan: dict) -> dict:
    """The film as one list of cuts, whatever parts it is made of."""
    if "bagian" not in plan:
        return plan
    cuts, covers, at = [], [], 0.0
    for part in plan["bagian"]:
        cuts += part["potongan"]
        covers += [i | {"mulai": round(i["mulai"] + at, 4)} for i in part.get("sisipan", [])]
        at += length(plan | part)
    return plan | {"potongan": cuts, "sisipan": covers}


def _pages(listed: list[dict]) -> list[str]:
    """The page folder of every part: the one it names, or one that no other part names."""
    taken = {part["halaman"] for part in listed if part.get("halaman")}
    names = []
    for number, part in enumerate(listed, 1):
        name, spare = part.get("halaman") or f"adegan-{number}", len(listed)
        while not part.get("halaman") and name in taken:
            spare += 1
            name = f"adegan-{spare}"
        taken.add(name)
        names.append(name)
    return names


def parts(plan: dict) -> list[dict]:
    """Every part as a film of its own, on the song where it plays; or the one film."""
    if "bagian" not in plan:
        return [plan]
    own = ("bagian", "potongan", "sisipan", "grafis", "dibuang")
    shared, found, at = {k: v for k, v in plan.items() if k not in own}, [], 0
    whole = sum(frame_count(c, plan["fps"]) for p in plan["bagian"] for c in p["potongan"])
    pages = _pages(plan["bagian"])
    for number, part in enumerate(plan["bagian"]):
        one = shared | part | {"bagian_ke": number, "awal_bagian": at, "halaman": pages[number]}
        # The rules for a part follow from its look, not from the kind of the whole film.
        one["jenis"] = kind_of(one)
        if music := plan.get("musik"):
            begin = music.get("masuk", 0.0) + at / plan["fps"]
            one["musik"] = music | {"masuk": round(begin, 4)}
        # Only the last part fades out, and a running clock counts the whole film.
        one |= {"penutup": number == len(plan["bagian"]) - 1, "sepanjang": whole}
        found.append(one)
        at += sum(frame_count(c, plan["fps"]) for c in part["potongan"])
    return found


def filmed(name: str, clip: dict) -> bool:
    """Whether a clip has pictures from a camera."""
    return not (name.startswith(GRAPHICS) or name == BLANK or clip.get("narasi"))


def kind_of(part: dict) -> str:
    if part.get("montase"):
        return "event"
    return "motion graphic" if part.get("adegan") in MOTION else "talking head"


def start(part: dict) -> int:
    """The film frame a part begins at."""
    return part.get("awal_bagian", 0)


def look(plan: dict) -> str | None:
    return plan.get("montase") or plan.get("adegan") or plan.get("gaya_gambar")


def save(project: Path, plan: dict) -> None:
    if "bagian" in plan:
        plan = {k: v for k, v in plan.items() if k not in ("potongan", "sisipan")}
    write_json(edl_path(project), plan)


def _misshapen_pages(listed: list[dict]) -> list[str]:
    """Two parts on one page would draw the same words twice."""
    wrong, owner = [], {}
    for n, part in enumerate(listed, 1):
        name = part.get("halaman")
        if name is not None and not (
            isinstance(name, str) and re.fullmatch(r"adegan-[1-9]\d*", name)
        ):
            wrong.append(f"Bagian {n}: 'halaman' harus nama folder seperti adegan-{n}.")
        elif name is not None:
            if name in owner:
                wrong.append(
                    f"Bagian {owner[name]} dan {n} memakai halaman {name} yang sama. Hapus "
                    f"'halaman' di salah satunya, lalu buat halamannya dengan afk adegan baru."
                )
            owner.setdefault(name, n)
    return wrong


def _misshapen_parts(plan: dict) -> list[str]:
    """Parts are checked as films of their own, so every rule about shape holds for them too."""
    listed = plan["bagian"]
    if not isinstance(listed, list) or not all(isinstance(p, dict) for p in listed):
        return ["'bagian' harus daftar objek, satu untuk tiap bagian video."]
    wrong = [
        f"'{key}' ditulis di dalam 'bagian', bukan di luarnya."
        for key in sorted(PART_KEYS & set(plan))
    ]
    shared = {k: v for k, v in plan.items() if k not in ("bagian", "grafis", "dibuang", "teks")}
    for n, part in enumerate(listed, 1):
        if odd := sorted(set(part) - PART_KEYS):
            wrong.append(f"Bagian {n}: {', '.join(odd)} tidak dipakai di bagian.")
        if not part.get("potongan"):
            wrong.append(f"Bagian {n}: belum punya 'potongan'.")
            continue
        wrong += [f"Bagian {n}: {fault}" for fault in misshapen(shared | part)]
    wrong += _misshapen_pages(listed)
    rest = {k: v for k, v in plan.items() if k != "bagian"} | {"potongan": []}
    return list(dict.fromkeys(wrong + misshapen(rest)))


def edl_path(project: Path) -> Path:
    return project / "edit" / "edl.json"


def load(project: Path) -> dict:
    plan = read_json(edl_path(project))
    if not isinstance(plan, dict):
        raise Gagal("edl.json harus berupa objek dengan 'jenis', 'fps', 'ukuran', dan 'potongan'.")
    if wrong := _misshapen_parts(plan) if "bagian" in plan else misshapen(plan):
        raise Gagal("edl.json salah bentuk:\n- " + "\n- ".join(wrong))
    plan = flat(plan)
    for key in ("jenis", "fps", "ukuran", "potongan"):
        if not plan.get(key):
            raise Gagal(f"edl.json belum punya '{key}'.")
    return plan


def inventory(project: Path, plan: dict | None = None) -> dict[str, dict]:
    """Every clip that was read, and the blank one when this plan uses it."""
    path = project / "edit" / "inventaris.json"
    graphics = sorted((project / GRAPHICS).glob("*.json"))
    # A motion graphic made from a script has no footage to read.
    blank = bool(plan) and any(c.get("sumber") == BLANK for c in plan["potongan"])
    if not path.exists() and not graphics and not blank:
        raise Gagal(f'Footage belum dibaca. Jalankan dulu: afk baca "{project}"')
    clips = read_json(path)["klip"] if path.exists() else {}
    for record in graphics:
        found = read_json(record)
        if found["jenis"] == "utuh":
            clips[found["berkas"]] = {
                **found["info"],
                "id": f"grafis-{record.stem}",
                "sha256": found["sha256"],
                "masalah": [],
            }
    if blank:
        clips[BLANK] = {"id": BLANK, "sha256": BLANK, "durasi": BLANK_SECONDS, "fps": 25.0}
        clips[BLANK] |= {"ukuran": plan["ukuran"], "ada_suara": False, "hdr": False, "masalah": []}
    return clips


def transcript(project: Path, clip: dict) -> dict:
    path = project / "edit" / "transkrip" / f"{clip['id']}.json"
    return read_json(path) if path.exists() else {"bagian": [], "bunyi_tanpa_kata": []}


def words_of(project: Path, clip: dict) -> list[dict]:
    return [w for part in transcript(project, clip)["bagian"] for w in part["kata"]]


def effect(cut: dict, kind: str) -> dict | None:
    return next((e for e in cut.get("efek", []) if e.get("jenis") == kind), None)


def speed(cut: dict) -> float:
    change = effect(cut, "lambat") or effect(cut, "cepat")
    return change["kecepatan"] if change else 1.0


def frame_count(cut: dict, fps: float) -> int:
    return max(1, round((cut["keluar"] - cut["masuk"]) / speed(cut) * fps))


def timeline(plan: dict) -> list[dict]:
    """Every cut with its first frame and length on the finished timeline."""
    placed, at = [], 0
    for cut in plan["potongan"]:
        count = frame_count(cut, plan["fps"])
        placed.append({**cut, "awal": at, "jumlah": count})
        at += count
    return placed


def length(plan: dict) -> float:
    return sum(frame_count(c, plan["fps"]) for c in plan["potongan"]) / plan["fps"]


class Seen(NamedTuple):
    """An unbroken stretch of one shot as the viewer sees it, in frames."""

    item: dict
    insert: int | None
    cut: int
    skip: int
    start: int
    count: int


def seen(plan: dict) -> list[Seen]:
    """The film in viewing order, with inserts covering the cuts below them."""
    fps, placed = plan["fps"], timeline(plan)
    total = placed[-1]["awal"] + placed[-1]["jumlah"]
    owner = [None] * total
    covers = sorted(plan.get("sisipan", []), key=lambda i: i["mulai"])
    starts, free = [], 0
    for item in covers:
        start = round(item["mulai"] * fps)
        # Inserts written back to back can round one frame apart, and that frame would flash.
        starts.append(free if starts and abs(start - free) <= 1 else start)
        free = starts[-1] + frame_count(item, fps)
    for n, item in enumerate(covers):
        for frame in range(max(starts[n], 0), min(starts[n] + frame_count(item, fps), total)):
            owner[frame] = n
    pieces = []
    for number, cut in enumerate(placed):
        at, end = cut["awal"], cut["awal"] + cut["jumlah"]
        while at < end:
            stop, who = at, owner[at]
            while stop < end and owner[stop] == who:
                stop += 1
            item, begin = (cut, cut["awal"]) if who is None else (covers[who], starts[who])
            last = pieces[-1] if pieces else None
            if who is not None and last and last.insert == who:
                # One insert may run across a cut that nobody sees.
                pieces[-1] = last._replace(count=last.count + stop - at)
            else:
                pieces.append(Seen(item, who, number, at - begin, at, stop - at))
            at = stop
    return pieces


def footage(piece: Seen, fps: float) -> tuple[float, float]:
    """The stretch of the source clip that this piece shows."""
    start = piece.item["masuk"] + piece.skip / fps * speed(piece.item)
    return start, start + piece.count / fps * speed(piece.item)


def spoken(project: Path, plan: dict, clips: dict[str, dict]) -> list[dict]:
    """The kept words with their time on the finished timeline and the cut they sit in."""
    result = []
    for number, cut in enumerate(timeline(plan)):
        if cut.get("suara", "asli") != "asli" or speed(cut) != 1:
            continue
        shift = cut["awal"] / plan["fps"] - cut["masuk"]
        for word in words_of(project, clips[cut["sumber"]]):
            middle = (word["mulai"] + word["selesai"]) / 2
            if cut["masuk"] <= middle < cut["keluar"]:
                result.append(
                    {
                        "kata": word["kata"],
                        "mulai": round(max(word["mulai"], cut["masuk"]) + shift, 3),
                        "selesai": round(min(word["selesai"], cut["keluar"]) + shift, 3),
                        "potongan": number,
                    }
                )
    return result
