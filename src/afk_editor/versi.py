"""`afk versi`: list, compare and bring back earlier versions."""

import json
import re
import shutil
from pathlib import Path

from . import brief, edl, grafis
from .alat import Gagal, read_json
from .media import clock, sha256

FILES = ("edl.json", "BRIEF.md", "FAKTA.md", "KREDIT.md", "dibuang.md", "render.json", "kritik.md")
UNSERVED = "sebelum-balik"
SCENE_FILES = ("index.html", "gerak.js")
RESTORED = ("edl.json", "BRIEF.md", "FAKTA.md")


def kept(edit: Path) -> dict[int, Path]:
    found = {}
    for path in (edit / "versi").glob("v*"):
        if number := re.fullmatch(r"v(\d+)", path.name):
            found[int(number[1])] = path
    return dict(sorted(found.items()))


def save(edit: Path, name: str) -> None:
    """Everything needed to rebuild this version later."""
    target = edit / "versi" / name
    target.mkdir(parents=True, exist_ok=True)
    for name in FILES:
        if (edit / name).exists():
            shutil.copy2(edit / name, target / name)
    copy_pages(edit, target)


def copy_pages(source: Path, target: Path) -> None:
    """Graphics and the scene page, without the pictures that can be drawn again."""
    for page in (source / "grafis").glob("*/index.html"):
        shutil.copytree(page.parent, target / "grafis" / page.parent.name, dirs_exist_ok=True)
    for scene in scenes(source):
        goal = target / scene.name
        goal.mkdir(parents=True, exist_ok=True)
        for name in SCENE_FILES:
            shutil.copy2(scene / name, goal / name)
        shutil.copytree(scene / "assets", goal / "assets", dirs_exist_ok=True)


def scenes(edit: Path) -> list[Path]:
    """The page folders: `adegan`, or `adegan-2` for part 2 of a film with several looks."""
    return [page.parent for page in sorted(edit.glob("adegan*/index.html"))]


def folder_of(edit: Path, wanted: str) -> Path:
    known = {path.name: path for path in kept(edit).values()}
    known |= {path.name: path for path in sorted((edit / "versi").glob(f"{UNSERVED}-*"))}
    name = f"v{wanted}" if wanted.isdecimal() else wanted
    if name not in known:
        raise Gagal(f"Versi {wanted} tidak ada. Yang tersimpan: {', '.join(known) or 'belum ada'}.")
    return known[name]


def changes(old: dict, new: dict) -> list[str]:
    """What differs between two cut lists, one line per cut."""
    lines, sides = [], (old, new)
    # Other parts are reported as such, and every cut after them would seem to have moved.
    listed = [[_settings(b) for b in p.get("bagian", [])] for p in sides]
    same_parts = bool(listed[0]) and listed[0] == listed[1]
    for key in ("potongan", "sisipan"):
        before, after = (p.get(key, []) for p in (old, new))
        name = "Potongan" if key == "potongan" else "Sisipan"
        pairs: dict[int, int] = {}
        # Ids shift when a cut is added, so footage is compared first and ids last.
        for same in (("sumber", "masuk"), ("sumber", "keluar"), ("sumber", "id")):
            for n, cut in enumerate(after):
                for m, was in enumerate(before):
                    if n in pairs or m in pairs.values():
                        continue
                    if all(k in cut and cut[k] == was.get(k) for k in same):
                        pairs[n] = m
        homes = [
            [n for n, b in enumerate(p.get("bagian", [])) for _ in b.get(key, [])] for p in sides
        ]
        order = [pairs[n] for n in sorted(pairs)]
        if order != sorted(order):
            lines.append(f"Urutan {name.lower()} berubah.")
        for n, cut in enumerate(after):
            if n not in pairs:
                lines.append(f"{name} baru: {cut['sumber']} {clock(cut['masuk'])}")
                continue
            match = before[pairs[n]]
            keys = {k for k in {*match, *cut} - {"id"} if match.get(k) != cut.get(k)}
            if same_parts and homes[0][pairs[n]] != homes[1][n]:
                lines.append(
                    f"{name} {cut['sumber']} {clock(cut['masuk'])}: pindah dari bagian "
                    f"{homes[0][pairs[n]] + 1} ke bagian {homes[1][n] + 1}"
                )
            if keys:
                parts = [f"{k} {match.get(k)} -> {cut.get(k)}" for k in sorted(keys)]
                lines.append(f"{name} {cut['sumber']} {clock(cut['masuk'])}: {', '.join(parts)}")
        for m, cut in enumerate(before):
            if m not in pairs.values():
                lines.append(f"{name} dihapus: {cut['sumber']} {clock(cut['masuk'])}")
    if old.get("dibuang", []) != new.get("dibuang", []):
        sizes = [len(p.get("dibuang", [])) for p in (old, new)]
        lines.append(f"Daftar dibuang berubah: {sizes[0]} -> {sizes[1]} bagian")
    for n in range(max(map(len, listed))):
        both = [json.dumps(b[n]) if n < len(b) else "tidak ada" for b in listed]
        if both[0] != both[1]:
            lines.append(f"Bagian {n + 1}: {both[0]} -> {both[1]}")
    for key in sorted({*old, *new} - {"potongan", "sisipan", "dibuang", "bagian"}):
        if old.get(key) != new.get(key):
            lines.append(f"{key}: {json.dumps(old.get(key))} -> {json.dumps(new.get(key))}")
    return lines


def _settings(part: dict) -> dict:
    """What a part says besides its cuts, which are compared on their own."""
    return {k: v for k, v in part.items() if k not in ("potongan", "sisipan")}


def around(edit: Path, saved: Path) -> list[str]:
    """Differences outside the cut list: answers, facts and graphics."""
    lines = []
    for name in RESTORED[1:]:
        texts = [p.read_text("utf-8") if p.exists() else "" for p in (saved / name, edit / name)]
        if texts[0] != texts[1]:
            lines.append(f"{name} berubah")
    pages = {p.parent.name for f in (saved, edit) for p in (f / "grafis").glob("*/index.html")}
    for name in sorted(pages):
        both = [f / "grafis" / name / "index.html" for f in (saved, edit)]
        codes = [grafis.code_of(p) if p.exists() else None for p in both]
        if codes[0] != codes[1]:
            lines.append(f"Grafis {name} berubah")
    if scene_code(saved) != scene_code(edit):
        lines.append("Halaman adegan berubah")
    return lines


def scene_code(edit: Path) -> str | None:
    pages = [scene / "index.html" for scene in scenes(edit)]
    codes = [p.parent.name + grafis.code_of(p) + sha256(p.with_name("gerak.js")) for p in pages]
    return "".join(codes) or None


def compare(edit: Path, saved: Path) -> list[str]:
    plans = [edl.flat(read_json(f / "edl.json")) for f in (saved, edit)]
    return changes(*plans) + around(edit, saved)


def keep_unserved(project: Path, edit: Path) -> str | None:
    """Put work that was never handed over aside, also when it is too broken to compare."""
    if not edl.edl_path(project).exists():
        return None
    try:
        edl.load(project)
    except Gagal:
        changed = True
    else:
        known = [*kept(edit).values(), *(edit / "versi").glob(f"{UNSERVED}-*")]
        changed = all(compare(edit, path) for path in known)
    if not changed:
        return None
    number = 1
    while (edit / "versi" / f"{UNSERVED}-{number}").exists():
        number += 1
    save(edit, f"{UNSERVED}-{number}")
    return f"{UNSERVED}-{number}"


def bring_back(edit: Path, source: Path) -> None:
    for name in RESTORED:
        if (source / name).exists():
            shutil.copy2(source / name, edit / name)
    for scene in scenes(edit):
        # Kept with its own version, and a part of this one would pick it up.
        if not (source / scene.name).exists():
            shutil.rmtree(scene)
    copy_pages(source, edit)


def main(args) -> int:
    project = Path(args.folder).resolve()
    edit = project / "edit"
    if args.balik:
        source = folder_of(edit, args.balik)
        if backup := keep_unserved(project, edit):
            print(f"Rencana yang belum diserahkan disimpan. Ambil lagi dengan: --balik {backup}")
        bring_back(edit, source)
        print(f"Rencana {source.name} dipakai lagi. Render, qc, dan serah untuk versi barunya.")
        if grafis.names_in(project):
            print(f'Render grafisnya lebih dulu: afk grafis render "{project}"')
        return 0
    versions = kept(edit)
    if not versions:
        raise Gagal('Belum ada versi yang diserahkan. Selesaikan dulu dengan "afk serah".')
    for number, path in versions.items():
        plan = edl.flat(read_json(path / "edl.json"))
        purpose = brief.parse((path / "BRIEF.md").read_text(encoding="utf-8")).get("Tujuan", "")
        print(
            f"v{number}: {len(plan['potongan'])} potongan, {edl.length(plan):.1f} detik. {purpose}"
        )
    last = max(versions)
    if edl.edl_path(project).exists():
        # Says what is wrong with a plan that is too broken to compare.
        edl.load(project)
        found = compare(edit, versions[last])
        print(f"Beda rencana sekarang dengan v{last}: {len(found)}")
        for line in found:
            print(f"- {line}")
    return 0
