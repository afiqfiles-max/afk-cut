"""`afk serah`: hand over a video that passed QC, and keep its version."""

import re
import shutil
from pathlib import Path

from . import aset, brief, edl, media, momen, montase, musik, render, versi
from .alat import Gagal, read_json


def thrown_away(plan: dict) -> str:
    """dibuang.md, one row per discarded stretch of speech (AC-14)."""
    items = plan.get("dibuang", [])
    lines = [f"# Bagian yang dibuang ({len(items)})", ""]
    if not items:
        return "\n".join([*lines, "Tidak ada ucapan yang dibuang selain jeda.", ""])
    lines += ["| Klip | Waktu | Ucapan | Alasan |", "|---|---|---|---|"]
    for item in items:
        said = str(item.get("ucapan") or "(gambar saja)").replace("|", "/")
        when = f"{media.clock(item['masuk'])}-{media.clock(item['keluar'])}"
        lines.append(f"| {item['sumber']} | {when} | {said} | {item['alasan']} |")
    return "\n".join(lines) + "\n"


def next_version(edit: Path) -> int:
    found = [int(m[1]) for p in edit.glob("final-v*.mp4") if (m := re.search(r"v(\d+)$", p.stem))]
    return max(found, default=0) + 1


def changed_sources(project: Path, plan: dict, clips: dict) -> list[str]:
    names = montase.sources(plan) | {c["sumber"] for c in plan.get("sisipan", [])}
    return [n for n in sorted(names) if media.sha256(project / n) != clips[n]["sha256"]]


def remarks(project: Path, plan: dict) -> list[str]:
    """What the user has to hear along with the file."""
    lines = []
    if any(part["jenis"] == "event" for part in edl.parts(plan)):
        if not plan.get("musik"):
            lines.append("Musik belum ada, video ini memakai suara asli.")
        for number in momen.wanted(project, brief.load(project)):
            if faults := momen.load(project)[number]["cacat"]:
                lines.append(f"Momen wajib {number} {' dan '.join(faults)}, jadi dibuat pendek.")
    critic = project / "edit" / "kritik.md"
    if (
        not critic.exists()
        or critic.stat().st_mtime < (project / "edit/render.json").stat().st_mtime
    ):
        lines.append("Versi ini belum dinilai pengkritik (edit/kritik.md belum ada atau lama).")
    elif re.search(r"putusan\W+belum", critic.read_text(encoding="utf-8"), re.IGNORECASE):
        lines.append(
            "Putusan pengkritik: belum layak tayang. Sampaikan itu dan cacat yang tersisa "
            "dari edit/kritik.md."
        )
    if credit := musik.credit_of(project, plan):
        lines.append(credit)
    if credit := aset.to_mention(project):
        lines.append("Sebut pembuat gambar ini di caption, karena lisensinya CC BY:")
        lines += credit
    return lines


def main(args) -> int:
    project = Path(args.folder).resolve()
    edit = project / "edit"
    if not (edit / "qc.json").exists():
        raise Gagal(f'QC belum dijalankan. Jalankan dulu: afk qc "{project}"')
    report = read_json(edit / "qc.json")
    if not report["lolos"]:
        raise Gagal(f"QC terakhir gagal ({len(report['temuan'])} temuan). Benahi, lalu render.")
    result = edit / "hasil.mp4"
    code = media.sha256(result) if result.exists() else None
    made = read_json(edit / "render.json")
    if code != report["sha256"] or made["rencana"] != render.plan_code(project):
        raise Gagal("Rencana atau hasil berubah sejak QC. Jalankan lagi afk render, lalu afk qc.")
    plan = edl.load(project)
    clips = edl.inventory(project, plan)
    if changed := changed_sources(project, plan, clips):
        raise Gagal(f"File asli berubah sejak dibaca: {', '.join(changed)}. Jangan ditimpa.")
    if musik.uncredited(project, plan):
        raise Gagal("Lagu unduhan ini belum ada di KREDIT.md. Ambil ulang: afk musik ambil.")
    if bare := aset.uncredited(project):
        raise Gagal(
            f"Gambar ini belum ada di edit/KREDIT.md: {', '.join(bare)}. Tulis "
            "'- nama file: sumber dan lisensinya', atau ambil lewat afk aset ambil."
        )
    number = next_version(edit)
    (edit / "dibuang.md").write_text(thrown_away(plan), encoding="utf-8")
    versi.save(edit, f"v{number}")
    shutil.copy2(edit / "hasil.srt", edit / f"final-v{number}.srt")
    # Last, so a final file only ever exists together with everything around it.
    shutil.copy2(result, edit / f"final-v{number}.mp4")
    print(f"Jadi: {edit / f'final-v{number}.mp4'}")
    print(f"Dibuang: {len(plan.get('dibuang', []))} bagian, daftarnya di {edit / 'dibuang.md'}")
    for line in remarks(project, plan):
        print(line)
    return 0
