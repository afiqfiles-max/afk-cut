"""Captions that appear word by word, and the SRT that goes with them (F08)."""

from pathlib import Path

from . import ambang, brief

LOOK = {
    "font": "Montserrat SemiBold",
    "warna": "FFFFFF",
    "posisi": ambang.CAPTION_POSITION,
    "ukuran": ambang.CAPTION_SIZE,
    "sorotan": [],
    "warna_sorotan": None,
    "font_sorotan": None,
    "huruf_kecil": False,
}


def captions(words: list[dict], spelling: str, most: int, letters: int) -> list[list[dict]]:
    """Words grouped the way they are spoken: a pause, a full stop or a cut ends a group."""
    spelled = brief.spell([w["kata"] for w in words], spelling)
    groups: list[list[dict]] = []
    for i, (word, text) in enumerate(zip(words, spelled, strict=True)):
        if not text:
            # Swallowed by the spelling of a longer name; keep it on screen until its end.
            if groups:
                groups[-1][-1]["selesai"] = word["selesai"]
            continue
        fresh = not groups or word["mulai"] - words[i - 1]["selesai"] > ambang.CAPTION_GAP
        if not fresh:
            line = groups[-1]
            size = sum(len(w["kata"]) + 1 for w in line) + len(text)
            fresh = len(line) >= most or size > letters or line[-1]["kata"][-1:] in ".?!,"
        if fresh:
            groups.append([])
        groups[-1].append({**word, "kata": text})
    for line, following in zip(groups, groups[1:], strict=False):
        # A lone last word flashes by; it reads better with company from the line before.
        joined = following[0]["mulai"] - line[-1]["selesai"] <= ambang.CAPTION_GAP
        if len(following) == 1 and len(line) > 2 and joined and line[-1]["kata"][-1:] not in ".?!,":
            following.insert(0, line.pop())
    return groups


def spans(groups: list[list[dict]], ends: list[float]) -> list[tuple[float, float]]:
    """When each group is on screen: until the next one or an end, not through a long pause."""
    result = []
    for i, group in enumerate(groups):
        limits = [end for end in ends if end > group[0]["mulai"]]
        limits += [groups[i + 1][0]["mulai"]] if i + 1 < len(groups) else []
        following = min(limits, default=ends[-1])
        result.append((group[0]["mulai"], min(following, group[-1]["selesai"] + 0.4)))
    return result


def _stamp(seconds: float, comma: bool) -> str:
    units = 1000 if comma else 100
    ticks = max(0, round(seconds * units))
    whole, part = divmod(ticks, units)
    hours, rest = divmod(whole, 3600)
    if comma:
        return f"{hours:02d}:{rest // 60:02d}:{rest % 60:02d},{part:03d}"
    return f"{hours}:{rest // 60:02d}:{rest % 60:02d}.{part:02d}"


def srt(words: list[dict], spelling: str, end: float) -> str:
    groups = captions(words, spelling, 99, ambang.SUBTITLE_LETTERS)
    parts = [
        f"{n}\n{_stamp(a, True)} --> {_stamp(b, True)}\n{' '.join(w['kata'] for w in group)}\n"
        for n, (group, (a, b)) in enumerate(zip(groups, spans(groups, [end]), strict=True), 1)
    ]
    return "\n".join(parts)


def _colour(rgb: str) -> str:
    return f"&H00{rgb[4:6]}{rgb[2:4]}{rgb[0:2]}".upper()


def place(look: dict | None, size: list[int]) -> tuple[int, int]:
    """Letter size and the middle of the caption line, in pixels."""
    look = LOOK | (look or {})
    width, height = size
    middle = min(max(look["posisi"], ambang.SAFE_TOP), ambang.SAFE_BOTTOM) * height
    return round(look["ukuran"] * max(height, width * 0.75)), round(middle)


def ass(words: list[dict], look: dict, spelling: str, size: list[int], ends: list[float]) -> str:
    """Each word keeps its place from the start and turns visible when it is spoken."""
    look = LOOK | look
    width, height = size
    letters, y = place(look, size)
    margin = round(ambang.SAFE_SIDE * width)
    accent = {brief.plain(w) for w in look["sorotan"]}
    lines = [
        "[Script Info]",
        "ScriptType: v4.00+",
        f"PlayResX: {width}",
        f"PlayResY: {height}",
        "WrapStyle: 0",
        "ScaledBorderAndShadow: yes",
        "YCbCr Matrix: TV.709",
        "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, OutlineColour, BackColour, Bold, "
        "Alignment, MarginL, MarginR, MarginV, BorderStyle, Outline, Shadow",
        f"Style: Teks,{look['font']},{letters},{_colour(look['warna'])},&H64000000,&H96000000,"
        f"0,5,{margin},{margin},0,1,{letters * 0.03:.1f},{letters * 0.04:.1f}",
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Text",
    ]
    groups = captions(words, spelling, ambang.CAPTION_WORDS, ambang.CAPTION_LETTERS)
    for group, (start, stop) in zip(groups, spans(groups, ends), strict=True):
        text = f"{{\\an5\\pos({width // 2},{y})}}"
        for word in group:
            shown = word["kata"].lower() if look["huruf_kecil"] else word["kata"]
            shown = shown.replace("{", "(").replace("}", ")").replace("\\", "/")
            delay = max(0, round((word["mulai"] - start) * 1000))
            reveal = "\\alpha&H00&"
            if delay:
                reveal = f"\\alpha&HFF&\\t({delay},{delay + 1},\\alpha&H00&)"
            style = "\\r"
            if brief.plain(word["kata"]) in accent:
                if look["warna_sorotan"]:
                    style += f"\\c{_colour(look['warna_sorotan'])}&"
                if look["font_sorotan"]:
                    style += f"\\fn{look['font_sorotan']}"
            text += f"{{{style}{reveal}}}{shown} "
        stamps = f"{_stamp(start, False)},{_stamp(stop, False)}"
        lines.append(f"Dialogue: 0,{stamps},Teks,{text.rstrip()}")
    return "\n".join(lines) + "\n"


def write(target: Path, text: str) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")
