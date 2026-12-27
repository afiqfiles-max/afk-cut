"""`afk periksa`: refuse a cut list that breaks a rule, before any rendering."""

import copy
import re
from collections import Counter
from pathlib import Path

from . import (
    adegan,
    ambang,
    brief,
    dinamis,
    draf,
    edl,
    event,
    gabung,
    grafis,
    montase,
    musik,
    panggung,
    tumpukan,
)
from .alat import Gagal, read_json, write_json
from .media import clock


def _label(cut: dict) -> str:
    return f"Potongan {cut.get('id', '?')} ({cut.get('sumber')} {clock(cut.get('masuk', 0))})"


def effects(name: str, cut: dict) -> list[str]:
    wrong = []
    for item in cut.get("efek", []):
        if item.get("jenis") not in edl.EFFECTS:
            wrong.append(f"{name}: efek '{item.get('jenis')}' tidak dikenal.")
        elif not str(item.get("alasan", "")).strip():
            wrong.append(f"{name}: efek {item['jenis']} belum punya alasan.")
        elif item["jenis"] == "lambat" and not 0.2 <= item.get("kecepatan", 0) < 1:
            wrong.append(f"{name}: efek lambat butuh kecepatan 0,2 sampai 1.")
        elif item["jenis"] == "cepat" and not 1 < item.get("kecepatan", 0) <= ambang.FASTEST:
            wrong.append(f"{name}: efek cepat butuh kecepatan di atas 1 sampai {ambang.FASTEST}.")
        elif item["jenis"] == "zoom" and not (
            1 <= item.get("ke", 0) <= ambang.ZOOM_MAX
            and 1 <= item.get("dari", 1) <= ambang.ZOOM_MAX
        ):
            wrong.append(f"{name}: zoom butuh 'ke' antara 1 dan {ambang.ZOOM_MAX}.")
    return wrong


def matches_brief(plan: dict, answers: dict) -> list[str]:
    """The plan is for the video the brief describes, so no rule set can be skipped."""
    wrong = []
    kind = answers.get("Jenis", "").lower()
    if kind and plan["jenis"] != kind:
        wrong.append(f"'jenis' di edl.json '{plan['jenis']}', di BRIEF.md '{kind}'.")
    if plan["jenis"] not in brief.KINDS:
        wrong.append(f"'jenis' harus salah satu dari {', '.join(brief.KINDS)}.")
    if answers.get("Rasio"):
        wide, tall = brief.size_for(answers["Rasio"])
        here = plan["ukuran"]
        if abs(here[0] / here[1] - wide / tall) > 0.01 or min(here) < min(wide, tall):
            wrong.append(f"'ukuran' {here}, BRIEF.md meminta {answers['Rasio']} ({wide}x{tall}).")
    return wrong


def shape(plan: dict, clips: dict[str, dict]) -> list[str]:
    """Rules that hold for every kind of video."""
    wrong, seen = [], set()
    for cut in plan["potongan"]:
        name = _label(cut)
        clip = clips.get(cut.get("sumber"))
        if cut.get("id") in seen:
            wrong.append(f"{name}: id dipakai dua kali.")
        seen.add(cut.get("id"))
        if clip is None:
            wrong.append(f"{name}: sumber tidak ada di inventaris.")
            continue
        if not 0 <= cut["masuk"] < cut["keluar"] <= clip["durasi"] + 0.02:
            wrong.append(f"{name}: rentang di luar klip ({clip['durasi']:.2f} detik).")
            continue
        if not str(cut.get("alasan", "")).strip():
            wrong.append(f"{name}: belum punya alasan.")
        if cut.get("suara", "asli") not in edl.SOUNDS:
            wrong.append(f"{name}: suara harus {', '.join(edl.SOUNDS)}.")
        faults = effects(name, cut)
        wrong += faults
        if not faults and edl.frame_count(cut, plan["fps"]) < ambang.MIN_SHOT_FRAMES:
            wrong.append(f"{name}: lebih pendek dari {ambang.MIN_SHOT_FRAMES} frame.")
    return wrong


def _inserts(plan: dict, clips: dict[str, dict]) -> list[str]:
    wrong, busy, total = [], 0.0, edl.length(plan)
    for item in sorted(plan.get("sisipan", []), key=lambda i: i.get("mulai", 0)):
        name = f"Sisipan di {clock(item.get('mulai', 0))}"
        clip = clips.get(item.get("sumber"))
        if clip is None:
            wrong.append(f"{name}: sumber tidak ada di inventaris.")
            continue
        faults = effects(name, item)
        wrong += faults
        if faults:
            continue
        size = edl.frame_count(item, plan["fps"]) / plan["fps"]
        if not 0 <= item["masuk"] < item["keluar"] <= clip["durasi"] + 0.02:
            wrong.append(f"{name}: rentang di luar klip.")
        if not str(item.get("alasan", "")).strip():
            wrong.append(f"{name}: belum punya alasan.")
        if item["mulai"] < busy - 1e-6 or item["mulai"] + size > total + 0.05:
            wrong.append(f"{name}: menimpa sisipan lain atau melewati akhir video.")
        busy = item["mulai"] + size
    if not wrong and plan.get("sisipan"):
        wrong += [
            f"Di {clock(p.start / plan['fps'])} cuma terlihat {p.count} frame di tepi sisipan. "
            "Rapatkan 'mulai' atau panjang sisipannya."
            for p in edl.seen(plan)
            if p.count < ambang.MIN_SHOT_FRAMES
        ]
    return wrong


def style(plan: dict, profile: dict | None) -> list[str]:
    """Effects may not exceed the profile; without one, only hard cuts are allowed (EC-15)."""
    drawn = dinamis.wanted(plan) or adegan.wanted(plan) or montase.wanted(plan)
    if drawn:
        # Their camera and joins are made by the machine, and the user approved them as looks.
        profile = None
    count = {kind: 0 for kind in edl.EFFECTS}
    for cut in plan["potongan"] + plan.get("sisipan", []):
        for item in cut.get("efek", []):
            # Reframing a shot without moving is a crop, not a zoom.
            still = item.get("jenis") == "zoom" and item.get("dari", 1.0) == item.get("ke")
            # The highlight looks run many shots a little slower than life.
            mild = montase.wanted(plan) and item.get("kecepatan", 0) >= ambang.SLOW_MOTION
            if item.get("jenis") in count and not still and not mild:
                count[item["jenis"]] += 1
    wrong = []
    if "bagian_ke" not in plan and count["lambat"] > ambang.MAX_SLOW_MOTION:
        wrong.append(f"Slow motion {count['lambat']} kali, paling banyak {ambang.MAX_SLOW_MOTION}.")
    soft = sum(count[kind] for kind in edl.SOFT)
    if profile is None:
        if count["zoom"] or soft:
            reason = "Belum ada profil gaya"
            if drawn:
                reason = "Gaya ini menggerakkan kamera dan menyambung gambar sendiri"
            wrong.append(f"{reason}, jadi zoom dan transisi tidak boleh dipakai.")
        return wrong
    room = 1 + ambang.PROFILE_TOLERANCE
    values = {key: item["nilai"] or 0 for key, item in profile["ukuran"].items()}
    # One is always allowed, so a short video is not refused by rounding.
    zooms = max(1, values["zoom_per_menit"] * room * edl.length(plan) / 60)
    if count["zoom"] > zooms:
        wrong.append(f"Zoom {count['zoom']} kali, profil memberi ruang {int(zooms)}.")
    joins = len(plan["potongan"]) - 1 + 2 * len(plan.get("sisipan", []))
    softest = max(1, values["transisi_porsi"] * room * joins)
    if soft > softest:
        wrong.append(f"Transisi selain hard cut {soft} kali, profil memberi ruang {int(softest)}.")
    return wrong


def speech_edges(project: Path, plan: dict, clips: dict[str, dict]) -> list[str]:
    """No cut may fall inside a word or shave the word it keeps (AC-12)."""
    wrong = []
    for cut in plan["potongan"]:
        if cut.get("suara", "asli") != "asli" or cut.get("sumber") not in clips:
            continue
        words = edl.words_of(project, clips[cut["sumber"]])
        for edge in ("masuk", "keluar"):
            at = cut[edge]
            for word in words:
                if word["mulai"] < at < word["selesai"]:
                    wrong.append(
                        f"{_label(cut)}: {edge} {clock(at)} ada di tengah kata '{word['kata']}' "
                        f"({clock(word['mulai'])}-{clock(word['selesai'])})."
                    )
        numbered = [
            n
            for n, w in enumerate(words)
            if cut["masuk"] <= w["mulai"] and w["selesai"] <= cut["keluar"]
        ]
        if not numbered:
            continue
        first, last = numbered[0], numbered[-1]
        ends = clips[cut["sumber"]]["durasi"]
        left = words[first]["mulai"] - (words[first - 1]["selesai"] if first else 0)
        right = (words[last + 1]["mulai"] if last + 1 < len(words) else ends) - words[last][
            "selesai"
        ]
        for word, room, most in (
            (words[first], words[first]["mulai"] - cut["masuk"], left),
            (words[last], cut["keluar"] - words[last]["selesai"], right),
        ):
            # Where words touch there is no room to give, and the edge between them is the cut.
            if room < min(ambang.MIN_ROOM, most) - 2e-3:
                wrong.append(
                    f"{_label(cut)}: kata '{word['kata']}' terlalu mepet ujung potongan. "
                    f"Beri ruang {ambang.MIN_ROOM * 1000:.0f} ms atau pindahkan potongannya."
                )
    return wrong


def _covered(start: float, end: float, spans: list[tuple[float, float]]) -> bool:
    middle = (start + end) / 2
    return any(a <= middle <= b for a, b in spans)


def discards(plan: dict) -> list[str]:
    return [
        f"Dibuang {item['sumber']} {clock(item['masuk'])}: belum punya {key}."
        for item in plan.get("dibuang", [])
        # An event clip may be dropped for its picture alone.
        for key in (("alasan",) if plan["jenis"] == "event" else ("ucapan", "alasan"))
        if not str(item.get(key) or "").strip()
    ]


def talking_head(project: Path, plan: dict, clips: dict[str, dict], owed=None) -> list[str]:
    """The talk runs forward, and every word of the `owed` clips is heard or listed."""
    wrong, order = [], {name: n for n, name in enumerate(clips)}
    # Parts of a film may bring their speakers in any order; each recording still runs forward.
    lasts: dict[str | None, tuple] = {}
    for number, cut in enumerate(plan["potongan"]):
        if cut["sumber"].startswith(edl.GRAPHICS):
            continue
        if cut.get("cuplikan"):
            # A line from later may open the film; anywhere else it would scramble the talk.
            if number:
                wrong.append(f"{_label(cut)}: 'cuplikan' hanya untuk potongan pertama.")
            if any(
                c["sumber"] == cut["sumber"]
                and min(c["keluar"], cut["keluar"]) - max(c["masuk"], cut["masuk"]) > 0.02
                for c in plan["potongan"][number + 1 :]
            ):
                wrong.append(f"{_label(cut)}: bagian cuplikan masih dipakai lagi di belakang.")
            continue
        here = (order.get(cut["sumber"], -1), cut["masuk"])
        run = None if owed is None else cut["sumber"]
        if here < lasts.get(run, (-1, -1.0)):
            wrong.append(f"{_label(cut)}: urutannya mundur dari potongan sebelumnya.")
        lasts[run] = (here[0], cut["keluar"] - 1e-6)
    thrown = plan.get("dibuang", [])
    told = {name: clip for name, clip in clips.items() if clip.get("narasi")}
    heard = plan.get("terdengar", plan["potongan"])
    for name, clip in (told or clips if owed is None else owed).items():
        # Muted or slowed speech is not heard, so its words count as thrown away.
        used = [
            (c["masuk"], c["keluar"])
            for c in heard
            if c["sumber"] == name and c.get("suara", "asli") == "asli" and edl.speed(c) == 1
        ]
        listed = [(d["masuk"], d["keluar"]) for d in thrown if d.get("sumber") == name]
        for word in edl.words_of(project, clip):
            kept = _covered(word["mulai"], word["selesai"], used)
            noted = _covered(word["mulai"], word["selesai"], listed)
            if kept == noted:
                state = "dipakai tetapi juga tercatat dibuang" if kept else "hilang tanpa catatan"
                wrong.append(f"{name} {clock(word['mulai'])}: kata '{word['kata']}' {state}.")
    return wrong


def big_words(project: Path, plan: dict, clips: dict[str, dict]) -> list[str]:
    """Every big word is spoken, and no stack runs across a join (AC-35)."""
    if not dinamis.wanted(plan):
        return []
    unknown = {style for stack in plan.get("teks_besar", []) for _, style in stack}
    if unknown := sorted(unknown - set(tumpukan.STYLES)):
        known = ", ".join(tumpukan.STYLES)
        return [f"Gaya teks besar {', '.join(unknown)} tidak dikenal. Pilih dari {known}."]
    spelling = brief.load(project).get("Ejaan nama", "")
    groups, wrong = tumpukan.match(plan, edl.spoken(project, plan, clips), spelling)
    return wrong + dinamis.place_stacks(plan, groups)[1]


def song_length(project: Path, plan: dict) -> list[str]:
    """A song that runs out is never looped; the film ends with a phrase (EC-12)."""
    if not plan.get("musik"):
        return []
    found = musik.current_map(project, plan)
    begin = plan["musik"].get("masuk", 0.0)
    left = found["durasi"] - begin
    if edl.length(plan) <= left + 0.05:
        return []
    ends = [end - begin for end in found["akhir_frasa"] if begin < end <= found["durasi"]]
    goal = f"Akhiri video di {clock(ends[-1])}, akhir frasa lagu." if ends else "Pendekkan video."
    return [f"Musik habis di {clock(left)}, video {clock(edl.length(plan))}. {goal}"]


def doubled(project: Path, plan: dict, clips: dict[str, dict]) -> list[str]:
    """The same words twice in a row in what will be heard."""
    words = edl.spoken(project, plan, clips)
    meant = {n for n, cut in enumerate(plan["potongan"]) if cut.get("ulang_sengaja")}
    runs: list[list[int]] = []
    led = [part["jenis"] != "event" for part in edl.parts(plan) for _ in part["potongan"]]
    for number, second in sorted(draf.stutters(words, set()).items()):
        between = [w["potongan"] for w in words[number : second + 1]]
        if words[second]["potongan"] in meant:
            continue
        if "bagian" in plan and (
            # Chatter in a highlight is not a retake, and a silent shot keeps two lines apart.
            not (led[between[0]] or led[between[-1]])
            or any(b - a > 1 for a, b in zip(between, between[1:], strict=False))
        ):
            continue
        if runs and runs[-1][1] == number - 1:
            runs[-1][1] = number
        else:
            runs.append([number, number])
    return [
        f"'{' '.join(w['kata'] for w in words[start : end + 1][:8])}' terdengar dua kali "
        f"berurutan di {clock(words[start]['mulai'])}. Buang salah satunya, atau isi "
        "'ulang_sengaja' dengan alasannya."
        for start, end in runs
    ]


def profile_of(project: Path) -> dict | None:
    path = project / "edit" / "gaya.json"
    return read_json(path) if path.exists() else None


def fit_to_beat(project: Path, plan: dict) -> tuple[dict, int]:
    """The plan with its montage on the beat, as far as that breaks no other rule."""
    clips = edl.inventory(project, plan)

    def broken(candidate: dict) -> Counter:
        beat = [
            f"{gabung.name_of(part)}: {fault}" if "bagian_ke" in part else fault
            for part in edl.parts(candidate)
            for fault in event.rhythm(project, part, clips)
        ]
        if "bagian" in candidate:
            beat += event.part_joins(project, candidate, clips)
        found = [p for p in problems(project, candidate) if p not in beat]
        # Times shift with every move, so only the wording says which rule is broken.
        return Counter(re.sub(r"\d", "", p) for p in found)

    most = broken(plan)
    # A page that was checked no longer fits when its part changes length, so pages give way first.
    pages = "bagian" in plan
    for inserts, silent in ((1, 1), (1, 0), (0, 1), (0, 0)) if pages else ((1, 0), (0, 0)):
        candidate = copy.deepcopy(plan)
        moved = 0
        for number in range(len(edl.parts(candidate))):
            # Taken anew each time: a part starts later on the song when one before it grew.
            part = edl.parts(candidate)[number]
            blank = all(c["sumber"] == edl.BLANK for c in part["potongan"])
            if "bagian_ke" not in part or part.get("montase") or (silent and blank):
                moved += event.snap(project, part, clips, bool(inserts), edl.flat(candidate))
        candidate = edl.flat(candidate)
        if broken(candidate) <= most:
            return candidate, moved
    return plan, 0


def follows_speech(project: Path, plan: dict, clips: dict[str, dict]) -> bool:
    """A film led by one voice: every word is kept or listed, and every breath is cut."""
    voice = any(clip.get("narasi") for clip in clips.values())
    return plan["jenis"] == "talking head" or (plan["jenis"] == "motion graphic" and voice)


def silences(project: Path, plan: dict, clips: dict[str, dict]) -> list[str]:
    """Pauses, breaths and fillers left inside what will be heard (AC-40)."""
    wrong = []
    for number, cut in enumerate(plan["potongan"], 1):
        if cut.get("suara", "asli") != "asli" or edl.speed(cut) != 1 or cut.get("jeda_sengaja"):
            continue
        clip = clips[cut["sumber"]]
        words = [
            w
            for w in edl.words_of(project, clip)
            if cut["masuk"] <= (w["mulai"] + w["selesai"]) / 2 < cut["keluar"]
        ]
        if not words:
            continue
        edges = [cut["masuk"]] + [w["selesai"] for w in words]
        begins = [w["mulai"] for w in words] + [cut["keluar"]]
        last = number == len(plan["potongan"]) and plan.get("penutup", True)
        hold = ambang.LAST_HOLD if last else ambang.PAUSE_MAX
        most = [ambang.PAUSE_MAX] * len(words) + [hold]
        for a, b, allowed in zip(edges, begins, most, strict=True):
            if b - a > allowed + 0.02:
                wrong.append(
                    f"{_label(cut)}: jeda {b - a:.2f} detik di {clock(a)}. Pecah potongannya, "
                    "atau isi 'jeda_sengaja' dengan alasannya."
                )
        for sound in edl.transcript(project, clip)["bunyi_tanpa_kata"]:
            shared = min(sound["selesai"], cut["keluar"]) - max(sound["mulai"], cut["masuk"])
            inside = words[0]["mulai"] < sound["mulai"] < words[-1]["selesai"]
            if follows_speech(project, plan, clips) and inside and shared > ambang.PAUSE_MAX:
                wrong.append(
                    f"{_label(cut)}: napas atau bunyi tanpa kata di {clock(sound['mulai'])}. "
                    "Pecah potongannya di sana."
                )
    return wrong


def problems(project: Path, plan: dict | None = None, draft=False) -> list[str]:
    plan = plan or edl.load(project)
    clips = edl.inventory(project, plan)
    if "bagian" in plan:
        return _combined(project, plan, clips, draft)
    wrong = matches_brief(plan, brief.load(project))
    wrong += shape(plan, clips) + _inserts(plan, clips) + panggung.mismatch(plan, clips)
    if dinamis.wanted(plan) and plan["jenis"] != "talking head":
        wrong.append("Gaya dinamis hanya untuk talking head. Hapus 'gaya_gambar'.")
    wrong = wrong or montase.shape(project, plan, clips)
    if wrong:
        return wrong
    wrong = discards(plan) + style(plan, profile_of(project)) + speech_edges(project, plan, clips)
    if follows_speech(project, plan, clips):
        wrong += talking_head(project, plan, clips) + doubled(project, plan, clips)
        wrong += big_words(project, plan, clips)
    if plan["jenis"] == "event":
        wrong += event.problems(project, plan, clips) + montase.problems(project, plan, clips)
    wrong += silences(project, plan, clips) + grafis.problems(project, plan)
    if not draft:
        wrong += adegan.problems(project, plan, clips)
    return wrong + song_length(project, plan)


def _spoken_film(plan: dict, clips: dict[str, dict]) -> tuple[dict, dict]:
    """What the voice-led parts say, as one film, so a clip may be spread over several parts."""
    led = [p for p in edl.parts(plan) if p["jenis"] != "event"]
    cuts = [c for p in led for c in p["potongan"] if c["sumber"] != edl.BLANK]
    names = {c["sumber"] for c in cuts if c.get("suara", "asli") == "asli"}
    names |= {name for name, clip in clips.items() if clip.get("narasi")}
    if plan["jenis"] == "talking head":
        # A take nobody uses was left out by someone; chatter in a highlight's clips was not.
        names |= set(clips) - {p.source for p in event.on_screen(plan)} - {edl.BLANK}
    owed = {name: clip for name, clip in clips.items() if name in names}
    return {
        "jenis": "talking head",
        "fps": plan["fps"],
        "potongan": cuts,
        # A highlight may carry a sentence on.
        "terdengar": plan["potongan"],
        "dibuang": plan.get("dibuang", []),
    }, owed


def _combined(project: Path, plan: dict, clips: dict[str, dict], draft: bool) -> list[str]:
    """Each part by the rules of its own look, and the film by the rules for all of it."""
    parts = edl.parts(plan)

    def each(rule) -> list[str]:
        return [f"{gabung.name_of(part)}: {fault}" for part in parts for fault in rule(part)]

    wrong = matches_brief(plan, brief.load(project)) + shape(plan, clips)
    wrong = wrong or gabung.shape(plan) + each(
        lambda part: (
            _inserts(part, clips)
            + panggung.mismatch(part, clips)
            + montase.shape(project, part, clips)
        )
    )
    if wrong:
        return wrong
    slow = sum(
        effect.get("jenis") == "lambat"
        and not (part.get("montase") and effect.get("kecepatan", 0) >= ambang.SLOW_MOTION)
        for part in parts
        for cut in part["potongan"] + part.get("sisipan", [])
        for effect in cut.get("efek", [])
    )
    if slow > ambang.MAX_SLOW_MOTION:
        wrong.append(f"Slow motion {slow} kali, paling banyak {ambang.MAX_SLOW_MOTION}.")
    wrong += discards(plan) + speech_edges(project, plan, clips)
    said, owed = _spoken_film(plan, clips)
    if said["potongan"] or plan["jenis"] == "talking head":
        wrong += talking_head(project, said, clips, owed)
    if said["potongan"]:
        wrong += doubled(project, plan, clips)
    wrong += event.moments(project, plan, brief.load(project)) + event.twice(plan)
    wrong += event.one_clip_runs(plan, clips) + event.part_joins(project, plan, clips)
    wrong += gabung.late_title(plan)

    def own(part: dict) -> list[str]:
        found = style(part, None) + silences(project, part, clips)
        if part["jenis"] == "event":
            found += event.problems(project, part, clips) + montase.problems(project, part, clips)
        else:
            found += big_words(project, part, clips)
        return found if draft else found + adegan.problems(project, part, clips)

    return wrong + each(own) + grafis.problems(project, plan) + song_length(project, plan)


def main(args) -> int:
    project = Path(args.folder).resolve()
    if args.draf:
        target = edl.edl_path(project)
        if target.exists() and not args.timpa:
            raise Gagal(f"{target} sudah ada. Tambahkan --timpa kalau mau dibuat ulang.")
        answers = brief.require(project)
        voice = any(clip.get("narasi") for clip in edl.inventory(project).values())
        kind = "motion graphic" if voice else "talking head"
        plan = draf.build(project, brief.size_for(answers["Rasio"]), kind)
        write_json(target, plan)
        print(
            f"Draf: {len(plan['potongan'])} potongan, {len(plan['dibuang'])} bagian dibuang, "
            f"{edl.length(plan):.1f} detik."
        )
    if args.beat:
        plan = edl.load(project)
        if not plan.get("musik"):
            raise Gagal("Rencana ini belum punya 'musik', jadi tidak ada beat untuk diikuti.")
        plan, moved = fit_to_beat(project, plan)
        edl.save(project, plan)
        print(f"{moved} ujung potongan digeser ke beat.")
        if not moved:
            print("Kalau masih ada yang meleset, menggesernya akan melanggar aturan lain.")
    wrong = problems(project)
    if wrong:
        raise Gagal("Rencana ditolak:\n- " + "\n- ".join(wrong))
    print("Rencana lolos.")
    return 0
