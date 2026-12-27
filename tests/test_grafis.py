import json
import re

import pytest
from proyek import make, write_brief

from afk_editor import ambang, cli, edl, grafis, media, periksa
from afk_editor.alat import Gagal, write_json
from afk_editor.cek import find_browser

needs_browser = pytest.mark.skipif(
    find_browser() is None or not (grafis.REPO / "node_modules" / "playwright").exists(),
    reason="butuh browser dan npm ci",
)

STYLE = "position:absolute;font:700 60px Arial;line-height:1.2;white-space:nowrap;"


def fill(page, body: str, script="", duration=None):
    text = page.read_text(encoding="utf-8")
    text = text.replace('<div id="aman"></div>', body)
    text = text.replace("      window.__timelines = ", f"{script}\n      window.__timelines = ")
    if duration:
        text = re.sub(r'data-duration="[\d.]+"', f'data-duration="{duration}"', text)
    page.write_text(text, encoding="utf-8")


@pytest.fixture
def project(tmp_path):
    made = make(tmp_path / "proyek grafis", {"A.mp4": ([], 6.0)}, real=False)
    write_brief(made, Jenis="motion graphic", Musik="tanpa musik")
    return made


def text_at(left, top, text, extra="", mark="") -> str:
    return f'<p {mark} style="{STYLE}left:{left}px;top:{top}px;{extra}">{text}</p>'


GOOD = text_at(150, 400, "lampu yang tepat") + text_at(150, 520, "wajah lebih hidup")


@needs_browser
def test_ac_20_tata_letak_rapi_lolos(project, capsys):
    page = grafis.new(project, "rapi", 1.0, grafis.OVER)
    fill(page, GOOD)
    assert cli.main(["grafis", "cek", str(project)]) == 0, capsys.readouterr().err


@needs_browser
@pytest.mark.parametrize(
    "body,reason",
    [
        (text_at(150, 400, "teks satu") + text_at(180, 420, "teks dua"), "bertabrakan"),
        (text_at(150, 400, "teks yang panjang sekali", "width:200px;overflow:hidden"), "terpotong"),
        (text_at(20, 400, "terlalu ke kiri"), "keluar zona aman"),
        (text_at(150, 1700, "tertutup tombol"), "keluar zona aman"),
        (text_at(150, 400, "teks", "font-family:'Fon Khayalan'"), "tidak tersedia"),
        (text_at(150, 400, "terpotong separuh", "clip-path:inset(0 50% 0 0)"), "terpotong"),
        (
            text_at(150, 400, "di balik kotak")
            + '<div style="position:absolute;left:150px;top:400px;width:300px;height:90px;'
            'background:#222"></div>',
            "tertutup",
        ),
        (
            text_at(150, 400, "teks satu", "opacity:.45") + text_at(170, 410, "teks dua"),
            "bertabrakan",
        ),
        (
            text_at(
                150, 400, "baris satu dua tiga", "width:300px;white-space:normal;line-height:.3"
            ),
            "Baris di dalam",
        ),
        (
            '<style>#s::before{content:"Budi Hartono"}</style>'
            + text_at(150, 400, "halo", mark='id="s"'),
            "tidak bisa diperiksa",
        ),
        ('<img src="../../../A.mp4" style="width:9px">', "di luar assets/"),
    ],
)
def test_ac_20_tata_letak_rusak_ditolak(project, capsys, body, reason):
    fill(grafis.new(project, "rusak", 1.0, grafis.OVER), body)
    assert cli.main(["grafis", "cek", str(project)]) == 1
    assert reason in capsys.readouterr().err


TIGHT = (
    text_at(150, 400, "sewa turun", "font-size:40px")
    + text_at(
        150,
        440,
        "lampu",
        "font-size:150px;line-height:.8;color:transparent;"
        "background:linear-gradient(#fff,#ccc) text",
    )
    + text_at(150, 566, "setiap bulan", "font-size:40px")
)
MASK = text_at(
    150,
    800,
    '<span id="x" style="display:inline-block">naik pelan</span>',
    "overflow:hidden;line-height:1",
)
RISE = 'tl.fromTo("#x", { y: 70 }, { y: 0, duration: 0.45, ease: "power4.out" }, 0);'


@needs_browser
def test_ac_20_susunan_rapat_dan_topeng_tidak_dituduh(project, capsys):
    fill(grafis.new(project, "rapat", 1.5, grafis.OVER), TIGHT + MASK, RISE)
    assert cli.main(["grafis", "cek", str(project)]) == 0, capsys.readouterr().err


@needs_browser
def test_ac_20_tabrakan_teks_berjalan(project, capsys):
    body = text_at(150, 400, "teks satu", mark='id="a"') + text_at(
        200, 420, "teks dua", mark='id="b"'
    )
    move = 'tl.fromTo(["#a", "#b"], { x: 0 }, { x: 400, duration: 3, ease: "none" }, 0);'
    fill(grafis.new(project, "jalan", 3.0, grafis.OVER), body, move)
    assert cli.main(["grafis", "cek", str(project)]) == 1
    assert "bertabrakan" in capsys.readouterr().err


@needs_browser
def test_ac_22_nama_terpisah_dan_huruf_besar(project, capsys):
    body = text_at(150, 400, "Budi") + text_at(150, 480, "Hartono")
    body += text_at(150, 800, "ani lestari", "text-transform:uppercase")
    fill(grafis.new(project, "nama", 1.0, grafis.OVER), body)
    assert cli.main(["grafis", "cek", str(project)]) == 1
    message = capsys.readouterr().err
    assert "Budi Hartono" in message and "ANI LESTARI" in message


@needs_browser
def test_ac_20_teks_yang_sedang_masuk_tidak_dituduh(project, capsys):
    """Flying in from outside is motion; resting outside is a fault."""
    page = grafis.new(project, "masuk", 1.5, grafis.OVER)
    slide = 'tl.fromTo("#x", { x: -900 }, { x: 0, duration: 0.5, ease: "power3.out" }, 0);'
    fill(page, text_at(150, 400, "datang cepat", mark='id="x"'), slide)
    assert cli.main(["grafis", "cek", str(project)]) == 0, capsys.readouterr().err
    text = page.read_text(encoding="utf-8").replace("{ x: 0, duration", "{ x: -120, duration")
    page.write_text(text, encoding="utf-8")
    assert cli.main(["grafis", "cek", str(project)]) == 1


@needs_browser
def test_ac_20_tabrakan_di_tengah_waktu(project, capsys):
    page = grafis.new(project, "waktu", 2.0, grafis.OVER)
    body = text_at(150, 400, "teks satu") + text_at(150, 400, "teks dua", "opacity:0", 'id="b"')
    fill(page, body, 'tl.to("#b", { opacity: 1, duration: 0.1 }, 1.2);')
    assert cli.main(["grafis", "cek", str(project)]) == 1
    message = capsys.readouterr().err
    assert re.search(r"bertabrakan .* di 0:01\.[3-5]", message)


def test_ac_22_fakta():
    known = {"budi santoso": "slide pembuka", "ketua panitia": "slide", "120 peserta": "absensi"}

    def check(text, mark=None):
        return grafis.unproven([{"teks": text, "fakta": mark}], known)

    assert check("Budi Santoso", "ya") == [] and check("Ketua Panitia") == []
    assert check("diikuti 120 peserta") == [] and check("lampu yang tepat") == []
    for text in ("Ani Lestari", "diikuti 250 peserta", "12 Agustus", "naik 40%", "bulan Agustus"):
        assert check(text), text
    assert check("budi", "ya") == [] and check("Direktur", "ya")
    assert check("Speed Is Life", "bukan: slogan") == []
    for text in ("Budi Santoso dan Rudi Hartono", "dua juta peserta", "kepala dinas pendidikan"):
        assert check(text), text
    assert check("Budi Santoso, rektor", "ya") and check("Budi Santoso Wijaya")
    assert check("Budi Santoso, Ketua Panitia", "ya") == [] and check("Halo Budi Santoso") == []


def test_ac_22_angka_lain_tidak_ikut_terbukti():
    known = {"2": "poster", "14": "poster", "30": "poster"}
    for text in ("naik 2.5 kali", "jam 14.30", "14-20 orang", "2/5 warga"):
        assert grafis.unproven([{"teks": text, "fakta": None}], known), text
    assert grafis.unproven([{"teks": "diskon 30%", "fakta": None}], {"30%": "poster"}) == []


@needs_browser
def test_ac_20_lapisan_tembus_dan_sapuan_tidak_dituduh(project, capsys):
    over = "position:absolute;left:0;top:0;width:1080px;height:1920px"
    body = text_at(150, 400, "teks di bawah grain") + text_at(150, 700, "dibuka sapuan")
    body += f'<canvas width="108" height="192" style="{over}"></canvas>'
    body += '<div id="s" style="position:absolute;left:150px;top:690px;width:700px;height:100px;'
    body += 'background:linear-gradient(#f66,#e33)"></div>'
    wipe = 'tl.to("#s", { scaleX: 0, ease: "power2.inOut", '
    wipe += 'transformOrigin: "100% 50%", duration: 0.6 }, 0.3);'
    fill(grafis.new(project, "lapisan", 1.5, grafis.OVER), body, wipe)
    assert cli.main(["grafis", "cek", str(project)]) == 0, capsys.readouterr().err


def test_ac_22_sumber_kosong_bukan_sumber(project):
    path = project / "edit" / "FAKTA.md"
    path.write_text("- Budi Santoso:\n- Ani Lestari: kartu nama\n", encoding="utf-8")
    assert grafis.facts(project) == {"ani lestari": "kartu nama"}


def test_ac_20_teks_antar_grafis_dan_ukuran_subtitle(project):
    (project / "edit" / "FAKTA.md").write_text("- Ani Lestari: kartu nama\n", encoding="utf-8")
    fake_record(project)
    fake_record(project, "dua", kotak=[{"detik": 0.5, "kotak": [140, 1110, 500, 1190]}])
    cut = {"id": 1, "sumber": "A.mp4", "masuk": 0.0, "keluar": 5.0, "alasan": "uji"}
    plan = {"jenis": "motion graphic", "fps": 25, "ukuran": [1080, 1920], "potongan": [cut]}
    both = [{"nama": n, "mulai": 1.0, "alasan": "uji"} for n in ("nama", "dua")]
    write_json(edl.edl_path(project), plan | {"grafis": both})
    assert "bertabrakan di 0:01.50" in "\n".join(periksa.problems(project))
    both[1]["mulai"] = 3.0
    write_json(edl.edl_path(project), plan | {"grafis": both})
    assert periksa.problems(project) == []
    clip = edl.inventory(project)["A.mp4"]
    words = [{"kata": "halo", "mulai": 1.4, "selesai": 1.7}]
    spoken = project / "edit" / "transkrip" / f"{clip['id']}.json"
    write_json(spoken, {"bagian": [{"kata": words}], "bunyi_tanpa_kata": []})
    for look, hit in (({"posisi": 0.3}, False), ({"posisi": 0.3, "ukuran": 0.3}, True)):
        write_json(edl.edl_path(project), plan | {"grafis": both, "teks": look})
        assert ("menimpa subtitle" in "\n".join(periksa.problems(project))) == hit


@needs_browser
def test_ac_22_render_berhenti_tanpa_sumber(project, capsys):
    fill(grafis.new(project, "nama", 1.0, grafis.OVER), text_at(150, 400, "Ani Lestari"))
    assert cli.main(["grafis", "render", str(project)]) == 1
    assert "FAKTA.md" in capsys.readouterr().err
    assert not list(grafis.folder(project).glob("*.mov"))
    (project / "edit" / "FAKTA.md").write_text("- Ani Lestari: kartu nama\n", encoding="utf-8")
    assert cli.main(["grafis", "cek", str(project)]) == 0


def fake_record(project, name="nama", **changes):
    page = grafis.new(project, name, 2.0, grafis.OVER)
    record = {
        "kode": grafis.code_of(page),
        "jenis": "tembus",
        "durasi": 2.0,
        "ukuran": [1080, 1920],
        "teks": [{"teks": "Ani Lestari", "fakta": None}],
        "kotak": [{"detik": 0.5, "kotak": [100, 1100, 600, 1200]}],
        "fps": 25,
        "berkas": f"edit/grafis/{name}.mov",
        "timbul": True,
    }
    write_json(grafis.folder(project) / f"{name}.json", record | changes)


def test_ac_22_fakta_dihapus_setelah_render(project):
    (project / "edit" / "FAKTA.md").write_text("- Ani Lestari: kartu nama\n", encoding="utf-8")
    fake_record(project)
    cut = {"id": 1, "sumber": "A.mp4", "masuk": 0.0, "keluar": 5.0, "alasan": "uji"}
    plan = {"jenis": "motion graphic", "fps": 25, "ukuran": [1080, 1920], "potongan": [cut]}
    plan["grafis"] = [{"nama": "nama", "mulai": 1.0, "alasan": "perkenalan"}]
    write_json(edl.edl_path(project), plan)
    assert periksa.problems(project) == []
    clip = edl.inventory(project)["A.mp4"]
    words = [{"kata": "halo", "mulai": 1.4, "selesai": 1.7}]
    spoken = project / "edit" / "transkrip" / f"{clip['id']}.json"
    write_json(spoken, {"bagian": [{"kata": words}], "bunyi_tanpa_kata": []})
    assert "menimpa subtitle" in "\n".join(periksa.problems(project))
    (project / "edit" / "FAKTA.md").unlink()
    assert "belum ada di FAKTA.md" in "\n".join(periksa.problems(project))
    page = grafis.folder(project) / "nama" / "index.html"
    page.write_text(page.read_text(encoding="utf-8") + " ", encoding="utf-8")
    assert "Jalankan lagi" in "\n".join(periksa.problems(project))


@needs_browser
def test_ac_21_motion_graphic_utuh(project, capsys):
    write_brief(project, Jenis="motion graphic", Musik="tanpa musik", Durasi="2 detik")
    page = grafis.new(project, "film", 2.0, grafis.WHOLE)
    move = 'tl.fromTo("#x", { y: 40 }, { y: 0, duration: 2, ease: "none" }, 0);'
    fill(page, text_at(150, 400, "lampu yang tepat", "text-shadow:0 0 20px #fc6", 'id="x"'), move)
    assert cli.main(["grafis", "render", str(project)]) == 0, capsys.readouterr().err
    cut = {"id": 1, "sumber": "edit/grafis/film.mp4", "masuk": 0.0, "keluar": 2.0}
    plan = {"jenis": "motion graphic", "fps": 25, "ukuran": [1080, 1920]}
    plan["potongan"] = [cut | {"alasan": "film utuh"}]
    write_json(edl.edl_path(project), plan)
    note = project / "edit" / "grafis" / "film.json"
    record = json.loads(note.read_text(encoding="utf-8"))
    write_json(note, record | {"ukuran": [1920, 1080]})
    assert cli.main(["periksa", str(project)]) == 1
    assert "Grafis film berukuran" in capsys.readouterr().err
    write_json(note, record)
    for command in ("render", "qc", "serah"):
        assert cli.main([command, str(project)]) == 0, capsys.readouterr().err
    made = media.probe(project / "edit" / "final-v1.mp4")
    assert made["durasi"] == pytest.approx(2, abs=0.5)
    write_brief(project, Jenis="motion graphic", Musik="tanpa musik", Durasi="4 detik")
    cli.main(["render", str(project)])
    assert cli.main(["qc", str(project)]) == 1
    assert "brief meminta 4 detik" in capsys.readouterr().err


def test_kerangka_mengikuti_zona_aman(project):
    text = grafis.new(project, "baru", 3.0, grafis.OVER).read_text(encoding="utf-8")
    assert 'data-duration="3"' in text and "__" not in text.replace("__timelines", "")
    assert f"top: {round(ambang.SAFE_TOP * 1920)}px" in text and "transparent" in text
    with pytest.raises(Gagal, match="sudah ada"):
        grafis.new(project, "baru", 3.0, grafis.OVER)
