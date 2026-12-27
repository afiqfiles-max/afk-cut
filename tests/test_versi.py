from datetime import date

import pytest
from proyek import make, say

from afk_editor import cli, edl, gaya, qc, serah, versi
from afk_editor.alat import read_json, write_json


@pytest.fixture
def served(tmp_path, monkeypatch):
    words = [*say("satu dua tiga empat", 0.5), *say("lima enam tujuh", 3), *say("delapan", 5)]
    project = make(tmp_path / "p", {"A.mp4": (words, 6.0)})
    assert cli.main(["periksa", str(project), "--draf"]) == 0
    serve(project, monkeypatch)
    return project


def serve(project, monkeypatch):
    assert cli.main(["render", str(project)]) == 0
    words = read_json(project / "edit" / "render.json")["kata"]
    heard = {"bagian": [{"kata": words}], "bunyi_tanpa_kata": []}
    monkeypatch.setattr(qc.transkrip, "transcribe", lambda *a, **k: heard)
    assert cli.main(["qc", str(project)]) == 0
    assert cli.main(["serah", str(project)]) == 0


def test_ac_30_revisi_satu_potongan(served, monkeypatch, capsys):
    edit = served / "edit"
    first = (edit / "final-v1.mp4").read_bytes()
    before = read_json(edit / "render.json")["potongan"]
    plan = edl.load(served)
    plan["potongan"][1]["keluar"] = round(plan["potongan"][1]["keluar"] + 0.12, 3)
    write_json(edl.edl_path(served), plan)
    made = {p.name: p.stat().st_mtime_ns for p in (edit / "bagian").glob("*.mp4")}
    serve(served, monkeypatch)
    assert (edit / "final-v2.mp4").exists() and (edit / "final-v1.mp4").read_bytes() == first
    after = read_json(edit / "render.json")["potongan"]
    assert [a == b for a, b in zip(before, after, strict=True)] == [True, False, True]
    assert all((edit / "bagian" / n).stat().st_mtime_ns == t for n, t in made.items())
    old, new = (read_json(edit / "versi" / v / "edl.json") for v in ("v1", "v2"))
    found = versi.changes(old, new)
    assert len(found) == 1 and "keluar" in found[0]
    assert cli.main(["versi", str(served), "--balik", "1"]) == 0
    assert edl.load(served) == old
    serve(served, monkeypatch)
    assert (edit / "final-v3.mp4").exists()
    capsys.readouterr()
    assert cli.main(["versi", str(served)]) == 0
    assert "v3: 3 potongan" in capsys.readouterr().out
    assert cli.main(["versi", str(served), "--balik", "9"]) == 1


def test_ac_30_beda_rencana_terbaca(served):
    old = edl.load(served)
    first, second, third = old["potongan"]
    more = [first, {**first, "masuk": 5.5, "id": 2}, {**second, "id": 3}, {**third, "id": 4}]
    found = versi.changes(old, old | {"potongan": more})
    assert len(found) == 1 and "baru" in found[0]
    assert "Urutan" in versi.changes(old, old | {"potongan": [third, second, first]})[0]
    thrown = {"sumber": "A.mp4", "masuk": 0, "keluar": 1}
    assert "dibuang" in versi.changes(old, old | {"dibuang": [thrown]})[0]
    facts = served / "edit" / "FAKTA.md"
    facts.write_text("- 30%: poster\n", encoding="utf-8")
    assert versi.compare(served / "edit", served / "edit" / "versi" / "v1") == ["FAKTA.md berubah"]


def test_ac_30_balik_menyimpan_yang_belum_diserahkan(served):
    plan = edl.load(served)
    plan["potongan"][0]["alasan"] = "sedang dicoba"
    write_json(edl.edl_path(served), plan)
    assert cli.main(["versi", str(served), "--balik", "1"]) == 0
    plan["potongan"][0]["alasan"] = "percobaan kedua"
    write_json(edl.edl_path(served), plan)
    edl.edl_path(served).write_text("{rusak", encoding="utf-8")
    assert cli.main(["versi", str(served), "--balik", "1"]) == 0
    assert cli.main(["versi", str(served), "--balik", "sebelum-balik-1"]) == 0
    assert edl.load(served)["potongan"][0]["alasan"] == "sedang dicoba"
    folders = {p.name for p in (served / "edit" / "versi").glob("sebelum-*")}
    assert folders == {"sebelum-balik-1", "sebelum-balik-2"}


def test_ac_28_putusan_belum_disampaikan(served):
    page = served / "edit" / "kritik.md"
    page.write_text("**Putusan: belum**\n", encoding="utf-8")
    assert "belum layak tayang" in "\n".join(serah.remarks(served, edl.load(served)))


def test_ac_31_tanpa_profil(tmp_path, capsys):
    assert cli.main(["gaya", "koreksi", str(tmp_path), "jeda", "x"]) == 1
    assert "--profil" in capsys.readouterr().err
    assert cli.main(["gaya", "koreksi", str(tmp_path), "jeda", "x", "--profil", "salah"]) == 1
    assert not gaya.profile_folder("salah").exists()


def test_bahan_pengkritik(served):
    text = (served / "edit" / "hasil.txt").read_text(encoding="utf-8")
    assert text.startswith("[0:00.08] satu dua tiga empat")
    assert list((served / "edit" / "lembar").glob("hasil-*.jpg"))


def test_ac_31_koreksi_kedua_menjadi_aturan(tmp_path, capsys):
    sizes = dict.fromkeys(gaya.LABELS, 1.0)
    write_json(
        gaya.profile_folder("uji") / "profil.json",
        {"nama": "uji", "ukuran": sizes, "mata": {}, "aturan": [], "jumlah_video": 1},
    )
    for name in ("satu", "satu", "dua"):
        write_json(tmp_path / name / "edit" / "gaya.json", {"profil": "uji"})
        assert gaya.load("uji")["aturan"] == []
        text = "Jeda antar kalimat paling lama 0,2 detik."
        assert cli.main(["gaya", "koreksi", str(tmp_path / name), "Jeda", text]) == 0
    rule = gaya.load("uji")["aturan"][0]
    assert rule == {"topik": "jeda", "teks": text, "tanggal": date.today().isoformat()}
    assert "Beri tahu pengguna" in capsys.readouterr().out
    merged = gaya.merge(tmp_path / "tiga", "uji", [])
    assert merged["aturan"] == [rule]
