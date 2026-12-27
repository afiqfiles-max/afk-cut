"""`afk grafis`: build, audit and render motion graphics made as HyperFrames compositions."""

import hashlib
import html
import json
import os
import re
import shutil
from fractions import Fraction
from pathlib import Path

from . import ambang, brief, edl, subtitle
from .alat import Gagal, read_json, run, write_json
from .cek import find_browser
from .media import clock, probe, sha256

REPO = Path(__file__).resolve().parents[2]
TOOLS = Path(__file__).parent / "grafis_alat"
OVER, WHOLE = "tembus", "utuh"
CAPITAL = re.compile(r"[A-ZÀ-Þ][\w'’.-]*")
AMOUNT = re.compile(r"\w*(puluh|belas|ratus|ribu|juta|miliar|triliun)|sejuta")
TITLE = re.compile(
    r"\b(ketua|direktur|direktris|manajer|rektor|dekan|dosen|gubernur|bupati|menteri|wali kota|"
    r"kepala(?= (?:dinas|sekolah|desa|bagian|cabang|divisi|badan|kantor|bidang)))\b(?: \w+){0,2}",
    re.IGNORECASE,
)
MONTHS = "januari februari maret april mei juni juli agustus september oktober november desember"


def folder(project: Path) -> Path:
    return project / "edit" / "grafis"


def source_of(project: Path, name: str) -> Path:
    path = folder(project) / name / "index.html"
    if not path.is_file():
        raise Gagal(f'Grafis {name} belum ada. Buat dulu: afk grafis baru "{project}" {name}')
    return path


def tool(name: str) -> Path:
    path = REPO / "node_modules" / name
    if not path.exists():
        raise Gagal(f'Alat grafis {name} belum terpasang. Jalankan: npm ci --prefix "{REPO}"')
    return path


def gsap() -> Path:
    found = sorted(tool("hyperframes").glob("dist/vendor/npm/gsap@*/dist/gsap.min.js"))
    if not found:
        raise Gagal(f'Paket hyperframes tidak lengkap. Jalankan: npm ci --prefix "{REPO}"')
    return found[-1]


def code_of(path: Path) -> str:
    """Fingerprint of a composition with its assets."""
    code = hashlib.sha1()
    assets = sorted(
        p
        for p in (path.parent / "assets").rglob("*")
        # The scene page's cut data is written again before every render.
        if p.is_file() and p.name != "data.js"
    )
    # HyperFrames leaves its own notes next to the page, so only what is drawn counts.
    for file in (path, *assets):
        code.update(file.relative_to(path.parent).as_posix().encode())
        code.update(sha256(file).encode())
    return code.hexdigest()


def safe_area(size: list[int]) -> tuple[float, float, float, float]:
    """Left, top, right, bottom in pixels; tall video loses more to the app's buttons."""
    width, height = size
    if width >= height:
        side, top, bottom = ambang.SAFE_WIDE, ambang.SAFE_WIDE, 1 - ambang.SAFE_WIDE
    else:
        side, top, bottom = ambang.SAFE_SIDE, ambang.SAFE_TOP, ambang.SAFE_BOTTOM
    return side * width, top * height, (1 - side) * width, bottom * height


def new(project: Path, name: str, seconds: float, kind: str) -> Path:
    if not re.fullmatch(r"[a-z0-9-]+", name):
        raise Gagal(f"Nama grafis '{name}' hanya boleh huruf kecil, angka, dan tanda hubung.")
    target = folder(project) / name / "index.html"
    if target.exists():
        raise Gagal(f"{target} sudah ada. Ubah file itu, atau pakai nama lain.")
    if edl.edl_path(project).exists():
        size = read_json(edl.edl_path(project))["ukuran"]
    else:
        brief.write_template(project)
        size = brief.size_for(brief.require(project)["Rasio"])
    left, top, _, bottom = safe_area(size)
    values = {
        "NAMA": html.escape(name),
        "LEBAR": size[0],
        "TINGGI": size[1],
        "KIRI": round(left),
        "ATAS": round(top),
        "BAWAH": round(size[1] - bottom),
        "DURASI": f"{seconds:g}",
        "JENIS": kind,
        "LATAR": "transparent" if kind == OVER else "radial-gradient(#23262e, #0b0c10)",
    }
    text = (TOOLS / "kerangka.html").read_text(encoding="utf-8")
    for key, value in values.items():
        text = text.replace(f"__{key}__", str(value))
    (target.parent / "assets").mkdir(parents=True, exist_ok=True)
    shutil.copy2(gsap(), target.parent / "assets" / "gsap.min.js")
    target.write_text(text, encoding="utf-8")
    return target


def look_at(path: Path) -> dict:
    """What the browser sees in one composition."""
    browser = find_browser()
    if browser is None:
        raise Gagal("Browser tidak ditemukan. Jalankan 'afk cek' untuk perintah pemasangannya.")
    tool("playwright")
    done = run(
        ["node", TOOLS / "audit.mjs", path, browser, REPO / "package.json", ambang.AUDIT_STEP]
        + [ambang.FLAT_SHARE, ambang.FLAT_LETTERS],
        timeout=900,
    )
    if done.returncode != 0:
        tail = "\n".join(done.stderr.strip().splitlines()[:6])
        raise Gagal(f"Grafis {path.parent.name} tidak bisa dibuka di browser:\n{tail}")
    seen = json.loads(done.stdout)
    if seen.get("salah"):
        raise Gagal(f"Grafis {path.parent.name}: {seen['salah']}.")
    return seen


def box(lines: list[list[float]]) -> list[float]:
    left, top, right, bottom = zip(*lines, strict=True)
    return [min(left), min(top), max(right), max(bottom)]


def held(seen: dict) -> list[dict]:
    """Text that has arrived and can be read, sample by sample."""
    return [item for item in visible(seen) if item["diam"]]


def visible(seen: dict) -> list[dict]:
    """Every text on screen, sample by sample, and whether it has come to rest."""
    limit = ambang.AUDIT_MOVE * seen["ukuran"][0]
    before: dict[int, tuple[list[float], int]] = {}
    result = []
    for sample in seen["cuplikan"]:
        now = {}
        for item in sample["teks"]:
            if item["kuat"] < ambang.AUDIT_VISIBLE:
                continue
            here = box(item["baris"])
            old, streak = before.get(item["nomor"], (None, 0))
            still = old and all(abs(a - b) <= limit for a, b in zip(here, old, strict=True))
            now[item["nomor"]] = (here, streak + 1 if still else 1)
            rest = now[item["nomor"]][1] >= ambang.AUDIT_HELD_SAMPLES
            result.append({**item, "detik": sample["detik"], "kotak": here, "diam": rest})
        before = now
    return result


def share(a: list[float], b: list[float]) -> float:
    """How much of the smaller box the other one covers."""
    wide, tall = min(a[2], b[2]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[1], b[1])
    if wide <= 0 or tall <= 0:
        return 0.0
    return wide * tall / max(min((x[2] - x[0]) * (x[3] - x[1]) for x in (a, b)), 1)


def touching(one: dict, two: dict) -> bool:
    """Whether letters of two texts run into each other."""
    if not share(one["kotak"], two["kotak"]):
        return False
    pairs = ((a, b) for a in one["huruf"] for b in two["huruf"])
    return any(share(a, b) > ambang.AUDIT_OVERLAP for a, b in pairs)


def layout(seen: dict) -> list[str]:
    """Collisions, clipped text and text outside the safe area (AC-20)."""
    left, top, right, bottom = safe_area(seen["ukuran"])
    blocks = {b["nomor"]: b for b in seen["blok"]}
    by_time: dict[float, list[dict]] = {}
    opened: dict = {}
    for item in visible(seen):
        if item["tampak"] >= ambang.AUDIT_SHOWN:
            opened.setdefault(item["nomor"], item["detik"])
    for item in visible(seen):
        # Behind a wipe that has not started, the text simply has not appeared yet.
        if not item["tampak"] and opened.get(item["nomor"], 0) > item["detik"]:
            continue
        if not blocks[item["nomor"]]["tumpang"]:
            by_time.setdefault(item["detik"], []).append(item)
    streaks: dict[tuple, int] = {}
    wrong: dict[tuple, str] = {}
    for at, items in by_time.items():
        now: dict[tuple, tuple[str, int]] = {}
        for item in items:
            name, number, lines = f"'{item['teks'][:40]}'", item["nomor"], item["baris"]
            if item["diam"] and item["tampak"] < ambang.AUDIT_SHOWN:
                text = f"{name} di {clock(at)} terpotong atau tertutup."
                now["potong", number] = (text, ambang.AUDIT_FAULT_SAMPLES)
            here = item["kotak"]
            inside = here[0] >= left - 1 and here[1] >= top - 1
            inside = inside and here[2] <= right + 1 and here[3] <= bottom + 1
            if item["diam"] and not inside:
                text = f"{name} di {clock(at)} keluar zona aman."
                now["aman", number] = (text, ambang.AUDIT_FAULT_SAMPLES)
            pairs = [(a, b) for i, a in enumerate(lines) for b in lines[i + 1 :]]
            if any(share(a, b) > ambang.AUDIT_LINES_OVERLAP for a, b in pairs):
                text = f"Baris di dalam {name} bertabrakan di {clock(at)}."
                now["baris", number] = (text, ambang.AUDIT_FAULT_SAMPLES)
        for i, one in enumerate(items):
            for two in items[i + 1 :]:
                if touching(one, two):
                    pair = tuple(sorted((one["nomor"], two["nomor"])))
                    text = f"'{one['teks'][:40]}' bertabrakan dengan '{two['teks'][:40]}'"
                    rest = one["diam"] and two["diam"]
                    need = ambang.AUDIT_FAULT_SAMPLES if rest else ambang.AUDIT_MOVING_SAMPLES
                    now[("tabrak", *pair)] = (f"{text} di {clock(at)}.", need)
        streaks = {key: streaks.get(key, 0) + 1 for key in now}
        for key, (text, need) in now.items():
            if streaks[key] >= need:
                wrong.setdefault(key, text)
    return list(wrong.values())


def plain(text: str) -> str:
    return re.sub(r"[^\w%]+", " ", text.lower()).strip()


def facts(project: Path) -> dict[str, str]:
    """FAKTA.md, one `- teks: sumber` line per fact."""
    path = project / "edit" / "FAKTA.md"
    if not path.exists():
        return {}
    lines = re.findall(
        r"^[-*][ \t]*(.+?)[ \t]*:[ \t]+(\S.*?)[ \t]*$", path.read_text(encoding="utf-8"), re.M
    )
    return {plain(text): source for text, source in lines}


def read_texts(seen: dict) -> list[dict]:
    """Every wording that stayed on screen long enough to be read."""
    count: dict[tuple, int] = {}
    for item in held(seen):
        key = (item["nomor"], item["teks"])
        count[key] = count.get(key, 0) + 1
    longest: dict[int, int] = {}
    for (number, _), size in count.items():
        longest[number] = max(longest.get(number, 0), size)
    blocks = {b["nomor"]: b for b in seen["blok"]}
    return split_names(seen) + [
        {"teks": text, "fakta": blocks[number]["fakta"], "tulis": blocks[number]["tulis"]}
        for (number, text), size in count.items()
        if size in (longest[number],) or size >= ambang.FACT_HELD_SAMPLES
    ]


def split_names(seen: dict) -> list[dict]:
    """First and last name set as two separate texts still make one name."""
    blocks = {b["nomor"]: b for b in seen["blok"]}
    by_time: dict[float, list[dict]] = {}
    for item in held(seen):
        mark = blocks[item["nomor"]]["fakta"] or ""
        if CAPITAL.fullmatch(item["teks"]) and not mark.lower().startswith("bukan"):
            by_time.setdefault(item["detik"], []).append(item)
    found = {}
    for items in by_time.values():
        for one in items:
            for two in items:
                a, b = one["kotak"], two["kotak"]
                near = max(a[3] - a[1], b[3] - b[1])
                beside = 0 <= b[0] - a[2] < near and min(a[3], b[3]) > max(a[1], b[1])
                below = 0 <= b[1] - a[3] < near and min(a[2], b[2]) > max(a[0], b[0])
                if one is not two and (beside or below):
                    text = f"{one['teks']} {two['teks']}"
                    found[text] = {"teks": text, "fakta": None}
    return list(found.values())


def unproven(texts: list[dict], known: dict[str, str]) -> list[str]:
    """Names, titles, numbers and dates on screen without a source (AC-22)."""
    wrong = []
    for item in texts:
        text, mark = item["teks"], item["fakta"]
        if mark and mark.lower().startswith("bukan"):
            continue
        if any(f" {plain(text)} " in f" {key} " for key in known):
            continue
        rest = _loose_words(text, known, bool(mark))
        if rest:
            wrong.append(
                f"'{text[:60]}': {', '.join(dict.fromkeys(rest))} belum ada di FAKTA.md. Tulis "
                "'- teksnya: sumbernya', atau tandai data-fakta=\"bukan: alasan\"."
            )
    return wrong


def _loose_words(text: str, known: dict[str, str], marked: bool) -> list[str]:
    """The parts of a text that claim something no source covers."""
    words = [w for w in text.split() if plain(w)]
    parts = [(p, n) for n, w in enumerate(words) for p in plain(w).split()]
    covered: set[int] = set()
    for key in known:
        want = key.split()
        for i in range(len(parts) - len(want) + 1):
            if [p for p, _ in parts[i : i + len(want)]] == want:
                inside, outside = parts[i : i + len(want)], parts[:i] + parts[i + len(want) :]
                # "2.5" is not proven by a source for "2".
                covered |= {n for _, n in inside} - {n for _, n in outside}
    open_words = [n for n in range(len(words)) if n not in covered]
    if marked and not covered:
        return [text]
    found = [
        words[n]
        for n in open_words
        if re.search(r"\d", words[n])
        or AMOUNT.fullmatch(plain(words[n]))
        or plain(words[n]) in MONTHS.split()
    ]
    if (title := TITLE.search(text)) and any(
        plain(title[1]) == plain(words[n]) for n in open_words
    ):
        found.append(title[0])
    run: list[int] = []
    for n in [*range(len(words)), None]:
        # A comma or full stop ends a name; a new word after a known name belongs to it.
        if n is not None and CAPITAL.fullmatch(words[n].rstrip(".,;:!?")):
            run.append(n)
            if words[n][-1] not in ".,;:!?":
                continue
        unknown = [m for m in run if m not in covered]
        after_known = any(m - 1 in run and m - 1 in covered for m in unknown)
        if len(unknown) > 1 or after_known:
            found.append(" ".join(words[m] for m in run))
        run = []
    return found


def faults(seen: dict) -> list[str]:
    """Everything wrong with a page that does not depend on what it says."""
    return layout(seen) + page_faults(seen)


def page_faults(seen: dict) -> list[str]:
    wrong = [f"galat di halaman: {e}" for e in seen["galat"]]
    wrong += [f"font {f} tidak tersedia. Taruh filenya di assets/." for f in seen["font_hilang"]]
    wrong += [
        f"teks lewat {t} tidak bisa diperiksa. Tulis sebagai elemen biasa."
        for t in seen["teks_tersembunyi"]
    ]
    wrong += [f"{item} berwarna polos. Beri gradasi atau tekstur." for item in seen["polos"]]
    return wrong


def audit(project: Path, name: str) -> dict:
    """Look at one composition; stop with every problem at once."""
    path = source_of(project, name)
    seen = look_at(path)
    wrong = faults(seen)
    if seen["blur"] != "on":
        wrong.append('motion blur mati. Tulis data-motion-blur="on" di elemen utama.')
    texts = read_texts(seen)
    wrong += unproven(texts, facts(project))
    if wrong:
        raise Gagal(f"Grafis {name} ditolak:\n- " + "\n- ".join(wrong))
    free = {b["nomor"] for b in seen["blok"] if b["tumpang"]}
    boxes = [
        {"detik": i["detik"], "kotak": i["kotak"]} for i in held(seen) if i["nomor"] not in free
    ]
    return {
        "kode": code_of(path),
        "jenis": seen["jenis"],
        "durasi": seen["durasi"],
        "ukuran": seen["ukuran"],
        "teks": texts,
        "kotak": boxes,
        "timbul": seen["timbul"],
    }


def result_of(project: Path, name: str, kind: str) -> Path:
    return folder(project) / f"{name}.{'mov' if kind == OVER else 'mp4'}"


def build(project: Path, name: str, fps: float) -> Path:
    found = audit(project, name)
    target = result_of(project, name, found["jenis"])
    record = folder(project) / f"{name}.json"
    found |= {"fps": fps, "berkas": target.relative_to(project).as_posix()}
    if target.exists() and record.exists():
        old = read_json(record)
        if (old["kode"], old["fps"]) == (found["kode"], fps):
            write_json(record, old | {"teks": found["teks"]})
            return target
    rate = Fraction(fps).limit_denominator(1001)
    temp = target.with_name("sebagian-" + target.name)
    environment = os.environ | {
        "HYPERFRAMES_NO_TELEMETRY": "1",
        "HYPERFRAMES_NO_UPDATE_CHECK": "1",
        "HYPERFRAMES_SKIP_SKILLS": "1",
        "HYPERFRAMES_BROWSER_PATH": find_browser(),
    }
    command = ["node", tool("hyperframes") / "dist" / "cli.js", "render", folder(project) / name]
    command += ["-o", temp, "-f", rate, "--format", target.suffix[1:], "-q", "delivery"]
    command += ["--strict", "--no-best-effort", "--quiet"]
    done = run(command, timeout=1800, env=environment)
    if done.returncode != 0 and not (done.stdout + done.stderr).strip():
        # Now and then the browser dies without a word; the same page renders the next time.
        done = run(command, timeout=1800, env=environment)
    if done.returncode != 0 or not temp.exists():
        tail = "\n".join((done.stdout + done.stderr).strip().splitlines()[-12:])
        tail = tail or "Tidak ada pesan. Tutup aplikasi berat, lalu jalankan lagi."
        raise Gagal(f"HyperFrames gagal merender {name}:\n{tail}")
    temp.replace(target)
    found |= {"sha256": sha256(target), "info": probe(target)}
    write_json(record, found)
    return target


def names_in(project: Path) -> list[str]:
    return sorted(p.parent.name for p in folder(project).glob("*/index.html"))


def problems(project: Path, plan: dict) -> list[str]:
    """Graphics the plan uses are rendered, current, sourced and clear of the captions."""
    used = {item.get("nama") for item in plan.get("grafis", [])}
    prefix = edl.GRAPHICS + "/"
    for item in plan["potongan"] + plan.get("sisipan", []):
        if str(item.get("sumber")).startswith(prefix):
            used.add(Path(item["sumber"]).stem)
    wrong, known = [], facts(project)
    for name in sorted(filter(None, used)):
        record = folder(project) / f"{name}.json"
        page = folder(project) / name / "index.html"
        if not record.exists() or not page.exists():
            wrong.append(f'Grafis {name} belum dirender. Jalankan: afk grafis render "{project}"')
            continue
        found = read_json(record)
        if found["kode"] != code_of(page) or found["fps"] != plan["fps"]:
            wrong.append(f'Grafis {name} berubah. Jalankan lagi: afk grafis render "{project}"')
        wrong += [f"Grafis {name}: {text}" for text in unproven(found["teks"], known)]
    if used and not wrong and not plan.get("adegan"):
        records = [read_json(folder(project) / f"{name}.json") for name in used if name]
        if not any(record.get("timbul") for record in records):
            wrong.append("Belum ada grafis 3D atau berpendar. Beri minimal satu objek efek itu.")
    return wrong or _overlays(project, plan)


def texts_on_film(project: Path, plan: dict) -> list[dict]:
    """Where every graphic puts its text, in film time."""
    fps, found = plan["fps"], []

    def add(name: str, stem: str, begin: float, inner: float, size: float) -> None:
        for place in read_json(folder(project) / f"{stem}.json")["kotak"]:
            if inner - 1e-6 <= place["detik"] < inner + size:
                at = begin + place["detik"] - inner
                found.append({"nama": name, "detik": at, "kotak": place["kotak"]})

    for n, item in enumerate(plan.get("grafis", []), 1):
        size = read_json(folder(project) / f"{item['nama']}.json")["durasi"]
        add(f"{item['nama']} (grafis ke-{n})", item["nama"], item["mulai"], 0.0, size)
    for piece in edl.seen(plan):
        if piece.item["sumber"].startswith(edl.GRAPHICS):
            stem = Path(piece.item["sumber"]).stem
            inner = edl.footage(piece, fps)[0]
            add(stem, stem, piece.start / fps, inner, piece.count / fps)
    return sorted(found, key=lambda t: t["detik"])


def _overlays(project: Path, plan: dict) -> list[str]:
    wrong, total = [], edl.length(plan)
    for item in plan.get("grafis", []):
        name = f"Grafis {item['nama']}"
        found = read_json(folder(project) / f"{item['nama']}.json")
        begin = item["mulai"]
        if not str(item.get("alasan", "")).strip():
            wrong.append(f"{name}: belum punya alasan.")
        if found["jenis"] != OVER:
            wrong.append(f"{name} tidak tembus pandang. Pakai sebagai potongan atau sisipan.")
        if found["ukuran"] != plan["ukuran"]:
            wrong.append(f"{name} berukuran {found['ukuran']}, video {plan['ukuran']}.")
        if begin < 0 or begin + found["durasi"] > total + 0.05:
            wrong.append(f"{name}: mulai {clock(max(begin, 0))} melewati akhir video.")
    whole = {p.item["sumber"] for p in edl.seen(plan) if p.item["sumber"].startswith(edl.GRAPHICS)}
    for name in sorted(Path(source).stem for source in whole):
        size = read_json(folder(project) / f"{name}.json")["ukuran"]
        if size != plan["ukuran"]:
            wrong.append(f"Grafis {name} berukuran {size}, video {plan['ukuran']}.")
    texts, seen = texts_on_film(project, plan), set()
    words = edl.spoken(project, plan, edl.inventory(project))
    if plan.get("teks") is not False:
        letters, middle = subtitle.place(plan.get("teks"), plan["ukuran"])
        for text in texts:
            at, (_, top, _, bottom) = text["detik"], text["kotak"]
            talking = any(w["mulai"] - 0.1 <= at <= w["selesai"] + 0.1 for w in words)
            covers = top < middle + letters and bottom > middle - letters
            if talking and covers and text["nama"] not in seen:
                seen.add(text["nama"])
                wrong.append(
                    f"Grafis {text['nama']} menimpa subtitle di {clock(at)}. "
                    "Pindahkan salah satunya."
                )
    for i, one in enumerate(texts):
        for two in texts[i + 1 :]:
            if two["detik"] - one["detik"] > ambang.AUDIT_STEP / 2 + 1e-6:
                break
            pair = tuple(sorted((one["nama"], two["nama"])))
            apart = one["nama"] == two["nama"] or pair in seen
            if not apart and share(one["kotak"], two["kotak"]) > ambang.AUDIT_OVERLAP:
                seen.add(pair)
                wrong.append(
                    f"Teks grafis {pair[0]} dan {pair[1]} bertabrakan di {clock(one['detik'])}."
                )
    return wrong


def main(args) -> int:
    project = Path(args.folder).resolve()
    if args.aksi == "baru":
        kind = WHOLE if args.utuh else OVER
        print(f"Kerangka: {new(project, args.nama, args.durasi, kind)}")
        return 0
    names = names_in(project)
    if not names:
        raise Gagal(f'Belum ada grafis. Buat dulu: afk grafis baru "{project}" <nama>')
    for name in names:
        if args.aksi == "cek":
            audit(project, name)
            print(f"Grafis {name} lolos.")
        else:
            if edl.edl_path(project).exists():
                fps = read_json(edl.edl_path(project))["fps"]
            else:
                fps = ambang.OUTPUT_FPS
            print(f"Jadi: {build(project, name, fps)}", flush=True)
    return 0
