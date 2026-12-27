"""First cut list for a talking head: repeats, fillers and pauses out, order untouched."""

from difflib import SequenceMatcher
from pathlib import Path

from . import ambang, brief, edl
from .alat import Gagal, home
from .media import clock

FILLERS = ("eee", "ee", "eh", "emm", "em", "ehm", "hmm", "hm", "mmm", "umm", "um", "uh", "aaa")
FILLER_HEAD = (
    "# Satu kata per baris. Kata di sini dibuang otomatis dari draf talking head.\n"
    "# Jangan isi kata yang bisa bermakna, seperti kayak, gitu, atau anu.\n"
)


def filler_words() -> set[str]:
    path = home() / "kata-pengisi.txt"
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(FILLER_HEAD + "\n".join(FILLERS) + "\n", encoding="utf-8")
    lines = path.read_text(encoding="utf-8").splitlines()
    return {brief.plain(line) for line in lines if line.strip() and not line.startswith("#")}


def phrases(words: list[dict]) -> list[list[int]]:
    """Word numbers grouped by pause or by the end of a sentence."""
    groups: list[list[int]] = []
    for i, word in enumerate(words):
        fresh = not groups or word["mulai"] - words[i - 1]["selesai"] > ambang.PHRASE_GAP
        if fresh or words[i - 1]["kata"][-1:] in ".?!":
            groups.append([])
        groups[-1].append(i)
    return groups


def _same_start(short: list[str], long: list[str], finished: bool) -> bool:
    """True when both open alike, so the earlier one is another try at the same sentence."""
    size = min(len(short), len(long))
    if size < ambang.RETAKE_MIN_WORDS:
        return False
    # "Pakai lampu. Pakai jendela." is a list: finished sentences with different endings.
    if finished and SequenceMatcher(None, short[-1], long[-1]).ratio() < ambang.WORD_LIKENESS:
        return False
    return SequenceMatcher(None, short[:size], long[:size]).ratio() >= ambang.RETAKE_LIKENESS


def retakes(words: list[dict]) -> dict[int, int]:
    """Dropped word number -> first word of the take that replaces it (AC-11)."""
    groups = phrases(words)
    texts = [[brief.plain(words[i]["kata"]) for i in group] for group in groups]
    dropped: dict[int, int] = {}
    done: set[int] = set()
    for first in range(len(groups)):
        if first in done:
            continue
        family = [first]
        for later in range(first + 1, len(groups)):
            if later - family[-1] > ambang.RETAKE_REACH:
                break
            finished = words[groups[family[-1]][-1]]["kata"][-1:] in ".?!"
            if _same_start(texts[family[-1]], texts[later], finished):
                family.append(later)
        if len(family) == 1:
            continue
        done |= set(family)
        longest = max(len(texts[g]) for g in family)
        whole = [g for g in family if len(texts[g]) >= ambang.RETAKE_WHOLE * longest]
        keep = whole[-1]
        # Anything said between two tries belongs to the abandoned one.
        for group in range(family[0], keep):
            dropped |= dict.fromkeys(groups[group], groups[keep][0])
        for group in family:
            if group > keep:
                dropped |= dict.fromkeys(groups[group], groups[keep][0])
    return dropped


def alike(one: list[str], two: list[str]) -> bool:
    """The same words; a longer stretch may differ by a word the model heard differently."""
    if len(one) != len(two) or one[0] != two[0]:
        return False
    if one == two or len(one) < 6:
        return one == two
    return SequenceMatcher(None, one, two).ratio() >= ambang.STUTTER_LIKENESS


def stutters(words: list[dict], skip: set[int]) -> dict[int, int]:
    """Words or whole sentences said twice in a row without a breath between them.

    One repeated word may be reduplication, so it stays.
    """
    left = [i for i in range(len(words)) if i not in skip]
    text = [brief.plain(words[i]["kata"]) for i in left]
    dropped: dict[int, int] = {}
    at = 0
    while at < len(left):
        for size in range(ambang.STUTTER_MAX_WORDS, 1, -1):
            if alike(text[at : at + size], text[at + size : at + 2 * size]):
                dropped |= dict.fromkeys(left[at : at + size], left[at + size])
                at += size - 1
                break
        at += 1
    return dropped


def _reason(why: dict[int, str], words: list[dict]) -> list[dict]:
    """Dropped words joined into runs that share one reason."""
    runs: list[dict] = []
    for i in sorted(why):
        if runs and runs[-1]["akhir"] == i - 1 and runs[-1]["alasan"] == why[i]:
            runs[-1]["akhir"] = i
        else:
            runs.append({"awal": i, "akhir": i, "alasan": why[i]})
    return [
        {
            "masuk": words[r["awal"]]["mulai"],
            "keluar": words[r["akhir"]]["selesai"],
            "ucapan": " ".join(w["kata"] for w in words[r["awal"] : r["akhir"] + 1]),
            "alasan": r["alasan"],
        }
        for r in runs
    ]


def cut_clip(name: str, words: list[dict], sounds: list[dict], duration: float, scripted=False):
    """Cuts and discards of one clip."""
    # A voice over is read from a script, so its "eh" was written on purpose.
    fillers = set() if scripted else filler_words()
    why = {i: "kata pengisi" for i, w in enumerate(words) if brief.plain(w["kata"]) in fillers}
    again = retakes(words)
    again |= stutters(words, set(why) | set(again))
    why |= {i: f"diulang, dipakai take di {clock(words[t]['mulai'])}" for i, t in again.items()}
    kept = [i for i in range(len(words)) if i not in why]
    groups: list[list[int]] = []
    for i in kept:
        close = groups and groups[-1][-1] == i - 1
        gap = (words[i - 1]["selesai"], words[i]["mulai"])
        if close and gap[1] - gap[0] <= ambang.PAUSE_MAX:
            groups[-1].append(i)
        else:
            groups.append([i])
    cuts = []
    for group in groups:
        first, last = group[0], group[-1]
        floor = words[first - 1]["selesai"] if first else 0.0
        ceiling = words[last + 1]["mulai"] if last + 1 < len(words) else duration
        start = max(words[first]["mulai"] - ambang.ROOM_BEFORE, floor, 0)
        end = min(words[last]["selesai"] + ambang.ROOM_AFTER, ceiling, duration)
        said = " ".join(words[i]["kata"] for i in group[:6])
        cuts.append(
            {
                "sumber": name,
                "masuk": round(start, 3),
                "keluar": round(end, 3),
                "peran": "isi",
                "alasan": f"ucapan: {said}{'...' if len(group) > 6 else ''}",
                "suara": "asli",
                "efek": [],
            }
        )
    thrown = _reason(why, words) + [
        {
            "masuk": sound["mulai"],
            "keluar": sound["selesai"],
            "ucapan": "(bunyi tanpa kata)",
            "alasan": "bunyi pengisi, bukan kata",
        }
        for sound in sounds
        if not any(c["masuk"] < sound["selesai"] and sound["mulai"] < c["keluar"] for c in cuts)
    ]
    thrown.sort(key=lambda item: item["masuk"])
    return cuts, [{"sumber": name, **item} for item in thrown]


def build(project: Path, size: list[int], kind="talking head") -> dict:
    clips = edl.inventory(project)
    cuts, thrown = [], []
    # Beside a narration, footage can only be an insert; its own speech is not the script.
    told = {name: clip for name, clip in clips.items() if clip.get("narasi")}
    for name, clip in (told or clips).items():
        heard = edl.transcript(project, clip)
        words = [w for part in heard["bagian"] for w in part["kata"]]
        if words:
            voice = bool(clip.get("narasi"))
            made = cut_clip(name, words, heard["bunyi_tanpa_kata"], clip["durasi"], voice)
            if voice:
                # A voice recording often stops on its last word, and the picture may not.
                last = max(w["selesai"] for w in words)
                later = [s["mulai"] for s in heard["bunyi_tanpa_kata"] if s["mulai"] >= last]
                ends = min([last + ambang.VOICE_TAIL, clip["durasi"], *later])
                made[0][-1]["keluar"] = round(max(made[0][-1]["keluar"], ends), 3)
            cuts += made[0]
            thrown += made[1]
    if not cuts:
        raise Gagal("Tidak ada ucapan di sini, jadi draf tidak bisa dibuat.")
    return {
        "jenis": kind,
        "fps": ambang.OUTPUT_FPS,
        "ukuran": size,
        "potongan": [{"id": n, **cut} for n, cut in enumerate(cuts, 1)],
        "dibuang": thrown,
    }
