import io
import json
import re
import sys
from pathlib import Path

import cv2
import numpy as np
import pytest
import soundfile
from PIL import Image
from proyek import say, write_brief
from test_grafis import needs_browser

from afk_editor import adegan, aset, cli, draf, edl, media, musik, panggung, qc, serah, transkrip
from afk_editor.alat import Gagal, ffmpeg, read_json, write_json

sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))
import banding_gaya

RATE = 48000
# "eh" is a filler in a talk, and a word of the script in a voice over.
WORDS = say("kopi ini tumbuh di rawa", 0.1) + say("eh, lebih besar", 2.6)
GLOW = 'kotak("#pentas", "", 540, 1500, 90, 90, "", { css: "box-shadow:0 0 40px var(--nyala)" });\n'
MOTION_BRIEF = {"Jenis": "motion graphic", "Musik": "tanpa musik"}


@pytest.fixture
def voice(tmp_path, monkeypatch):
    """A folder with nothing but a voice recording, and a listener that knows its words."""
    project = tmp_path / "suara kopi"
    project.mkdir()
    sound = np.random.default_rng(1).normal(0, 0.0005, round(3.7 * RATE))
    for word in WORDS:
        a, b = round(word["mulai"] * RATE), round(word["selesai"] * RATE)
        wave = np.sin(2 * np.pi * 200 * np.arange(b - a) / RATE)
        sound[a:b] += 0.2 * wave * np.hanning(b - a)
    soundfile.write(project / "narasi.wav", sound, RATE)
    heard = {"mulai": 0.0, "selesai": 3.7, "teks": "", "kata": WORDS}
    monkeypatch.setattr(transkrip, "laptop", lambda: {})
    monkeypatch.setattr(
        transkrip,
        "transcribe",
        lambda *a, **k: {
            "bahasa": "id",
            "bagian": [heard],
            "bunyi_tanpa_kata": [],
            "teks_tanpa_bunyi": [],
        },
    )
    return project


@pytest.fixture
def film(voice):
    assert cli.main(["narasi", str(voice)]) == 0
    write_brief(voice, **MOTION_BRIEF)
    assert cli.main(["periksa", str(voice), "--draf"]) == 0
    return voice


def page(project, style, script=None, more=GLOW):
    path = adegan.new(project, style, force=True)
    index = project / "edit" / "adegan" / "index.html"
    text = index.read_text(encoding="utf-8").replace(":root {", ":root {\n --nyala: #ffd9a0;", 1)
    index.write_text(text, encoding="utf-8")
    path.write_text((script or path.read_text(encoding="utf-8")) + more, encoding="utf-8")
    return index


def check(project) -> int:
    return cli.main(["adegan", "cek", str(project)])


def test_ac_44_jeda_terpotong_dan_kata_mengikuti(film):
    plan = edl.load(film)
    assert plan["jenis"] == "motion graphic" and plan["fps"] == 25
    assert len(plan["potongan"]) == 2 and not plan["dibuang"]
    adegan.new(film, "kolase")
    data = adegan.facts_of_film(film, edl.load(film), edl.inventory(film))
    times = {word: start for word, start, _ in data["kata"]}
    assert list(times)[5] == "eh,"
    # The half-second pause before "eh" is gone, so every later word comes sooner.
    assert 1.8 < times["eh,"] < 2.1
    assert times["besar"] - times["eh,"] == pytest.approx(0.7, abs=0.05)
    # Cuts in the voice are no cuts in the picture, and the last picture may land.
    assert data["sambungan"] == []
    assert data["durasi"] - data["kata"][-1][2] == pytest.approx(0.7, abs=0.06)


def test_ac_44_akhiran_yang_terdengar_terpisah(monkeypatch):
    class Word:
        def __init__(self, word, start):
            self.word, self.start, self.end = word, start, start + 0.3

    raw = [
        " tahun",
        " 70",
        "-an",
        " harga",
        " 1",
        ",5",
        " juta",
        " suhu",
        " -5",
        " atau",
        " 10",
        "%",
    ]
    segment = type("S", (), {"words": [Word(w, i * 0.35) for i, w in enumerate(raw)]})
    model = type("M", (), {"transcribe": lambda self, *a, **k: ([segment], None)})()
    monkeypatch.setattr(transkrip, "load_model", lambda *a: model)
    setup = {"model": "", "perangkat": "", "presisi": ""}
    heard = transkrip.whisper_words(np.zeros(10), "id", setup=setup)
    joined = transkrip.join_endings(heard)
    text = " ".join(w["kata"] for w in joined)
    assert text == "tahun 70-an harga 1,5 juta suhu -5 atau 10%"
    assert joined[1]["selesai"] == pytest.approx(2 * 0.35 + 0.3)
    assert all("lekat" not in w for w in joined)


def test_ac_44_rekaman_di_samping_footage(film):
    """Speech in a clip that lies beside the narration is not part of the script."""
    index = read_json(film / "edit" / "inventaris.json")
    clip = index["klip"]["narasi.wav"]
    other = {k: v for k, v in clip.items() if k != "narasi"} | {"id": "c001"}
    index["klip"] = {"C001.MP4": other} | index["klip"]
    write_json(film / "edit" / "inventaris.json", index)
    heard = read_json(film / "edit" / "transkrip" / f"{clip['id']}.json")
    write_json(film / "edit" / "transkrip" / "c001.json", heard)
    assert cli.main(["periksa", str(film), "--draf", "--timpa"]) == 0
    assert {c["sumber"] for c in edl.load(film)["potongan"]} == {"narasi.wav"}


def test_ac_44_bunyi_sesudah_kata_terakhir_tidak_ikut(film):
    clip = edl.inventory(film)["narasi.wav"]
    target = film / "edit" / "transkrip" / f"{clip['id']}.json"
    heard = read_json(target)
    last = heard["bagian"][-1]["kata"][-1]["selesai"]
    cough = {"mulai": last + 0.2, "selesai": last + 0.5}
    write_json(target, heard | {"bunyi_tanpa_kata": [cough]})
    plan = draf.build(film, [1080, 1920], "motion graphic")
    assert plan["potongan"][-1]["keluar"] <= cough["mulai"] + 0.001


def test_ac_44_rekaman_yang_meragukan(voice, capsys):
    before = (voice / "narasi.wav").read_bytes()
    (voice / "lama.mp3").write_bytes(b"x")
    assert cli.main(["narasi", str(voice)]) == 1
    assert "--berkas" in capsys.readouterr().err
    assert cli.main(["narasi", str(voice), "--berkas", "narasi.wav"]) == 0
    assert (voice / "narasi.wav").read_bytes() == before
    assert cli.main(["narasi", str(voice), "--berkas", "../lain.wav"]) == 1
    for name in ("narasi.wav", "lama.mp3"):
        (voice / name).unlink()
    assert cli.main(["narasi", str(voice)]) == 1
    assert "Tidak ada rekaman suara" in capsys.readouterr().err


def test_ac_44_gaya_yang_tidak_cocok_ditolak(film, capsys):
    assert cli.main(["render", str(film)]) == 1
    assert "Pilih gaya" in capsys.readouterr().err
    with pytest.raises(Gagal, match="butuh gambar orang"):
        adegan.new(film, "studio")
    plan = edl.load(film)
    write_json(edl.edl_path(film), plan | {"ukuran": [1920, 1080]})
    with pytest.raises(Gagal, match="9:16"):
        adegan.new(film, "huruf")
    assert not (film / "edit" / "adegan").exists()


@needs_browser
@pytest.mark.parametrize("style", edl.MOTION)
def test_ac_45_halaman_awal_dan_palet_lain(film, style, capsys):
    index = page(film, style)
    text = index.read_text(encoding="utf-8")
    other = re.sub(r"(--\w+: )#[0-9a-f]{6}\b", r"\1#2f8f5b", text)
    assert other != text
    index.write_text(other, encoding="utf-8")
    assert check(film) == 0, capsys.readouterr().err


def test_ac_45_semua_warna_dari_palet():
    for style in edl.MOTION:
        for folder in ("gaya", "contoh"):
            script = (panggung.TOOLS / folder / f"{style}.js").read_text(encoding="utf-8")
            assert adegan.loose_colours(script) == [], f"{folder}/{style}"
            # A time typed as a number goes wrong as soon as the voice is cut differently.
            assert not re.search(r'said\("[^"]*", *\d|dari: *\d', script), f"{folder}/{style}"
        look = (panggung.TOOLS / "gaya" / f"{style}.css").read_text(encoding="utf-8")
        rules = re.sub(r":root \{.*?\n\}", "", look, count=1, flags=re.S)
        assert adegan.loose_colours(rules) == [], style


@needs_browser
@pytest.mark.parametrize(
    ("script", "message"),
    [
        ('tx("#front", "kopi ini tumbuh di rawa", { x: 900, y: 600, w: 900 });', "keluar tepi"),
        (
            'tx("#front", "kopi ini", { x: 90, y: 600 });'
            'tx("#front", "tumbuh di", { x: 90, y: 620 });',
            "menimpa",
        ),
        ('tx("#front", "teh ini", { x: 90, y: 600 });', "tidak terdengar"),
        ('tx("#front", "Pak Budi", { x: 90, y: 600, tulis: 0.2 });', "FAKTA.md"),
        ('tx("#front", "kopi ini", { x: 90, y: 600, css: "color:#ff0044" });', "#ff0044"),
    ],
)
def test_ac_46_teks_yang_salah_ditolak(film, script, message, capsys):
    page(film, "kolase", script=script + "\n")
    assert check(film) == 1
    assert message in capsys.readouterr().err


@needs_browser
def test_ac_46_tumpang_yang_disengaja_boleh(film, capsys):
    script = 'H("#pentas", "KOPI", -60, 300, 1200, 600, 0, { boleh: "terpotong tepi" });\n'
    page(film, "huruf", script=script)
    assert check(film) == 0, capsys.readouterr().err


@needs_browser
def test_ac_45_pergantian_halaman_tidak_tembus(film):
    """A page switched on while the shutter is open would show through the old one for a frame."""
    script = (
        'const isi = (a, b) => "position:absolute;left:0;top:0;width:1080px;height:1920px;" +\n'
        "  `background:linear-gradient(var(${a}),var(${b}))`;\n"
        'const satu = hal("", 0, 0.99, "a"), dua = hal("", 0.99, END, "b");\n'
        'el(satu, "", isi("--nyala", "--nyala2"));\n'
        'el(dua, "", isi("--gelapuji", "--gelapuji2"));\n'
        'const gerak = kotak("#pentas", "", 200, 1700, 90, 90, "", '
        '{ css: "box-shadow:0 0 40px var(--nyala)" }); gerak.g.ke(0, { x: 700 }, 2, RATA);\n'
    )
    index = page(film, "brand", script=script, more="")
    text = index.read_text(encoding="utf-8")
    index.write_text(
        text.replace(
            ":root {", ":root {\n --gelapuji: #101010; --gelapuji2: #1c1c1c; --nyala2: #ffe9c8;", 1
        ),
        encoding="utf-8",
    )
    assert check(film) == 0
    assert cli.main(["render", str(film)]) == 0
    result = film / "edit" / "hasil.mp4"
    light = [np.asarray(f)[40:200, 40:230].mean() for f in media.frames(result, None, 270, 480)]
    between = [v for v in light if light[-1] + 25 < v < light[2] - 25]
    assert light[2] > 180 and light[-1] < 40 and between == []


@needs_browser
def test_ac_44_dirender_sampai_jadi(film, capsys):
    page(film, "brand")
    assert cli.main(["render", str(film), "--draf"]) == 0, capsys.readouterr().err
    info = media.probe(film / "edit" / "draf.mp4")
    assert info["fps"] == 25 and info["ada_suara"]
    assert info["durasi"] == pytest.approx(edl.length(edl.load(film)), abs=0.05)
    late = media.frame_at(film / "edit" / "draf.mp4", 1.0, 270, 480)
    # The page is there, not the empty picture under it.
    assert np.asarray(late).mean() > 120


def clip(path: Path, frames) -> Path:
    folder = path.with_suffix("")
    folder.mkdir()
    for n, frame in enumerate(frames):
        Image.fromarray(frame).save(folder / f"{n:03d}.png")
    ffmpeg(["-framerate", "25", "-i", folder / "%03d.png", "-pix_fmt", "yuv420p", path], "Fixture")
    return path


def test_ac_47_kedip_satu_frame(tmp_path):
    def scene(n, blink=(), slide=0):
        frame = np.full((480, 270, 3), 40, np.uint8)
        frame[100:200, 20 + slide * n : 90 + slide * n] = 210
        if n in blink:
            frame[300:380, 40:200] = 230
        return frame

    calm = clip(tmp_path / "diam.mp4", [scene(n, slide=4) for n in range(30)])
    odd = clip(tmp_path / "kedip.mp4", [scene(n, blink=(12,)) for n in range(30)])
    stays = clip(tmp_path / "tetap.mp4", [scene(n, blink=range(12, 30)) for n in range(30)])
    assert qc.flashes(calm, 25, [270, 480]) == [] == qc.flashes(stays, 25, [270, 480])
    (found,) = qc.flashes(odd, 25, [270, 480])
    assert found["jenis"] == "kedip" and found["detik"] == pytest.approx(12 / 25, abs=0.01)
    for name, at in (("awal", 0), ("akhir", 29)):
        edge = clip(tmp_path / f"{name}.mp4", [scene(n, blink=(at,)) for n in range(30)])
        (found,) = qc.flashes(edge, 25, [270, 480])
        assert found["detik"] == pytest.approx(at / 25, abs=0.01)


def jpeg(wide=1200, tall=900) -> bytes:
    return cv2.imencode(".jpg", np.full((tall, wide, 3), 90, np.uint8))[1].tobytes()


def photo(number: int, code="cc0", artist="<a href='x'>Pembuat</a>", limits="", wide=1200) -> dict:
    texts = {"License": code, "Artist": artist, "Restrictions": limits, "LicenseUrl": "https://l"}
    info = {
        "url": "https://contoh.test/asli.jpg",
        "thumburl": "https://contoh.test/kecil.jpg",
        "descriptionurl": f"https://contoh.test/{number}",
        "mime": "image/jpeg",
        "width": wide,
        "height": 900 if wide > 900 else 100,
        "extmetadata": {k: {"value": v} for k, v in texts.items()},
    }
    title = f"File:Gambar {number}.jpg"
    return {"pageid": number, "title": title, "index": number, "imageinfo": [info]}


def commons(monkeypatch, *answers):
    left = list(answers)

    def fake(request, timeout):
        if "contoh.test" in request.full_url:
            return io.BytesIO(jpeg())
        answer = left.pop(0)
        if isinstance(answer, list):
            answer = {"query": {"pages": answer}}
        return io.BytesIO(json.dumps(answer).encode())

    monkeypatch.setattr(musik.urllib.request, "urlopen", fake)
    monkeypatch.setattr(aset.time, "sleep", lambda seconds: None)


def test_ac_48_hanya_lisensi_yang_boleh(tmp_path, monkeypatch, capsys):
    codes = ["cc0", "pd", "cc-by-4.0", "cc-by-sa-4.0", "cc-by-nc-2.0", "cc-by-nd-4.0", "gfdl", ""]
    found = [photo(n, code) for n, code in enumerate(codes, 1)]
    found += [photo(20, "cc-by-4.0", artist=""), photo(21, limits="trademarked")]
    found += [photo(22, limits="personality"), photo(23, wide=300)]
    commons(monkeypatch, found)
    assert cli.main(["aset", "cari", str(tmp_path), "kopi"]) == 0
    text = capsys.readouterr().out
    assert re.findall(r"^(\d+)  ", text, re.M) == ["1", "2", "3"]
    assert (tmp_path / "edit" / "lembar" / "aset-01.jpg").exists()


def test_ac_48_ambil_mencatat_kredit(tmp_path, monkeypatch, capsys):
    commons(monkeypatch, [photo(7, "cc-by-4.0")], [photo(7, "cc-by-4.0")], [photo(8)])
    for ident in ("7", "7", "8"):
        assert cli.main(["aset", "ambil", str(tmp_path), ident]) == 0
    text = (tmp_path / "edit" / "KREDIT.md").read_text(encoding="utf-8")
    assert text.count("## Gambar-7-7.jpg") == 1
    for part in ("Judul: Gambar 7", "Pembuat: Pembuat", "CC BY (https", "https://contoh.test/7"):
        assert part in text
    assert aset.uncredited(tmp_path) == []
    # Only the CC BY maker asks to be named.
    assert len(aset.to_mention(tmp_path)) == 1 and "Gambar 7" in aset.to_mention(tmp_path)[0]
    cut = tmp_path / "edit" / "adegan" / "assets" / "foto" / "botol.png"
    cut.parent.mkdir(parents=True)
    cut.write_bytes(b"x")
    assert aset.uncredited(tmp_path) == ["botol.png"]
    with (tmp_path / "edit" / "KREDIT.md").open("a", encoding="utf-8") as page:
        page.write("\n- botol.png: dari Gambar-7-7.jpg\n")
    assert aset.uncredited(tmp_path) == []


def test_ac_48_lisensi_ditolak_saat_diambil(tmp_path, monkeypatch, capsys):
    commons(monkeypatch, [photo(9, "cc-by-sa-4.0")])
    assert cli.main(["aset", "ambil", str(tmp_path), "9"]) == 1
    assert "tidak boleh dipakai" in capsys.readouterr().err
    assert not (tmp_path / "edit" / "aset").exists()
    assert cli.main(["aset", "ambil", str(tmp_path), "../9"]) == 1


def test_ac_48_server_sibuk_bukan_tanpa_hasil(tmp_path, monkeypatch, capsys):
    busy = {"error": {"info": "Search is currently too busy."}}
    commons(monkeypatch, busy, [photo(1)])
    assert cli.main(["aset", "cari", str(tmp_path), "kopi"]) == 0
    commons(monkeypatch, *[busy] * 5)
    assert cli.main(["aset", "cari", str(tmp_path), "kopi"]) == 1
    assert "sedang tidak melayani" in capsys.readouterr().err


def test_ac_48_serah_menolak_gambar_tanpa_kredit(tmp_path, monkeypatch):
    project = tmp_path / "p"
    foto = project / "edit" / "adegan" / "assets" / "foto"
    foto.mkdir(parents=True)
    (foto / "asing.png").write_bytes(b"x")
    result = project / "edit" / "hasil.mp4"
    result.write_bytes(b"film")
    code = media.sha256(result)
    write_json(project / "edit" / "qc.json", {"lolos": True, "temuan": [], "sha256": code})
    write_json(project / "edit" / "render.json", {"rencana": "r"})
    write_json(edl.edl_path(project), {"potongan": []})
    write_json(project / "edit" / "inventaris.json", {"klip": {}})
    monkeypatch.setattr(serah.render, "plan_code", lambda p: "r")
    monkeypatch.setattr(serah.edl, "load", lambda p: read_json(edl.edl_path(p)))
    monkeypatch.setattr(serah.edl, "inventory", lambda p, plan: {})
    assert cli.main(["serah", str(project)]) == 1
    with pytest.raises(Gagal, match="asing.png"):
        serah.main(cli.build_parser().parse_args(["serah", str(project)]))


def test_ac_49_banding_tanpa_warna(tmp_path):
    red, blue = (np.full((480, 270, 3), c, np.uint8) for c in ((230, 160, 160), (30, 30, 200)))
    films = [clip(tmp_path / "a.mp4", [red] * 25), clip(tmp_path / "b.mp4", [blue] * 25)]
    target = tmp_path / "banding.png"
    assert banding_gaya.main([*map(str, films), "--hasil", str(target)]) == 0
    board = Image.open(target)
    wide, tall = banding_gaya.TILE
    assert board.mode == "L"
    assert board.size == (banding_gaya.MOMENTS * (wide + 4), 2 * (tall + 4))
    # Each row shows its own film.
    assert board.getpixel((wide // 2, tall // 2)) > board.getpixel((wide // 2, tall * 3 // 2)) + 60


def test_ac_25_gelap_sekejap_hanya_untuk_gaya_gelap(tmp_path):
    lit, dark = np.full((480, 270, 3), 90, np.uint8), np.zeros((480, 270, 3), np.uint8)
    film = clip(tmp_path / "padam.mp4", [lit] * 8 + [dark] * 2 + [lit] * 8 + [dark] * 6 + [lit] * 4)
    size = [270, 480]
    strict = [f["rincian"] for f in qc.picture(film, 25, size) if f["jenis"] == "frame hitam"]
    loose = [
        f["rincian"]
        for f in qc.picture(film, 25, size, dims=[(0, 99)])
        if f["jenis"] == "frame hitam"
    ]
    assert strict == ["2 frame", "6 frame"] and loose == ["6 frame"]


def test_ac_13_ribuan_terdengar_sebagai_kata():
    for planned in ("ada 11.000 foto", "ada 11 ribu foto dan 11.000 orang", "seribu ribu 12 foto"):
        for spoken in (planned, planned.replace("11.000", "11 ribu")):
            faults, _ = qc.speech(say(planned, 0.0), say(spoken, 0.0))
            assert [f for f in faults if f["jenis"] == "kata terpotong"] == [], (planned, spoken)
