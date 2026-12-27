"""Rules and beat fitting for event films."""

from bisect import bisect_right
from pathlib import Path

import numpy as np

from . import ambang, brief, edl, momen, montase, musik
from .media import clock


def on_screen(plan: dict) -> list[montase.Shown]:
    """Every stretch of footage the viewer sees, in viewing order."""
    if "bagian" in plan:
        found, cuts = [], 0
        for part in edl.parts(plan):
            # A page without footage shows none.
            for p in [] if part.get("adegan") in edl.MOTION else on_screen(part):
                found.append(p._replace(cut=p.cut + cuts, at=p.at + edl.start(part)))
            cuts += len(part["potongan"])
        return found
    if montase.wanted(plan):
        return montase.shown(plan)
    return [
        montase.Shown(n, p.item["sumber"], *edl.footage(p, plan["fps"]), p.start, p.count, False)
        for n, p in enumerate(edl.seen(plan))
    ]


def moments(project: Path, plan: dict, answers: dict) -> list[str]:
    """Every moment the user marked can be seen in the film (AC-16)."""
    wanted = momen.wanted(project, answers)
    if not wanted:
        return []
    known, wrong, fps = momen.load(project), [], plan["fps"]
    pieces = on_screen(plan)
    for number in wanted:
        item = known.get(number)
        if item is None:
            wrong.append(f"Momen wajib {number} tidak ada di momen.html.")
            continue
        shown = [
            p.count / fps
            for p in pieces
            # A still shows one instant, and the seconds around it look the same.
            for reach in (ambang.STILL_REACH if p.still else 0,)
            if p.source == item["sumber"]
            and p.start - reach - 1e-6 <= item["detik"] < p.end + reach - 1e-6
        ]
        place = f"{item['sumber']} {clock(item['detik'])}"
        if not shown:
            wrong.append(
                f"Momen wajib {number} ({place}) belum terlihat di rencana. Masukkan detik itu, "
                "dan pastikan tidak tertutup sisipan."
            )
        elif item["cacat"] and min(shown) > ambang.MOMENT_FAULTY_SECONDS:
            wrong.append(
                f"Momen wajib {number} ({place}) {' dan '.join(item['cacat'])}. Pendekkan "
                f"sampai {ambang.MOMENT_FAULTY_SECONDS} detik, lalu laporkan saat menyerahkan."
            )
    return wrong


def twice(plan: dict) -> list[str]:
    """No footage is seen twice (AC-18), not in another part either (AC-57)."""
    wrong, fps = [], plan["fps"]
    pieces = on_screen(plan)
    ranges = [(p.source, p.start, p.end) for p in pieces]
    for i, (name, start, end) in enumerate(ranges):
        for other, a, b in ranges[i + 1 :]:
            # Lengths are whole frames, so neighbours may share the rounding.
            if name == other and min(end, b) - max(start, a) > 1 / fps:
                wrong.append(
                    f"{name} {clock(max(start, a))}-{clock(min(end, b))} dipakai dua kali."
                )
    return wrong


def one_clip_runs(plan: dict, clips: dict[str, dict]) -> list[str]:
    """No three shots in a row from one clip (AC-18).

    For a film of parts: the rows that run from one highlight into the next.
    """
    wrong, fps, pieces = [], plan["fps"], on_screen(plan)
    parts = edl.parts(plan)
    # Inserts shift the numbers of shots, so a shot is placed by its first frame.
    starts = [edl.start(part) for part in parts]
    # Speech or a page between two highlights ends the row.
    stretch = np.cumsum([not montase.wanted(part) for part in parts])

    def home(at: int) -> int:
        return bisect_right(starts, at) - 1

    if "bagian" in plan:
        pieces = [p for p in pieces if montase.wanted(parts[home(p.at)])]
        if len({home(p.at) for p in pieces}) < 2:
            return []
    filmed = {name: clip for name, clip in clips.items() if edl.filmed(name, clip)}
    sharp = np.median([c["skor"]["tajam"] for c in filmed.values()])
    usable = {
        name
        for name, clip in filmed.items()
        if clip["skor"]["tajam"] >= ambang.USABLE_SHARPNESS * sharp
    }
    run, shots = ambang.SAME_CLIP_RUN, {}
    for piece in pieces:
        shots.setdefault((piece.cut, piece.at), set()).add(piece.source)
    shots = list(shots.items())
    for i in range(len(shots) - run + 1):
        row = {home(at) for (_, at), _ in shots[i : i + run]}
        if "bagian" in plan and (len(row) == 1 or len({stretch[n] for n in row}) > 1):
            continue
        names = set().union(*(found for _, found in shots[i : i + run]))
        if len(names) == 1 and usable - names:
            wrong.append(
                f"{run} shot berurutan mulai {clock(shots[i][0][1] / fps)} semuanya dari "
                f"{names.pop()}. Selingi klip lain."
            )
    return wrong


def speech_sources(project: Path, plan: dict, clips: dict[str, dict]) -> list[str]:
    """Silent or windy clips may be seen but not listened to (EC-04)."""
    wrong = []
    for cut in plan["potongan"]:
        if cut.get("suara", "asli") != "asli":
            continue
        clip = clips[cut["sumber"]]
        bad = [m for m in clip["masalah"] if m.startswith(("berangin", "suara kosong", "tanpa"))]
        if bad:
            wrong.append(
                f"Potongan {cut['id']} ({cut['sumber']}): {bad[0]}. Pakai suara latar atau bisu."
            )
    return wrong


def excerpts(project: Path, plan: dict, clips: dict[str, dict]) -> set[int]:
    """Indices of cuts that carry a speech excerpt, not just a stray word."""
    said: dict[int, list[float]] = {}
    for word in edl.spoken(project, plan, clips):
        said.setdefault(word["potongan"], []).append(word["selesai"] - word["mulai"])
    placed, fps = edl.timeline(plan), plan["fps"]
    return {
        n
        for n, sizes in said.items()
        if len(sizes) >= ambang.EXCERPT_MIN_WORDS
        or sum(sizes) >= ambang.EXCERPT_SHARE * placed[n]["jumlah"] / fps
    }


def beat_times(plan: dict, found: dict) -> np.ndarray:
    return np.array(found["beat"]) - plan["musik"].get("masuk", 0.0)


def grid_for(beats: np.ndarray, seconds: float) -> np.ndarray:
    """A shot shorter than a beat may also end between two beats, as fast montages do."""
    if len(beats) < 2 or seconds > 0.75 * np.median(np.diff(beats)):
        return beats
    return np.sort(np.r_[beats, (beats[1:] + beats[:-1]) / 2])


def rhythm(project: Path, plan: dict, clips: dict[str, dict]) -> list[str]:
    """Montage cuts land on the beat (AC-17), but not all shots are equally long."""
    found = musik.current_map(project, plan)
    talking = excerpts(project, plan, clips)
    pieces, fps = edl.seen(plan), plan["fps"]
    joins = [
        (one, two)
        for one, two in zip(pieces, pieces[1:], strict=False)
        if one.cut not in talking and two.cut not in talking
    ]
    if not found["jelas"] or not joins:
        return []
    beats, off = beat_times(plan, found), []
    for one, two in joins:
        at = two.start / fps
        marks = grid_for(beats, min(one.count, two.count) / fps)
        near = marks[np.argmin(np.abs(marks - at))]
        if abs(near - at) * fps > ambang.BEAT_FRAMES:
            off.append(f"{clock(at)} ({one.item['sumber']}, beat {clock(near)})")
    wrong = []
    share = 1 - len(off) / len(joins)
    if share < ambang.BEAT_SHARE:
        wrong.append(
            f"Baru {share:.0%} sambungan montage jatuh di beat, minimal {ambang.BEAT_SHARE:.0%}. "
            f"Yang meleset: {', '.join(off)}. Geser dengan: afk periksa --beat."
        )
    sizes = [one.count for one, _ in joins]
    if len(sizes) >= ambang.SAME_LENGTH_MIN_SHOTS:
        usual = np.median(sizes)
        same = np.mean([abs(s - usual) <= ambang.BEAT_FRAMES for s in sizes])
        if same >= ambang.SAME_LENGTH_SHARE:
            wrong.append(
                f"{same:.0%} shot montage sama panjang. Variasikan mengikuti energi lagu: "
                "pendek di puncak, panjang di bagian tenang."
            )
    return wrong


def part_joins(project: Path, plan: dict, clips: dict[str, dict]) -> list[str]:
    """One part gives way to the next on the beat, unless somebody is speaking there (AC-57)."""
    if not plan.get("musik"):
        return []
    found = musik.current_map(project, plan)
    if not found["jelas"]:
        return []
    talking, placed = excerpts(project, plan, clips), edl.timeline(plan)
    beats, fps, wrong, first = beat_times(plan, found), plan["fps"], [], 0
    for number, part in enumerate(plan["bagian"], 1):
        one, two = placed[first - 1], placed[first]
        if number > 1 and not {first - 1, first} & talking:
            at = two["awal"] / fps
            marks = grid_for(beats, min(one["jumlah"], two["jumlah"]) / fps)
            near = marks[np.argmin(np.abs(marks - at))]
            if abs(near - at) * fps > ambang.BEAT_FRAMES:
                wrong.append(
                    f"Bagian {number} ({edl.look(part)}) mulai di {clock(at)}, beat terdekat "
                    f"{clock(near)}. Geser dengan afk periksa --beat, atau ubah 'keluar' potongan "
                    f"{one['id']}."
                )
        first += len(part["potongan"])
    return wrong


def problems(project: Path, plan: dict, clips: dict[str, dict]) -> list[str]:
    wrong = one_clip_runs(plan, clips) + speech_sources(project, plan, clips)
    if "bagian_ke" not in plan:
        # Seen over the whole film, so a part leaves these to it.
        wrong = moments(project, plan, brief.load(project)) + twice(plan) + wrong
    if plan.get("musik"):
        wrong += rhythm(project, plan, clips)
    return wrong


def _best_length(plan, item, at: int, clips, marked, beats) -> int:
    """The frame count nearest to the planned one that ends on a beat and has footage."""
    fps, speed = plan["fps"], edl.speed(item)
    count = edl.frame_count(item, fps)
    later = [
        c["masuk"] - item["masuk"]
        for c in plan["potongan"] + plan.get("sisipan", [])
        if c is not item and c["sumber"] == item["sumber"] and c["masuk"] >= item["keluar"]
    ]
    room = min([clips[item["sumber"]]["durasi"] - item["masuk"], *later])
    # Shortening may not push out a moment the user marked.
    held = [
        m["detik"] - item["masuk"]
        for m in marked
        if m["sumber"] == item["sumber"] and item["masuk"] <= m["detik"] < item["keluar"]
    ]
    least = max(ambang.MIN_SHOT_FRAMES, int(max(held, default=0) / speed * fps) + 1)
    ends = [round(b * fps) - at for b in grid_for(beats, count / fps)]
    fitting = [s for s in ends if least <= s <= int(room / speed * fps)]
    return min(fitting, key=lambda s: abs(s - count)) if fitting else count


def snap(project: Path, plan: dict, clips: dict[str, dict], inserts=True, film=None) -> int:
    """Move montage joins to the nearest beat, taking inserts and graphics along.

    `film` is the whole of which this plan is a part: its cuts need their footage too.
    """
    found = musik.current_map(project, plan)
    if not found["jelas"]:
        return 0
    beats, fps, moved = beat_times(plan, found), plan["fps"], 0
    talking = excerpts(project, plan, clips)
    wanted = momen.wanted(project, brief.load(project))
    marked = [m for n, m in momen.load(project).items() if n in wanted] if wanted else []
    before, last = edl.timeline(plan), len(plan["potongan"]) - 1

    def resize(item: dict, at: int) -> int:
        best = _best_length(film or plan, item, at, clips, marked, beats)
        if best == edl.frame_count(item, fps):
            return 0
        item["keluar"] = round(item["masuk"] + best * edl.speed(item) / fps, 4)
        return 1

    at = 0
    for i, cut in enumerate(plan["potongan"]):
        # The end of a part is a join as well, unless the film ends there.
        ends = i == last and plan.get("penutup", True)
        if not ends and i not in talking and i + 1 not in talking:
            moved += resize(cut, at)
        at += edl.frame_count(cut, fps)
    if montase.wanted(plan):
        montase.retune(plan)
    after, busy = edl.timeline(plan), 0
    riders = sorted(plan.get("sisipan", []), key=lambda s: s["mulai"])
    for item in riders + plan.get("grafis", []):
        old = round(item["mulai"] * fps)
        home = next((n for n, c in enumerate(before) if old < c["awal"] + c["jumlah"]), last)
        start = after[home]["awal"] + min(old - before[home]["awal"], after[home]["jumlah"] - 1)
        if inserts and "sumber" in item and home not in talking:
            marks = np.round(grid_for(beats, edl.frame_count(item, fps) / fps) * fps)
            marks = marks[(marks >= busy) & (marks < at)]
            if len(marks) and start != after[home]["awal"]:
                start = int(marks[np.argmin(np.abs(marks - start))])
            moved += resize(item, start)
            busy = start + edl.frame_count(item, fps)
        item["mulai"] = round(start / fps, 4)
    return moved
