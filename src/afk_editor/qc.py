"""`afk qc`: measure the rendered file and refuse it when something is technically wrong."""

from collections import deque
from concurrent.futures import ThreadPoolExecutor
from difflib import SequenceMatcher
from pathlib import Path

import numpy as np
import soundfile

from . import (
    adegan,
    ambang,
    brief,
    dinamis,
    draf,
    edl,
    gabung,
    gaya,
    lembar,
    media,
    montase,
    panggung,
    periksa,
    render,
    suara,
    transkrip,
)
from .alat import Gagal, read_json, write_json

# Share of red, green and blue in how light a colour looks (Rec. 709)
LUMINANCE = np.array([0.2126, 0.7152, 0.0722], np.float32)
# On-screen text of the references is judged by eye and loudness has its own rule.
COMPARED = ("shot_median", "potongan_per_menit", "transisi_porsi", "zoom_per_menit")
COMPARED += ("terang", "saturasi")
# These looks move the camera and melt joins by design; scene pages also set rhythm and colour
BY_DESIGN = ("transisi_porsi", "zoom_per_menit")
SCENE_DESIGN = (*BY_DESIGN, "shot_median", "potongan_per_menit", "terang", "saturasi")
# Losing one of these turns the sentence around
NEGATIONS = {
    "tidak",
    "tak",
    "bukan",
    "jangan",
    "belum",
    "nggak",
    "enggak",
    "gak",
    "ga",
    "not",
    "no",
}
SMALLEST_BASE = {"transisi_porsi": 0.3, "zoom_per_menit": 4.0}


def fault(kind: str, at: float | None, detail: str) -> dict:
    return {"jenis": kind, "detik": None if at is None else round(at, 2), "rincian": detail}


def runs(flags: np.ndarray) -> list[tuple[int, int]]:
    edges = np.flatnonzero(np.diff(np.r_[0, flags.astype(int), 0]))
    return list(zip(edges[::2].tolist(), edges[1::2].tolist(), strict=True))


def rested(start: float, end: float, graphics: list[tuple[float, float]]) -> bool:
    """A finished title or full-screen graphic may hold still for a while."""
    inside = any(a - 0.05 <= start and end <= b + 0.05 for a, b in graphics)
    return inside and end - start <= ambang.GRAPHIC_HOLD_SECONDS


def picture(
    path: Path, fps: float, size: list[int], dark_tail=0.0, graphics=(), dims=()
) -> list[dict]:
    """Black and frozen stretches (AC-25)."""
    brightest, change, previous = [], [], None
    for frame in media.frames(path, None, *media.fit(size, 192, 192)):
        now = frame.astype(np.int16)
        brightest.append(np.percentile(now.max(axis=2), 99))
        change.append(255.0 if previous is None else np.abs(now - previous).mean())
        previous = now

    def blink(at: float) -> int:
        return ambang.DARK_BLINK if any(start <= at < end for start, end in dims) else 0

    dark = np.array(brightest) < ambang.BLACK_LUMA
    keep = len(dark) - round(dark_tail * fps)
    found = [
        fault("frame hitam", a / fps, f"{b - a} frame")
        for a, b in runs(dark)
        if (a < keep or not dark_tail) and b - a > blink(a / fps)
    ]
    still = np.array(change) < ambang.FREEZE_CHANGE
    for a, b in runs(still & ~dark):
        long = (b - a) / fps >= ambang.FREEZE_SECONDS
        if long and not rested(a / fps, b / fps, graphics):
            found.append(fault("gambar beku", a / fps, f"{(b - a) / fps:.1f} detik"))
    return found


def flashes(path: Path, fps: float, size: list[int]) -> list[dict]:
    """Something that shows for one frame only, while the picture around it stands still (AC-47).

    A flash in the middle of a fast move, a very small one, or one of two frames is not seen.
    """
    found, near, number = [], [], -1

    def look(before, now, after, at):
        odd = np.minimum(np.abs(now - before).max(axis=2), np.abs(now - after).max(axis=2))
        apart = np.abs(after - before).max(axis=2)
        share = ((odd > ambang.FLASH_CHANGE) & (apart < ambang.FLASH_ALIKE * odd)).mean()
        moving = (apart > ambang.FLASH_CALM_CHANGE).mean()
        if share >= ambang.FLASH_SHARE and moving <= ambang.FLASH_CALM * share:
            found.append(fault("kedip", at / fps, f"1 frame, {share:.0%} gambar"))

    for number, frame in enumerate(media.frames(path, None, *media.fit(size, 192, 192))):
        near = [*near[-2:], frame.astype(np.int16)]
        if number == 2:
            # The first and last frame have one side only, so two frames there are compared.
            look(near[1], near[0], near[2], 0)
        if number >= 2:
            look(*near, number - 1)
    if number >= 3:
        look(near[0], near[2], near[1], number)
    return found


def strobe(path: Path, size: list[int]) -> list[dict]:
    """Light and dark swinging too often over too much of the picture (AC-53).

    Every patch is followed on its own: two halves that trade places cancel out in an average,
    and a slow swing never shows between two neighbouring frames. Patches that swing each at
    their own moment are a moving crowd, not a flash, so only swings shared by a large part count.
    """
    peak = way = None
    turns = deque(maxlen=ambang.STROBE_TOGETHER)
    recent, found, clear = deque(maxlen=ambang.OUTPUT_FPS), [], 0
    patches = media.fit(size, ambang.STROBE_PATCHES, ambang.STROBE_PATCHES)
    for n, image in enumerate(media.frames(path, None, *patches)):
        light = np.power(image.astype(np.float32) / 255, 2.2) @ LUMINANCE
        if peak is None:
            peak, way = light.copy(), np.zeros(light.shape, np.int8)
        gone = light - peak
        dark = np.minimum(light, peak) < ambang.FLASH_DARK
        turned = (np.abs(gone) >= ambang.STROBE_SWING) & (np.sign(gone) != way) & dark
        further = gone * way > 0
        way = np.where(turned, np.sign(gone), way).astype(np.int8)
        peak = np.where(turned | further, light, peak)
        turns.append(turned * way)
        shared = np.zeros(light.shape, bool)
        for sign in (1, -1):
            same = np.any([t == sign for t in turns], axis=0)
            if same.mean() >= ambang.STROBE_SHARE:
                shared |= same
        # A swing is booked when it is about to leave the short memory, so it counts once.
        recent.append(shared & (turns[0] != 0) if len(turns) == turns.maxlen else shared & False)
        # One flash is a way up and a way back.
        flashes = (np.sum(recent, axis=0) + 1) // 2
        if n >= clear and (flashes > ambang.STROBE_MOST).mean() >= ambang.STROBE_SHARE:
            start = max(0, n + 1 - ambang.OUTPUT_FPS)
            detail = f"{flashes.max()} kali dalam satu detik, batasnya {ambang.STROBE_MOST}"
            found.append(fault("kilat beruntun", start / ambang.OUTPUT_FPS, detail))
            clear = n + ambang.OUTPUT_FPS
    return found


def pictures(edit: Path, plan: dict, dark_tail: float) -> list[dict]:
    """The finished film, and the same cuts before captions could hide a fault."""
    fps, size = plan["fps"], plan["ukuran"]
    whole = [
        (c["awal"] / fps, (c["awal"] + c["jumlah"]) / fps)
        for c in edl.timeline(plan)
        if c["sumber"].startswith(edl.GRAPHICS)
    ]
    whole += [
        (i["mulai"], i["mulai"] + edl.frame_count(i, fps) / fps)
        for i in plan.get("sisipan", [])
        if i["sumber"].startswith(edl.GRAPHICS)
    ]
    # One look changes scenes by letting its light go out.
    dims = gabung.spans(plan, lambda part: part.get("adegan") == "gelap")
    files = (edit / "hasil.mp4", edit / "bagian" / "urutan.ffconcat")
    with ThreadPoolExecutor(2) as pool:
        final, bare = pool.map(lambda f: picture(f, fps, size, dark_tail, whole, dims), files)
    seen = [f for f in final]
    for item in bare:
        near = (abs(item["detik"] - f["detik"]) < 0.3 and f["jenis"] == item["jenis"] for f in seen)
        if not any(near):
            seen.append(item)
    return seen


def clicks(samples: np.ndarray, rate: int, joins: list[float]) -> list[dict]:
    """Jumps in the waveform at a join that nothing around them resembles (AC-25)."""
    mono = samples.mean(axis=1) if samples.ndim > 1 else samples
    # The third difference silences voice and music and leaves the corner of a click.
    corner = np.abs(np.diff(mono, 3))
    reach, side = rate // 40, rate // 200
    found = []
    for join in joins:
        centre = round(join * rate)
        near = corner[max(0, centre - reach) : centre + reach]
        if not len(near):
            continue
        at = max(0, centre - reach) + int(np.argmax(near))
        around = np.r_[corner[max(0, at - side) : max(0, at - 8)], corner[at + 9 : at + side]]
        usual = max(float(np.percentile(around, 99)), 1e-4) if len(around) else 1e-4
        if near.max() > ambang.CLICK_MIN and near.max() > ambang.CLICK_RATIO * usual:
            found.append(fault("bunyi klik", join, f"{near.max() / usual:.0f} kali sekitarnya"))
    return found


def loudness(path: Path) -> tuple[list[dict], dict]:
    measured = gaya.loudness(path)
    if measured is None or measured["lufs"] < ambang.SILENT_DB:
        detail = "tidak ada bunyi yang terukur. Kalau motion graphic ini memang senyap, tulis "
        return [fault("tanpa suara", None, detail + "'- Musik: tanpa musik' di BRIEF.md")], {}
    found = []
    if abs(measured["lufs"] - ambang.TARGET_LUFS) > ambang.LUFS_TOLERANCE:
        found.append(fault("loudness", None, f"{measured['lufs']} LUFS, sasaran -14"))
    if measured["true_peak"] > ambang.MAX_TRUE_PEAK:
        found.append(fault("true peak", None, f"{measured['true_peak']} dBTP, batas -1"))
    return found, measured


def music_gap(folder: Path, words: list[dict]) -> tuple[list[dict], float | None]:
    """Speech against music over three-second windows, from the saved stems (AC-26)."""
    music, rate = soundfile.read(folder / "musik.wav", always_2d=True)
    speech, _ = soundfile.read(folder / "bicara.wav", always_2d=True)
    if not music.any() or not words:
        return [], None
    talking = np.zeros(len(music), bool)
    for word in words:
        talking[round(word["mulai"] * rate) : round(word["selesai"] * rate)] = True
    found, smallest = [], None
    size = 3 * rate
    for start in range(0, len(music), rate):
        here = talking[start : start + size]
        if here.sum() < rate / 2:
            continue
        voice, song = (suara.level(s[start : start + size][here]) for s in (speech, music))
        gap = voice - song
        smallest = gap if smallest is None else min(smallest, gap)
        if gap < ambang.MUSIC_MIN_GAP:
            found.append(fault("musik terlalu keras", start / rate, f"selisih {gap:.1f} dB"))
    return found, None if smallest is None else round(float(smallest), 1)


def align(expected: list[str], heard: list[str]) -> dict[int, int]:
    """Planned word number -> heard word number, forgiving small spelling differences."""
    pairs: dict[int, int] = {}
    matcher = SequenceMatcher(None, expected, heard, autojunk=False)
    for kind, a, b, c, d in matcher.get_opcodes():
        if kind == "equal":
            pairs |= {a + i: c + i for i in range(b - a)}
        elif kind == "replace":
            at = c
            for i in range(a, b):
                for j in range(at, d):
                    alike = SequenceMatcher(None, expected[i], heard[j]).ratio()
                    if alike >= ambang.WORD_LIKENESS:
                        pairs[i], at = j, j + 1
                        break
    return pairs


def missing(words: list[dict], pairs: dict[int, int]) -> list[int]:
    """Words that must be heard but were not: at a cut, or several in a row."""
    lost = [i for i in range(len(words)) if i not in pairs]
    result = set()
    for i in lost:
        first = i == 0 or words[i - 1]["potongan"] != words[i]["potongan"]
        last = i + 1 == len(words) or words[i + 1]["potongan"] != words[i]["potongan"]
        if first or last or brief.plain(words[i]["kata"]) in NEGATIONS:
            result.add(i)
    for a, b in runs(np.isin(np.arange(len(words)), lost)):
        if b - a >= ambang.MISSING_RUN:
            result |= set(range(a, b))
    return sorted(result)


def doubles(words: list[dict], heard: list[dict]) -> list[dict]:
    """Words heard twice in a row although the plan has them once."""
    planned = f" {' '.join(brief.plain(w['kata']) for w in words)} "
    again = [brief.plain(w["kata"]) for w in heard]
    found, at = [], 0
    while at < len(again):
        for size in range(min(ambang.STUTTER_MAX_WORDS, (len(again) - at) // 2), 1, -1):
            block = again[at : at + size]
            if draf.alike(block, again[at + size : at + 2 * size]):
                if f" {' '.join([*block, *block])} " not in planned:
                    found.append(fault("kalimat ganda", heard[at]["mulai"], " ".join(block)))
                at += size - 1
                break
        at += 1
    return found


def thousands(words: list[dict]) -> list[dict]:
    """ "11.000" is heard as "11 ribu" the next time, so both are read as one number."""
    result: list[dict] = []
    for word in words:
        if (
            result
            and brief.plain(word["kata"]) == "ribu"
            and brief.plain(result[-1]["kata"]).isdigit()
        ):
            last = result[-1]
            result[-1] = last | {"kata": f"{last['kata']}.000", "selesai": word["selesai"]}
        else:
            result.append(word)
    return result


def speech(words: list[dict], heard: list[dict], listen=None, known=()) -> tuple[list[dict], dict]:
    """Lost words, doubled sentences (AC-13) and caption timing (AC-23).

    A recogniser mishears and mistimes now and then, so a doubted word is heard once more on
    its own through `listen`; a real fault shows up both times.
    """
    words, heard = thousands(words), thousands(heard)
    pairs = align([brief.plain(w["kata"]) for w in words], [brief.plain(w["kata"]) for w in heard])
    gaps = {i: abs(words[i]["mulai"] - heard[j]["mulai"]) for i, j in pairs.items()}
    lost = missing(words, pairs)
    late = [i for i, gap in gaps.items() if gap > ambang.CAPTION_TOLERANCE]
    if listen:
        for i in sorted({*lost, *late}):
            near = thousands(listen(words[i]))
            likely = [
                abs(w["mulai"] - words[i]["mulai"])
                for w in near
                if align([brief.plain(words[i]["kata"])], [brief.plain(w["kata"])])
            ]
            if likely and min(likely) <= max(gaps.get(i, 1.0), 0.5):
                gaps[i] = min(likely + [gaps[i]] if i in gaps else likely)
                pairs.setdefault(i, -1)
        lost = missing(words, pairs)
        late = [i for i, gap in gaps.items() if gap > ambang.CAPTION_TOLERANCE]
    lost = [i for i in lost if brief.plain(words[i]["kata"]) not in known]
    late = [
        i
        for i in late
        if brief.plain(words[i]["kata"]) not in known and words[i].get("tertulis", True)
    ]
    found = [
        fault("kata terpotong", words[i]["mulai"], f"'{words[i]['kata']}' tidak terdengar utuh")
        for i in lost
    ]
    found += doubles(words, heard)
    found += [
        fault(
            "subtitle meleset", words[i]["mulai"], f"'{words[i]['kata']}' {gaps[i] * 1000:.0f} ms"
        )
        for i in late
    ]
    numbers = {
        "kata_cocok": round(len(pairs) / max(len(words), 1), 2),
        "selisih_terbesar_ms": round(max(gaps.values(), default=0) * 1000),
    }
    return found, numbers


def listener(samples: np.ndarray, language: str, whole_words=False):
    """Hear a few seconds around one word, apart from the rest of the film."""

    def listen(word: dict) -> list[dict]:
        rate = media.AUDIO_RATE
        start = max(0.0, word["mulai"] - ambang.LISTEN_AROUND)
        part = samples[round(start * rate) : round((word["selesai"] + ambang.LISTEN_AROUND) * rate)]
        whole = [(0.0, len(part) / rate)]
        again = transkrip.transcribe(part, language, pieces=whole, whole_words=whole_words)
        return [
            {**w, "mulai": w["mulai"] + start} for piece in again["bagian"] for w in piece["kata"]
        ]

    return listen


def checked_words(answers: dict) -> set[str]:
    """Words the agent compared with the source by hand: `kata=alasan; kata=alasan`."""
    parts = (p.partition("=") for p in answers.get("Kata sudah dicek", "").split(";"))
    return {brief.plain(word) for word, _, reason in parts if reason.strip()}


def against_profile(values: dict, profile: dict, answers: dict) -> list[dict]:
    """Numbers more than 25% off the profile need a reason in the brief (AC-29)."""
    found = []
    for key in COMPARED:
        goal = profile["ukuran"][key]["nilai"]
        if goal is None or values.get(key) is None:
            continue
        base = max(abs(goal), SMALLEST_BASE.get(key, 1e-6))
        off = (values[key] - goal) / base
        if abs(off) > ambang.PROFILE_TOLERANCE and not answers.get(f"Alasan {key}"):
            found.append(
                fault(
                    "menyimpang dari gaya",
                    None,
                    f"{gaya.LABELS[key]}: {values[key]}, profil {goal} ({off:+.0%}). "
                    f"Benahi, atau tulis '- Alasan {key}: ...' di BRIEF.md.",
                )
            )
    return found


def free_of(part: dict) -> tuple[str, ...]:
    """The numbers this part's own look decides, so the profile does not."""
    if adegan.wanted(part) or montase.wanted(part):
        return SCENE_DESIGN
    return BY_DESIGN if dinamis.wanted(part) else ()


def judged(plan: dict, found: dict) -> tuple[dict, dict]:
    """Every compared number over the parts it may be judged on, and the looks left out of it."""
    fps, values, left_out = plan["fps"], {}, {}
    count = len(found["change"])
    placed = [
        (p, (edl.start(p), min(edl.start(p) + round(edl.length(p) * fps), count)))
        for p in edl.parts(plan)
    ]
    edge = round(ambang.WHIP_SECONDS * fps) if len(placed) > 1 else 0
    for key in COMPARED:
        spans = [span for part, span in placed if key not in free_of(part)]
        looks = [edl.look(part) for part, _ in placed if key in free_of(part)]
        values[key] = gaya.pace(found, spans, edge)[key] if spans else None
        if looks:
            left_out[key] = list(dict.fromkeys(looks))
    return values, left_out


def exceptions(values: dict, profile: dict, left_out: dict) -> list[dict]:
    """What was not held against the profile and why, so nobody takes silence for a match."""
    return [
        {
            "ukuran": key,
            "nilai_video": values[key],
            "profil": profile["ukuran"][key]["nilai"],
            "gaya": looks,
        }
        for key, looks in left_out.items()
    ]


def language(project: Path, clips: dict) -> str:
    for clip in clips.values():
        if key := edl.transcript(project, clip).get("kunci"):
            return key["bahasa"]
    return "id"


def inspect(project: Path) -> dict:
    edit = project / "edit"
    result = edit / "hasil.mp4"
    if not result.exists():
        raise Gagal(f'Belum ada hasil render. Jalankan dulu: afk render "{project}"')
    made = read_json(edit / "render.json")
    code = media.sha256(result)
    if made["sha256"] != code or made["rencana"] != render.plan_code(project):
        raise Gagal(f'Rencana berubah sejak render terakhir. Jalankan lagi: afk render "{project}"')
    plan, answers = edl.load(project), brief.load(project)
    clips, parts = edl.inventory(project, plan), edl.parts(plan)
    fade = edl.effect(plan["potongan"][-1], "gelap")
    tail = fade.get("durasi", 0.8) if fade else 0.0
    if montase.wanted(parts[-1]):
        tail = montase.LOOKS[parts[-1]["montase"]].FADE + 0.1
    found = pictures(edit, plan, tail)
    if any(montase.wanted(p) for p in parts):
        found += strobe(result, plan["ukuran"])
    if pages := gabung.spans(plan, adegan.wanted):
        # Camera flashes at an event are real; on a drawn page nothing may blink.
        blinks = flashes(result, plan["fps"], plan["ukuran"])
        found += [f for f in blinks if any(a <= f["detik"] < b for a, b in pages)]
    samples = suara.piece(result, 0, media.probe(result)["durasi"])
    found += clicks(samples, suara.RATE, made["sambungan"])
    quiet = plan["jenis"] == "motion graphic" and brief.silent(answers)
    faults, numbers = ([], {}) if quiet and not samples.any() else loudness(result)
    found += faults
    words, heard = made["kata"], []
    faults, numbers["selisih_musik_db"] = music_gap(edit / "suara", words)
    found += faults
    if words:
        print("Mentranskrip ulang hasil", flush=True)
        tongue, samples = language(project, clips), media.audio(result)
        # A narration was read with its endings joined, so it is heard back the same way.
        voice = any(panggung.voice_only(p, clips) for p in parts)
        again = transkrip.transcribe(samples, tongue, whole_words=voice)
        heard = [w for part in again["bagian"] for w in part["kata"]]
        silent = montase.translated(plan)
        words = [w | {"tertulis": w.get("potongan") not in silent} for w in words]
        faults, spoken = speech(
            words, heard, listener(samples, tongue, voice), checked_words(answers)
        )
        found += faults
        numbers |= spoken
    wanted = brief.seconds(answers["Durasi"])
    if wanted:
        low, high = wanted
        exact = low != high or plan["jenis"] == "motion graphic"
        slack = ambang.LENGTH_TOLERANCE if exact else max(0.1 * high, 0.5)
        if not low - slack <= made["durasi"] <= high + slack:
            if not answers.get("Alasan durasi"):
                found.append(
                    fault(
                        "durasi",
                        None,
                        f"{made['durasi']:.1f} detik, brief meminta {answers['Durasi']}. "
                        "Benahi, atau tulis '- Alasan durasi: ...' di BRIEF.md.",
                    )
                )
    scanned = gaya.find(result)
    values, _ = gaya.measure(result, scanned)
    skipped = []
    if profile := periksa.profile_of(project):
        compared, left_out = judged(plan, scanned)
        found += against_profile(compared, profile, answers)
        skipped = exceptions(values, profile, left_out)
    if not found:
        critic_sheets(project, made["sambungan_gambar"], heard)
    return {
        "sha256": code,
        "lolos": not found,
        "temuan": sorted(found, key=lambda f: f["detik"] or 0),
        "ukuran": {"durasi": made["durasi"], **numbers, **values},
        "tidak_dibandingkan": skipped,
    }


def critic_sheets(project: Path, joins: list[float], heard: list[dict]) -> list[Path]:
    """What the critic looks at: a frame every half second and one after every join (F10)."""
    edit = project / "edit"
    result = edit / "hasil.mp4"
    info = media.probe(result)
    ends = info["durasi"] - 2 / info["fps"]
    opening = min(ambang.CRITIC_OPENING_SECONDS, ends)
    times = {round(t, 2) for t in np.arange(0, opening, ambang.CRITIC_OPENING_STEP).tolist()}
    times |= {round(t, 2) for t in np.arange(opening, ends, ambang.CRITIC_STEP).tolist()}
    times |= {round(j + 0.04, 2) for j in joins}
    times = sorted(t for t in times if t <= ends)
    size = media.fit(info["ukuran"], *lembar.TILE)
    with ThreadPoolExecutor(4) as pool:
        frames = list(pool.map(lambda t: media.frame_at(result, t, *size), times))
    marks = {round(j + 0.04, 2) for j in joins}
    tiles = [
        (f, f"{media.clock(t)}{' sambungan' if t in marks else ''}")
        for f, t in zip(frames, times, strict=True)
    ]
    for stale in (edit / "lembar").glob("hasil-*.jpg"):
        stale.unlink()
    lines, last = [], None
    for word in heard:
        if last is None or word["mulai"] - last > ambang.PHRASE_GAP:
            lines.append(f"[{media.clock(word['mulai'])}]")
        lines[-1] += f" {word['kata']}"
        last = word["selesai"]
    (edit / "hasil.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return lembar.draw_sheets(tiles, edit / "lembar", "hasil")


def advice(report: dict) -> str:
    if not {"kata terpotong", "subtitle meleset"} & {f["jenis"] for f in report["temuan"]}:
        return ""
    return (
        "\nUntuk kata terpotong, longgarkan potongannya. Untuk subtitle meleset, betulkan 'mulai' "
        "kata itu di edit/transkrip. Kalau setelah dicek di sumbernya ternyata utuh, tulis "
        "'- Kata sudah dicek: kata=alasan; kata=alasan' di BRIEF.md, lalu render lagi."
    )


def main(args) -> int:
    project = Path(args.folder).resolve()
    report = inspect(project)
    write_json(project / "edit" / "qc.json", report)
    for key, value in report["ukuran"].items():
        print(f"- {gaya.LABELS.get(key, key)}: {value}")
    for item in report["tidak_dibandingkan"]:
        print(
            f"- tidak dibandingkan di bagian {', '.join(item['gaya'])}: "
            f"{gaya.LABELS[item['ukuran']]} (seluruh video {item['nilai_video']}, "
            f"profil {item['profil']})"
        )
    if not report["lolos"]:
        lines = [
            f"{'' if f['detik'] is None else media.clock(f['detik']) + ' '}{f['jenis']}: "
            f"{f['rincian']}"
            for f in report["temuan"]
        ]
        raise Gagal(f"QC gagal, {len(lines)} temuan:\n- " + "\n- ".join(lines) + advice(report))
    print("QC lolos. Bahan pengkritik: edit/lembar/hasil-*.jpg, edit/hasil.txt, edit/qc.json.")
    print(f'Setelah dikritik, lanjutkan dengan: afk serah "{project}"')
    return 0
