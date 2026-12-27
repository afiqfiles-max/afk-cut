import re
import time

import cv2
import numpy as np
import pytest
from proyek import make, say
from test_grafis import needs_browser

from afk_editor import adegan, bunyi, cli, edl, grafis, media, periksa, render, transkrip
from afk_editor.alat import read_json, write_json

WORDS = say("kita bahas lampu yang tepat hari ini", 0.05)
GLOW = 'el("#front", "mv pendar isi-aksen", "left:200px;top:1500px;width:90px;height:90px");\n'


@pytest.fixture
def film(tmp_path):
    project = make(tmp_path / "proyek adegan", {"A.mp4": (WORDS, 3.0)})
    cut = {"id": 1, "sumber": "A.mp4", "masuk": 0.0, "keluar": 2.52, "alasan": "uji"}
    plan = {"jenis": "talking head", "fps": 25, "ukuran": [1080, 1920], "potongan": [cut]}
    write_json(edl.edl_path(project), plan | {"dibuang": []})
    return project


def page(project, style="duduk", script=None, more=GLOW):
    path = adegan.new(project, style, force=True)
    path.write_text((script or path.read_text(encoding="utf-8")) + more, encoding="utf-8")
    return path


@pytest.fixture(autouse=True)
def head_in_the_middle(monkeypatch):
    """The model that finds people is a large download; the test picture has nobody in it."""
    monkeypatch.setattr(adegan, "heads", lambda *a, **k: [[540, 420, 260]] * 63)


def check(project) -> int:
    return cli.main(["adegan", "cek", str(project)])


@needs_browser
@pytest.mark.parametrize("style", edl.SCENES)
def test_ac_42_gaya_di_rekaman_dan_palet_lain(film, style, capsys):
    page(film, style)
    index = film / "edit" / "adegan" / "index.html"
    text = index.read_text(encoding="utf-8")
    other = re.sub(r"(--(?:aksen|dua|tiga)\d): #\w+", r"\1: #2f8f5b", text)
    assert other != text
    index.write_text(other, encoding="utf-8")
    assert check(film) == 0, capsys.readouterr().err


def test_ac_42_contoh_hanya_memakai_warna_palet():
    for style in edl.SCENES:
        script = (adegan.TOOLS / "contoh" / f"{style}.js").read_text(encoding="utf-8")
        assert adegan.loose_colours(script) == [], style
    for wrong in ("#ff0044", "#ff0044cc", "gold", "oklch(70% 0.1 200)"):
        assert adegan.loose_colours(f"a.style.color = '{wrong}'") == [wrong]
    assert adegan.loose_colours("move($('#bed'), { x: 0 }); text('#near', [['h', 'gold']])") == []


@needs_browser
@pytest.mark.parametrize("size", [[1920, 1080], [1080, 1080], [1080, 1350]])
@pytest.mark.parametrize("style", ["duduk", "tutorial"])
def test_ac_42_halaman_awal_di_rasio_lain(film, style, size, capsys):
    write_json(edl.edl_path(film), read_json(edl.edl_path(film)) | {"ukuran": size})
    page(film, style)
    assert check(film) == 0, capsys.readouterr().err


def test_ac_43_nama_dua_kata_terdengar_satu(film):
    brief_file = film / "edit" / "BRIEF.md"
    text = re.sub(r"(?m)^(.*Ejaan nama).*$", "", brief_file.read_text(encoding="utf-8"))
    brief_file.write_text(text + "\n- Ejaan nama: Lam Pu\n", encoding="utf-8")
    words = adegan.spoken(film, edl.load(film), edl.inventory(film))
    assert [w for w, _, _ in words][2:4] == ["Lam", "Pu"]
    assert words[2][2] == words[3][1]


@needs_browser
@pytest.mark.parametrize(
    "script, message",
    [
        (
            'el("#front", "", "top:500px;left:200px;font-size:60px", "diskon besar");',
            "tidak diucap",
        ),
        ('text("#near", [["h", "lampu"]], { a: 2 });', "'lampu' diucapkan di"),
        ('page(1.6, 2.5); text("#pages .isi", [["h", "bahas"]], { a: 0 });', "'bahas' diucapkan"),
    ],
)
def test_ac_43_teks_liar_dan_terlambat_ditolak(film, script, message, capsys):
    page(film, script=script + "\n")
    assert check(film) == 1
    assert message in capsys.readouterr().err


@needs_browser
def test_ac_43_tanda_hubung_tidak_menggeser_kata(film, capsys):
    page(film, script='text("#front", [["h", "bahas - lampu"]], { a: 0 });\n')
    assert check(film) == 0, capsys.readouterr().err
    seen = grafis.look_at(adegan.page_of(film, edl.load(film)))
    word = next(w for w in WORDS if w["kata"] == "lampu")
    early = [i for i in grafis.visible(seen) if "lampu" in i["teks"] and i["detik"] < word["mulai"]]
    assert all(i["detik"] > word["mulai"] - 0.1 for i in early)


@needs_browser
def test_ac_22_sumber_yang_dihapus_ketahuan(film, capsys):
    facts = film / "edit" / "FAKTA.md"
    facts.write_text("- 40%: brosur\n", encoding="utf-8")
    page(film, script='text("#front", [["h", "diskon 40%", { tulis: 0.5 }]]);\n')
    assert check(film) == 0, capsys.readouterr().err
    plan, clips = edl.load(film), edl.inventory(film)
    assert adegan.problems(film, plan, clips) == []
    facts.write_text("", encoding="utf-8")
    assert any("40%" in w for w in adegan.problems(film, plan, clips))


def test_gambar_di_subfolder_membuat_hasil_basi(film):
    page(film)
    picture = film / "edit" / "adegan" / "assets" / "foto" / "a.txt"
    picture.parent.mkdir()
    picture.write_text("satu", encoding="utf-8")
    before = render.plan_code(film)
    picture.write_text("dua", encoding="utf-8")
    assert render.plan_code(film) != before


def test_draf_rasio_empat_lima_bisa_disusun(tmp_path):
    for i in range(3):
        cv2.imwrite(str(tmp_path / f"{i:05d}.jpg"), np.full((675, 540, 3), 90, np.uint8))
    adegan.encode(tmp_path, 25, 3, [540, 674], tmp_path / "a.mp4")
    assert media.probe(tmp_path / "a.mp4")["ukuran"] == [540, 674]


def test_warna_tetap_saat_film_dipecah(tmp_path):
    """The browser reads JPEG as BT.601, the film itself is BT.709."""
    store = tmp_path / "edit" / "adegan"
    store.mkdir(parents=True)
    for i in range(3):
        cv2.imwrite(str(tmp_path / f"{i:05d}.jpg"), np.full((64, 64, 3), (60, 120, 200), np.uint8))
    adegan.encode(tmp_path, 25, 3, [64, 64], tmp_path / "a.mp4")
    name = adegan.split_film(tmp_path, [(tmp_path / "a.mp4", 0, 3)], {})[1]
    colour = cv2.imread(str(store / "film" / f"{name}.jpg"))[32, 32].astype(int)
    assert np.abs(colour - (60, 120, 200)).max() <= 4


@needs_browser
def test_ac_43_kata_muncul_tepat_waktu_dan_harus_diucapkan(film, capsys):
    page(film)
    assert check(film) == 0, capsys.readouterr().err
    seen = grafis.look_at(adegan.page_of(film, edl.load(film)))
    for word in WORDS:
        shown = [
            item["detik"]
            for item in grafis.visible(seen)
            if word["kata"] in item["teks"].lower() and item["kuat"] > 0.5
        ]
        assert shown and min(shown) <= word["mulai"] + 0.1, word["kata"]
    page(film, script='text("#near", [["h", "lampu murah"]]);\n')
    assert check(film) == 1
    assert "'lampu murah' tidak terdengar" in capsys.readouterr().err
    page(film, script='text("#near", [["h", "diskon 40%", { tulis: 0.5 }]]);\n')
    assert check(film) == 1
    assert "belum ada di FAKTA.md" in capsys.readouterr().err


@needs_browser
def test_ac_39_polos_atau_tanpa_kedalaman_ditolak(film, capsys):
    flat = 'el("#front", "mv", "left:200px;top:400px;width:600px;height:600px;'
    flat += 'background:var(--aksen2)");\n'
    page(film, script=flat)
    assert check(film) == 1
    assert "berwarna polos" in capsys.readouterr().err
    page(film, script='text("#front", [["c", "kita bahas"]]);\n', more="")
    assert check(film) == 1
    assert "Belum ada objek 3D atau berpendar" in capsys.readouterr().err


def test_halaman_basi_ditolak(film):
    page(film)
    assert any("belum dicek" in w for w in periksa.problems(film, edl.load(film)))


def middle_row(video, at: int) -> np.ndarray:
    grab = cv2.VideoCapture(str(video))
    grab.set(cv2.CAP_PROP_POS_FRAMES, at)
    row = cv2.cvtColor(grab.read()[1], cv2.COLOR_BGR2GRAY).astype(float)
    grab.release()
    return row[row.shape[0] // 2]


def bar_width(video, at: int) -> int:
    line = middle_row(video, at)
    return int((line > np.median(line) + 6).sum() * 1080 / len(line))


@needs_browser
def test_ac_37_ac_41_gerak_kabur_dan_draf_ringan(film, capsys):
    script = """el("#pages", "full", "background:linear-gradient(var(--gelap2),var(--gelap2))");
const fill = "background:linear-gradient(var(--terang1),var(--terang2))";
const bar = el("#pages", "mv", `left:0;top:700px;width:60px;height:520px;${fill}`);
move(bar, { x: 0 }, { x: 1000 }, 0, 1, "none");
then(bar, { opacity: 0 }, 1, 0.04);
const path = '<path data-gambar d="M40 960H1040" stroke="white" stroke-width="400"/>';
const line = el("#pages", "mv", "left:0;top:0", `<svg width="1080" height="1920">${path}</svg>`);
draw(line, 1.2, 1, "none");
"""
    page(film, script=script)
    assert check(film) == 0, capsys.readouterr().err
    spent = {}
    for name, extra in (("draf", ["--draf"]), ("hasil", [])):
        begin = time.perf_counter()
        assert cli.main(["render", str(film), *extra]) == 0, capsys.readouterr().err
        spent[name] = time.perf_counter() - begin
        if extra:
            assert not (film / "edit" / "hasil.mp4").exists()
            # Even with a passed check of the draft itself there is nothing to deliver.
            edit = film / "edit"
            report = {"lolos": True, "sha256": media.sha256(edit / "draf.mp4")}
            write_json(edit / "qc.json", report)
            write_json(edit / "render.json", {"rencana": render.plan_code(film)})
            assert cli.main(["serah", str(film)]) == 1
            assert "berubah sejak QC" in capsys.readouterr().err
    assert spent["draf"] < spent["hasil"]
    result = film / "edit" / "hasil.mp4"
    assert media.probe(result)["ukuran"] == [1080, 1920] and media.probe(result)["fps"] == 25
    # 1000 px per second with the shutter open for 0.028 s makes a tail of 28 px.
    assert bar_width(film / "edit" / "draf.mp4", 12) == pytest.approx(60, abs=6)
    assert bar_width(result, 12) == pytest.approx(88, abs=8)
    # The tip of a line that draws itself softens the same way, though its box never moves.
    tip = middle_row(result, 42)
    low, high = tip.min(), tip.max()
    assert high - low > 100
    assert ((tip > low + 0.1 * (high - low)) & (tip < low + 0.9 * (high - low))).sum() >= 14


def test_ac_38_fps_selain_25_ditolak(film):
    for fps in (24, 30, 60):
        write_json(edl.edl_path(film), read_json(edl.edl_path(film)) | {"fps": fps})
        assert cli.main(["periksa", str(film)]) == 1


def test_ac_40_jeda_dan_napas(tmp_path):
    words = [*say("satu dua", 0.1), *say("tiga empat", 1.6)]
    project = make(tmp_path / "p", {"A.mp4": (words, 2.6)})
    cut = {"id": 1, "sumber": "A.mp4", "masuk": 0.05, "keluar": 2.3, "alasan": "uji"}
    plan = {"jenis": "talking head", "fps": 25, "ukuran": [1080, 1920], "potongan": [cut]}
    plan["dibuang"] = []
    assert any("jeda" in w for w in periksa.problems(project, plan))
    plan["potongan"] = [cut | {"jeda_sengaja": "menunggu jawaban"}]
    assert not any("jeda" in w for w in periksa.problems(project, plan))
    assert cli.main(["periksa", str(project), "--draf"]) == 0
    assert len(edl.load(project)["potongan"]) == 2


def test_ac_40_napas_dilepas_dari_kata():
    rate = media.AUDIO_RATE
    rng = np.random.default_rng(3)
    t = np.arange(rate) / rate
    sound = np.where(t < 0.5, 0.3 * np.sin(2 * np.pi * 160 * t), rng.normal(0, 0.01, rate))
    levels = media.decibels(sound, step=transkrip.STEP)
    word = {"kata": "lampu", "mulai": 0.0, "selesai": 0.95}
    trimmed = transkrip.trim_breaths([word], sound.astype(np.float32), levels)[0]
    assert trimmed["mulai"] == 0.0 and trimmed["selesai"] == pytest.approx(0.52, abs=0.08)


def test_ac_40_kata_tidak_membentang_melewati_jeda():
    levels = np.full(100, -75.0)
    levels[5:22] = levels[46:60] = -18.0
    hour = {"kata": "hour", "mulai": 0.1, "selesai": 0.38}
    word = {"kata": "all", "mulai": 0.38, "selesai": 1.2}
    first, second = transkrip.leave_pauses_out([hour, word], levels, -75.0)
    assert (first["mulai"], first["selesai"]) == (0.1, 0.44)
    assert (second["mulai"], second["selesai"]) == (0.92, 1.2)
    # The closed lips of a "p" are not a pause.
    levels[50:55] = -75.0
    assert transkrip.leave_pauses_out([second], levels, -75.0) == [second]


def test_bunyi_tidak_melewati_puncak():
    notes = [{"jenis": kind, "mulai": 0.2, "keras": 1} for kind in bunyi.KINDS for _ in range(3)]
    track = bunyi.track(notes, bunyi.RATE)
    assert 0.02 < np.abs(track).max() < 1


def test_mundur_menyambung_tembok_dan_melebur_ke_gelap():
    rows = np.linspace(0.5, 0.6, 800, dtype=np.float32)[:, None, None]
    wall = np.repeat(np.repeat(rows, 200, 1), 3, 2)
    full = adegan.extend(wall, 60, 100)
    light = full.mean(axis=(1, 2))
    assert full.shape == (960, 200, 3)
    # No line where the footage starts, and nothing of it left where it ends.
    assert np.abs(np.diff(light[:600])).max() < 0.003
    assert np.abs(np.diff(light)).max() < 0.01
    assert light[-1] < 0.15
    # The speaker himself stays untouched.
    assert np.allclose(full[260:560], wall[200:500], atol=1e-3)


def test_mundur_di_luar_batas_ditolak():
    cut = {"id": 1, "sumber": "a.mp4", "masuk": 0, "keluar": 2}
    plan = {"fps": 25, "ukuran": [1080, 1920], "potongan": [cut | {"mundur": 0.2}]}
    assert any("mundur" in w for w in edl.misshapen(plan))
    assert not edl.misshapen(plan | {"potongan": [cut | {"mundur": 0.85}]})


def test_mempertajam_tidak_menggeser_warna_atau_membuat_garis_putih():
    face = np.full((200, 200, 3), (0.25, 0.35, 0.55), np.float32)
    face[:, 100:] *= 0.5
    face = cv2.GaussianBlur(face, (0, 0), 2.5)
    crisp = adegan.recover(face.copy())
    step = lambda image: np.abs(np.diff(image[100, :, 2])).max()  # noqa: E731
    assert step(crisp) > step(face) * 1.2
    assert crisp.max() < face.max() + 0.12
    assert np.allclose(crisp[100, 20], face[100, 20], atol=0.01)
