"""`afk momen`: 12-24 numbered photos from which the user picks what must be in the film."""

import base64
import html
import io
import re
from pathlib import Path

import numpy as np
from PIL import Image

from . import ambang, brief, edl, lembar, media
from .alat import Gagal, read_json, write_json

PHOTO = (560, 420)

PAGE = """<!doctype html>
<html lang="id"><meta charset="utf-8"><title>Pilih momen wajib</title>
<style>
body{{margin:0;padding:24px 32px;background:#161616;color:#f2f2f2;
font:18px/1.5 system-ui,sans-serif}}
main{{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:24px 20px}}
figure{{margin:0;position:relative}}
img{{width:100%;height:300px;object-fit:contain;background:#000;display:block}}
b{{position:absolute;left:0;top:0;background:#fff;color:#000;font-size:40px;line-height:1;
padding:8px 14px}}
figcaption{{padding-top:8px;overflow-wrap:anywhere}}
</style>
<h1>Momen mana yang wajib masuk?</h1>
<p>Balas nomornya di chat, misalnya: 3, 7, 12.</p>
<main>
{figures}
</main></html>
"""


def rank(values: list[float]) -> np.ndarray:
    """Place of each value in the group, 0 lowest to 1 highest."""
    order = np.argsort(np.argsort(values, kind="stable"), kind="stable")
    return order / max(len(values) - 1, 1)


def seconds_of(project: Path, clips: dict[str, dict]) -> list[dict]:
    """Every scored second of footage as a possible moment."""
    found = []
    for order, (name, clip) in enumerate(clips.items()):
        score = read_json(project / "edit" / "proxy" / f"{clip['id']}.skor.json")
        sound = score["suara_db"]
        usual = float(np.median(sound)) if sound else 0.0
        for row in score["gambar"]:
            second = row["detik"]
            if second + 0.5 >= clip["durasi"] and second > 0:
                continue
            jump = sound[second] - usual if second < len(sound) else 0.0
            found.append(
                {
                    "sumber": name,
                    "urutan": order,
                    "detik": round(min(second + 0.5, clip["durasi"] / 2 + second / 2), 2),
                    "tajam": row["tajam"],
                    "goyang": row["goyang"],
                    "terang": row["terang"],
                    "lonjakan": jump,
                }
            )
    return found


def rate(found: list[dict]) -> None:
    """Sharp, steady, well lit, and louder than its clip: cheers and laughter sit there."""
    sharp = rank([f["tajam"] for f in found])
    usual = float(np.median([f["tajam"] for f in found]))
    for item, place in zip(found, sharp, strict=True):
        loud = min(max(item["lonjakan"], 0) / ambang.MOMENT_SOUND_JUMP_DB, 1)
        steady = 1 - min(item["goyang"] / ambang.MOMENT_SHAKE, 1)
        lit = 1.0 if 30 <= item["terang"] <= 225 else 0.3
        item["nilai"] = (place + loud + 0.5 * steady) * lit
        item["cacat"] = [
            name
            for name, bad in (
                ("buram", item["tajam"] < ambang.MOMENT_BLUR_SHARE * usual),
                ("goyang", item["goyang"] > ambang.MOMENT_SHAKE),
            )
            if bad
        ]


def choose(found: list[dict]) -> list[dict]:
    """Best second of each clip first, spread over the day, then the best leftovers."""
    by_clip: dict[int, list[dict]] = {}
    for item in sorted(found, key=lambda f: -f["nilai"]):
        by_clip.setdefault(item["urutan"], []).append(item)
    firsts = [by_clip[order][0] for order in sorted(by_clip)]
    if len(firsts) > ambang.MOMENTS_MAX:
        # Clips are in shooting order, so equal stretches cover the whole event.
        stretches = np.array_split(np.arange(len(firsts)), ambang.MOMENTS_MAX)
        return [max((firsts[i] for i in s), key=lambda f: f["nilai"]) for s in stretches]
    picked = list(firsts)
    for item in sorted(found, key=lambda f: -f["nilai"]):
        if len(picked) >= ambang.MOMENTS_MIN:
            break
        apart = (
            p["sumber"] != item["sumber"]
            or abs(p["detik"] - item["detik"]) >= ambang.MOMENT_GAP_SECONDS
            for p in picked
        )
        if all(apart):
            picked.append(item)
    return sorted(picked, key=lambda f: (f["urutan"], f["detik"]))


def photo(project: Path, clip: dict, second: float) -> np.ndarray:
    # The proxy is already upright, constant-rate and Rec.709.
    proxy = project / "edit" / "proxy" / f"{clip['id']}.mp4"
    return media.frame_at(proxy, second, *media.fit(clip["ukuran"], *PHOTO))


def page(chosen: list[dict], photos: list[np.ndarray]) -> str:
    figures = []
    for item, picture in zip(chosen, photos, strict=True):
        packed = io.BytesIO()
        Image.fromarray(picture).save(packed, "JPEG", quality=82)
        data = base64.b64encode(packed.getvalue()).decode()
        label = f"{item['sumber']} · {media.clock(item['detik'])}"
        if item["cacat"]:
            label += f" · {', '.join(item['cacat'])}"
        text = html.escape(label, quote=True)
        figures.append(
            f'<figure><img src="data:image/jpeg;base64,{data}" alt="{text}">'
            f"<b>{item['nomor']}</b><figcaption>{text}</figcaption></figure>"
        )
    return PAGE.format(figures="\n".join(figures))


def load(project: Path) -> dict[int, dict]:
    path = project / "edit" / "momen.json"
    if not path.exists():
        raise Gagal(f'Lembar momen belum dibuat. Jalankan dulu: afk momen "{project}"')
    return {item["nomor"]: item for item in read_json(path)["momen"]}


def wanted(project: Path, answers: dict) -> list[int]:
    """The numbers the user marked, with ranges and 'semua' written out."""
    text = re.sub(r"\(.*?\)", " ", answers.get("Momen wajib", "").lower()).strip(" .-")
    none = text.startswith(("tidak", "bebas", "terserah", "tanpa"))
    if not text or (none and not re.search(r"\d", text)):
        return []
    if text == "semua":
        return sorted(load(project))
    found: set[int] = set()

    def spread(match) -> str:
        first, last = int(match[1]), int(match[2])
        found.update(range(first, last + 1))
        # A backward range stays in the text, so it is refused below.
        return " " if first <= last else " terbalik "

    rest = re.sub(r"(\d+)\s*(?:-|–|sampai|hingga|s/d)\s*(\d+)", spread, text)
    found.update(int(n) for n in re.findall(r"\d+", rest))
    left = re.sub(r"\d+|\b(?:dan|nomor|no|momen)\b|[\s,;.&+]", "", rest)
    if left or not found:
        raise Gagal(
            f"Momen wajib '{answers['Momen wajib']}' di BRIEF.md tidak terbaca. Tulis nomornya "
            "saja, misalnya 3, 7, 12, atau 'tidak ada'. Catatan ditaruh di dalam kurung."
        )
    return sorted(found)


def main(args) -> int:
    project = Path(args.folder).resolve()
    clips = edl.inventory(project)
    if (project / "edit" / "momen.json").exists() and not args.timpa:
        if wanted(project, brief.load(project)):
            raise Gagal(
                "Pengguna sudah menandai nomor dari lembar momen yang ada, "
                "dan nomornya bisa bergeser. "
                "Tambahkan --timpa kalau memang mau membuat lembar baru dan bertanya lagi."
            )
    found = seconds_of(project, clips)
    if not found:
        raise Gagal("Tidak ada gambar yang bisa dijadikan momen di folder ini.")
    rate(found)
    keep = ("nomor", "sumber", "detik", "cacat", "nilai")
    chosen = [item | {"nomor": n} for n, item in enumerate(choose(found), 1)]
    photos = [photo(project, clips[item["sumber"]], item["detik"]) for item in chosen]
    tiles = [
        (p, f"{c['nomor']}  {lembar.short_name(c['sumber'])} {media.clock(c['detik'])}")
        for p, c in zip(photos, chosen, strict=True)
    ]
    lembar.draw_sheets(tiles, project / "edit" / "lembar", "momen")
    write_json(
        project / "edit" / "momen.json",
        {"momen": [{k: item[k] for k in keep} for item in chosen]},
    )
    target = project / "edit" / "momen.html"
    target.write_text(page(chosen, photos), encoding="utf-8")
    print(f"{len(chosen)} momen dari {len({c['sumber'] for c in chosen})} klip: {target}")
    if absent := [name for name in clips if name not in {c["sumber"] for c in chosen}]:
        print(f"Tidak ada di lembar ini, beri tahu pengguna: {', '.join(absent)}")
    if len(chosen) < ambang.MOMENTS_MIN:
        print(f"Footage terlalu pendek untuk {ambang.MOMENTS_MIN} momen yang berbeda.")
    return 0
