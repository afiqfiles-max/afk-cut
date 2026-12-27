"""The six looks without footage: a voice over leads, and the page draws everything (AC-44..46)."""

import json
import re
import shutil
from pathlib import Path

import numpy as np
from PIL import Image

from . import ambang, edl, grafis, subtitle

TOOLS = Path(__file__).parent / "panggung_alat"
SIZE = [1080, 1920]
# Name of a drawn texture, its seed, and whether it darkens or lights what it lies on
TEXTURES = {"kertas": (3, 0), "debu": (5, 255)}
TEXTURE_SIDE = 900
# One plain part of each look, for the first draft of a page: {a} and {b} are its seconds.
PARTS = {
    "kolase": 'tx(lembar("kertas", {a}, {b}), {text}, {{ x: 84, y: 700, w: 912, size: 150 }});',
    "gelap": 'kt(malam("hitam", {a}, {b}), {text}, {{ x: 84, y: 760, w: 912, size: 130 }});',
    "aplikasi": 'latar("putih", {a}, {b});\ntulis({text}, {{ y: 760, size: 120, b: {b} }});',
    "huruf": 'tx(dunia4("krem", {a}, {b}), {text}, {{ x: 60, y: 700, w: 960, size: 170 }});',
    "brand": 'tx(hal("hal", {a}, {b}, ""), {text}, {{ x: 60, y: 700, w: 960, size: 140 }});',
    "infografis": "tx(isi({n}), {text}, {{ x: 60, y: 700, w: 960, size: 200, besar: 1 }});",
}


def wanted(plan: dict) -> bool:
    return plan.get("adegan") in edl.MOTION


def voice_only(plan: dict, clips: dict) -> bool:
    return any(clips[c["sumber"]].get("narasi") for c in plan["potongan"])


def mismatch(plan: dict, clips: dict) -> list[str]:
    """A look and a film that cannot go together."""
    known = [c for c in plan["potongan"] if c.get("sumber") in clips]
    if wanted(plan) and plan["ukuran"] != SIZE:
        return [f"Gaya {plan['adegan']} hanya dibuat untuk 9:16 (1080x1920). Ganti rasionya."]
    if plan.get("adegan") and not wanted(plan) and voice_only({"potongan": known}, clips):
        looks = ", ".join(edl.MOTION)
        return [f"Gaya {plan['adegan']} butuh gambar orang. Untuk rekaman suara pilih {looks}."]
    return []


def texture(path: Path, seed: int, shade: int) -> None:
    """Tileable grain of several sizes, drawn here so no page depends on a download."""
    side = TEXTURE_SIDE
    waves = np.fft.fftfreq(side) * side
    far = np.hypot(waves[:, None], waves[None]) + 1
    noise = np.random.default_rng(seed).standard_normal((side, side))
    noise = np.fft.ifft2(np.fft.fft2(noise) * far**-0.55).real
    noise = (noise - noise.min()) / np.ptp(noise)
    picture = np.full((side, side, 4), shade, np.uint8)
    picture[..., 3] = np.clip((noise - 0.5) * 2.2 + 0.5, 0, 1) * 120
    path.parent.mkdir(exist_ok=True)
    Image.fromarray(picture).save(path)


def furnish(assets: Path, style: str) -> None:
    for name in ("panggung.js", "panggung.css"):
        shutil.copy2(TOOLS / name, assets / name)
    shutil.copy2(TOOLS / "gaya" / f"{style}.js", assets / "gaya.js")
    shutil.copytree(TOOLS / "huruf", assets / "huruf", dirs_exist_ok=True)
    (assets / "foto").mkdir(exist_ok=True)
    look = (TOOLS / "gaya" / f"{style}.css").read_text(encoding="utf-8")
    for name in sorted(set(re.findall(r"tekstur/(\w+)\.png", look))):
        texture(assets / "tekstur" / f"{name}.png", *TEXTURES[name])


def starter(words: list[list], style: str) -> str:
    """A first page with every spoken word on time, in the look's own type and scene change."""
    known = [{"kata": w, "mulai": a, "selesai": b} for w, a, b in words]
    groups = subtitle.captions(known, "", ambang.SCENE_WORDS, ambang.SCENE_LETTERS)
    if not groups:
        # Nobody speaks in this part, so the page is written from nothing.
        return f"// Gaya {style}. Contoh: {(TOOLS / 'contoh' / f'{style}.js').as_posix()}\n"
    begins = [0.0] + [max(0.0, g[0]["mulai"] - 0.1) for g in groups[1:]]
    ends = [f"{t:.2f}" for t in begins[1:]] + ["END"]
    lines = [f"// Gaya {style}. Contoh: {(TOOLS / 'contoh' / f'{style}.js').as_posix()}"]
    if style == "infografis":
        lines.append(f'papan("", [{", ".join(f"{t:.2f}" for t in begins)}, END]);')
    for n, (group, a, b) in enumerate(zip(groups, begins, ends, strict=True)):
        text = json.dumps(" ".join(w["kata"] for w in group), ensure_ascii=False)
        lines.append(PARTS[style].format(n=n, a=f"{a:.2f}", b=b, text=text))
    return "\n".join(lines) + "\n"


def layout(seen: dict) -> list[str]:
    """Resting text that leaves the frame or lies on other text (AC-46).

    Things may cover letters here, because a bottle slammed onto a word is the look itself.
    """
    wide, tall = seen["ukuran"]
    blocks = {b["nomor"]: b for b in seen["blok"]}
    by_time: dict[float, list[dict]] = {}
    for item in grafis.held(seen):
        if not blocks[item["nomor"]]["tumpang"]:
            by_time.setdefault(item["detik"], []).append(item)
    streaks: dict[tuple, int] = {}
    wrong: dict[tuple, str] = {}
    for at, items in by_time.items():
        now = {}
        for n, item in enumerate(items):
            left, up, right, down = item["kotak"]
            giant = max(b[3] - b[1] for b in item["baris"]) >= ambang.GIANT_LETTERS * tall
            edge = -ambang.GIANT_SPARE if giant else ambang.FRAME_EDGE
            side, top = edge * wide, edge * tall
            name = f"'{item['teks'][:40]}'"
            if left < side or up < top or right > wide - side or down > tall - top:
                now["tepi", item["nomor"]] = f"{name} di {at:.1f} terlalu dekat atau keluar tepi."
            for other in items[n + 1 :]:
                # Text half under a passing page still lies in the page below.
                whole = min(item["tampak"], other["tampak"]) >= ambang.AUDIT_SHOWN
                if whole and grafis.touching(item, other):
                    pair = tuple(sorted((item["nomor"], other["nomor"])))
                    text = f"{name} menimpa '{other['teks'][:40]}' di {at:.1f}."
                    now[("timpa", *pair)] = text
        streaks = {key: streaks.get(key, 0) + 1 for key in now}
        for key, text in now.items():
            if streaks[key] >= ambang.AUDIT_FAULT_SAMPLES:
                wrong.setdefault(key, text)
    return list(wrong.values())


def faults(seen: dict) -> list[str]:
    return layout(seen) + grafis.page_faults(seen)


def blank(folder: Path, count: int) -> list[str]:
    """The recorder wants a film picture behind every frame; here there is nothing to see."""
    target = folder / "film" / "kosong.jpg"
    target.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (2, 2)).save(target)
    return ["kosong"] * count
