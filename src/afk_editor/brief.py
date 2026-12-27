"""BRIEF.md: the user's answers, one `- Kunci: nilai` line each."""

import re
from difflib import SequenceMatcher
from pathlib import Path

from .alat import Gagal

EVERY = {
    "Jenis": "talking head, event, atau motion graphic",
    "Tujuan": "untuk apa video ini dan siapa penontonnya",
    "Platform": "misalnya Reels, TikTok, YouTube",
    "Rasio": "misalnya 9:16",
    "Durasi": "misalnya 45 detik, atau 30-60 detik",
    "Profil gaya": "nama profil, atau tidak ada",
    "Nama dan jabatan": "yang akan tertulis di layar, atau tidak ada",
}
EVENT = {
    "Musik": "path file lagu, cari, atau tanpa musik",
    "Momen wajib": "nomor dari momen.html, misalnya 3, 7, 12",
}
OPTIONAL = {
    "Ejaan nama": "nama yang harus tertulis persis; salah dengar ditulis salah=benar",
    "Kata sudah dicek": "kata=alasan; kata=alasan, bila QC salah dengar dan sumbernya cocok",
    "LUT": "path file .cube untuk footage log",
}
NUMBER_WORDS = "satu dua tiga empat lima enam tujuh delapan sembilan sepuluh".split()
KINDS = ("talking head", "event", "motion graphic")


def path_of(project: Path) -> Path:
    return project / "edit" / "BRIEF.md"


def write_template(project: Path) -> None:
    target = path_of(project)
    if target.exists():
        return
    lines = ["# Brief", "", "Isi setelah titik dua. Butir event boleh kosong untuk jenis lain.", ""]
    lines += [f"- {key}: <!-- {hint} -->" for key, hint in (EVERY | EVENT | OPTIONAL).items()]
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("\n".join(lines) + "\n", encoding="utf-8")


def parse(text: str) -> dict[str, str]:
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    found = re.findall(r"^[-*]\s*([^:\n]+?)\s*:[ \t]*(.*?)[ \t]*$", text, flags=re.M)
    return {key.strip("* "): value.strip("* ") for key, value in found}


def load(project: Path) -> dict[str, str]:
    path = path_of(project)
    if not path.exists():
        raise Gagal(f'{path} belum ada. Jalankan dulu: afk baca "{project}"')
    return parse(path.read_text(encoding="utf-8"))


def blanks(answers: dict[str, str]) -> list[str]:
    needed = list(EVERY) + (list(EVENT) if answers.get("Jenis", "").lower() == "event" else [])
    return [key for key in needed if not answers.get(key)]


def require(project: Path) -> dict[str, str]:
    """The complete brief, or a stop that names what is still blank (AC-07)."""
    answers = load(project)
    empty = blanks(answers)
    if empty:
        raise Gagal(f"BRIEF.md belum lengkap. Isi dulu: {', '.join(empty)}.")
    if answers["Jenis"].lower() not in KINDS:
        raise Gagal(f"Jenis '{answers['Jenis']}' tidak dikenal. Pilih: {', '.join(KINDS)}.")
    return answers


def seconds(text: str) -> tuple[float, float] | None:
    """'45 detik', '30-60 detik', '1 menit' or '1:30' as a (shortest, longest) pair."""
    # A ratio may stand in the same line, and it looks like a clock.
    plain_text = re.sub(r"\(.*?\)|\b(?:9:16|16:9)\b", " ", text.lower())
    for number, word in enumerate(NUMBER_WORDS, 1):
        plain_text = re.sub(rf"\b{word}\b", str(number), plain_text)
    plain_text = re.sub(r"\bsetengah\b", "0.5", plain_text).replace("semenit", "1 menit")
    sides, unit = [], 1
    # Read from the right, because "1-2 menit" names its unit only once.
    for side in reversed(re.split(r"\s*(?:-|–|—|sampai|hingga|s/d)\s*", plain_text)):
        if clock := re.search(r"(\d+):(\d\d)", side):
            sides.append(int(clock[1]) * 60 + int(clock[2]))
            continue
        parts = re.findall(r"(\d+(?:[.,]\d+)?)\s*(jam|menit|mnt|m\b|detik|dtk|d\b|s\b)?", side)
        if not parts:
            continue
        total = 0.0
        for number, name in reversed(parts):
            if name:
                unit = 3600 if name == "jam" else 60 if name.startswith("m") else 1
            total += float(number.replace(",", ".")) * unit
        sides.append(total)
    return (min(sides), max(sides)) if sides else None


def plain(word: str) -> str:
    return re.sub(r"[^\w]+", "", word.lower())


def silent(answers: dict[str, str]) -> bool:
    return answers.get("Musik", "").lower().startswith("tanpa")


def _heard_as(window: list[str], target: str, loose: bool, opens: bool) -> bool:
    """Whether these words are the name, allowing a mishearing only where it is safe."""
    joined = "".join(plain(w) for w in window)
    if joined == target:
        return True
    if not loose or len(target) < 5:
        return False
    # "ramah" is not Rahma: a lone word counts only when written as a name mid-sentence.
    if len(window) == 1 and (opens or not window[0][:1].isupper()):
        return False
    likeness = SequenceMatcher(None, joined, target).ratio()
    # Written in lower case it was heard as plain words, so it has to be nearly the name.
    return likeness >= (0.8 if all(word[:1].isupper() for word in window) else 0.9)


def spell(words: list[str], rule: str) -> list[str]:
    """Words with every known name written the way the brief spells it (AC-24)."""
    fixed = list(words)
    for item in filter(None, (part.strip() for part in re.split(r"[;,]", rule or ""))):
        heard, _, name = item.rpartition("=")
        right = name.split()
        said = (heard or name).split()
        target = "".join(plain(w) for w in said)
        at = 0
        while at < len(fixed):
            opens = at == 0 or fixed[at - 1][-1:] in tuple(".?!")
            # A name is often split or joined when heard, so neighbouring sizes count too.
            for size in (len(said), len(said) + 1, len(said) - 1):
                window = fixed[at : at + size]
                if size < 1 or len(window) < size:
                    continue
                loose = not heard and size == len(said)
                if _heard_as(window, target, loose, opens):
                    break
            else:
                at += 1
                continue
            tail = re.search(r"[^\w]*$", window[-1])[0]
            # Timing belongs to each spoken word, so the count of slots never changes.
            slots = right[: size - 1] + [" ".join(right[size - 1 :])]
            slots += [""] * (size - len(slots))
            last = max(i for i, slot in enumerate(slots) if slot)
            slots[last] += tail
            fixed[at : at + size] = slots
            at += size
    return fixed


def size_for(ratio: str) -> list[int]:
    found = re.search(r"(\d+)\s*[:x/]\s*(\d+)", ratio)
    if not found:
        raise Gagal(f"Rasio '{ratio}' di BRIEF.md tidak terbaca. Tulis misalnya 9:16.")
    wide, tall = int(found[1]), int(found[2])
    short = 1080
    size = [short * wide / tall, short] if wide >= tall else [short, short * tall / wide]
    return [round(v / 2) * 2 for v in size]
