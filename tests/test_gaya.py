import re
from pathlib import Path

import pytest
from fixture import clip, moving_crops, photo, shots
from PIL import Image, ImageDraw

from afk_editor import cli, gaya, lembar, media, potongan
from afk_editor.alat import ffmpeg, read_json

LENGTHS = [0.6, 1.2, 0.8, 2.0, 1.0, 0.4, 1.6] * 3


def scan(path):
    return potongan.scan(path, media.probe(path))


def test_ac_09_dua_puluh_hard_cut(tmp_path):
    truth = shots(tmp_path / "uji.mp4", LENGTHS)
    assert len(truth) == 20
    cuts, soft = potongan.cuts_and_transitions(scan(tmp_path / "uji.mp4"))
    hits = [t for t in truth if any(abs(t - c) <= 2 for c in cuts)]
    assert len(hits) >= 18, (truth, cuts)
    assert len(cuts) <= 22


def _still_pair(tmp_path, graph, name, seconds=6):
    a, b = photo(tmp_path / "a.png", 1), photo(tmp_path / "b.png", 9)
    ffmpeg(
        ["-loop", 1, "-t", 3.5, "-r", 25, "-i", a, "-loop", 1, "-t", 3.5, "-r", 25, "-i", b]
        + ["-filter_complex", graph, "-map", "[v]", "-t", seconds]
        + ["-c:v", "libx264", "-pix_fmt", "yuv420p", tmp_path / name],
        "Fixture",
    )
    return scan(tmp_path / name)


def test_transisi_larut_bukan_hard_cut(tmp_path):
    seen = _still_pair(tmp_path, "[0][1]xfade=fade:duration=0.8:offset=2[v]", "larut.mp4", 5)
    cuts, soft = potongan.cuts_and_transitions(seen)
    assert cuts == [] and len(soft) == 1
    assert soft[0] / 25 == pytest.approx(2.4, abs=0.4)


def test_zoom_terhitung_sekali_dan_gambar_diam_nol(tmp_path):
    zoom = "[0]scale=2560:-2,zoompan=z='if(between(on,25,50),1+(on-25)*0.008,if(gt(on,50),1.2,1))'"
    zoom += ":x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=1:s=1280x720:fps=25[v]"
    assert len(potongan.zooms(_still_pair(tmp_path, zoom, "zoom.mp4", 3))) == 1
    assert potongan.zooms(_still_pair(tmp_path, "[0]null[v]", "diam.mp4", 3)) == []


def test_teks_ditemukan_di_bawah(tmp_path):
    base = Image.open(photo(tmp_path / "foto.png")).point(lambda v: v // 2)
    ImageDraw.Draw(base).text(
        (640, 600), "Halo semua apa kabar", "white", lembar.font(54), "mm",
        stroke_width=4, stroke_fill="black",
    )  # fmt: skip
    base.save(tmp_path / "teks.png")
    ffmpeg(
        ["-loop", 1, "-i", tmp_path / "teks.png", "-t", 2, "-r", 25, "-pix_fmt", "yuv420p"]
        + [tmp_path / "teks.mp4"],
        "Fixture",
    )
    result = gaya.teks.measure(scan(tmp_path / "teks.mp4")["looks"])
    assert result["teks_porsi"] > 0.7
    assert 0.78 < result["teks_posisi"] < 0.9
    assert 12 <= result["teks_huruf"] <= 32


def test_ac_08_profil_memuat_semua_ukuran(tmp_path, afk_home, capsys):
    a, b = clip(tmp_path / "satu.mp4", seconds=3), tmp_path / "dua.mp4"
    shots(b, [1, 1, 1])
    assert cli.main(["gaya", "buat", "Tes Gaya", str(a), str(b)]) == 0
    profile = read_json(afk_home / "profil" / "Tes Gaya" / "profil.json")
    assert set(profile["ukuran"]) == set(gaya.LABELS)
    assert profile["jumlah_video"] == 2
    assert profile["ukuran"]["loudness"] is not None
    assert list((afk_home / "profil" / "Tes Gaya" / "lembar").glob("*.jpg"))


def test_ac_10_referensi_proyek_menimpa_profil(tmp_path, afk_home):
    slow, fast = clip(tmp_path / "lambat.mp4", seconds=4), tmp_path / "cepat.mp4"
    shots(fast, [0.5] * 6)
    cli.main(["gaya", "buat", "dasar", str(slow)])
    project = tmp_path / "proyek"
    project.mkdir()
    assert cli.main(["gaya", "gabung", str(project), "dasar", "--referensi", str(fast)]) == 0
    values = read_json(project / "edit" / "gaya.json")["ukuran"]
    assert values["shot_median"]["nilai"] == pytest.approx(0.5, abs=0.05)
    assert values["shot_median"]["sumber"] == "referensi cepat.mp4"
    # The reference is silent, so the profile keeps its loudness.
    assert values["loudness"]["sumber"] == "profil dasar"
    assert all(v["sumber"] for v in values.values())


def test_ac_09_jump_cut_sudut_sama(tmp_path):
    """Same framing, head-sized shift: the usual talking-head cut."""
    boxes = [(200 + 30 * (shot % 2) + frame % 2, 100) for shot in range(8) for frame in range(20)]
    cuts, soft = potongan.cuts_and_transitions(scan(moving_crops(tmp_path / "jump.mp4", boxes)))
    assert cuts == [20 * n for n in range(1, 8)] and soft == []


def test_ac_09_montage_cepat_saat_kamera_bergerak(tmp_path):
    """Short shots that all pan hard: the picture change alone hardly stands out."""
    colours = [(1.2, 0.6, 0.4), (0.4, 0.9, 1.2), (0.9, 1.2, 0.4), (0.7, 0.5, 1.2)]
    boxes = [(frame * 23 % 600, 100) for frame in range(96)]
    video = moving_crops(tmp_path / "m.mp4", boxes, tint=lambda n: colours[n // 8 % 4])
    cuts, soft = potongan.cuts_and_transitions(scan(video))
    assert soft == [] and [c for c in cuts if c % 8 == 0] == list(range(8, 96, 8))


@pytest.mark.parametrize("source,fps", [(24, 60), (12, 30), (8, 25)])
def test_frame_berulang_bukan_transisi(tmp_path, source, fps):
    boxes = [(int(k * source / fps) * 6 % 600, 100) for k in range(fps * 3)]
    cuts, soft = potongan.cuts_and_transitions(scan(moving_crops(tmp_path / "pan.mp4", boxes, fps)))
    assert cuts + soft == []


def test_lembar_profil_lama_dibersihkan(tmp_path, afk_home):
    video = tmp_path / "a.mp4"
    shots(video, [0.4] * 32)
    cli.main(["gaya", "buat", "x", str(video), str(video)])
    folder = afk_home / "profil" / "x" / "lembar"
    assert len(list(folder.glob("*.jpg"))) == 2
    cli.main(["gaya", "buat", "x", str(video)])
    assert len(list(folder.glob("*.jpg"))) == 1


@pytest.mark.nyata
@pytest.mark.parametrize("kind", ["talking-head", "motion-graphic", "event"])
def test_ac_34_catatan_gaya_punya_bukti(kind):
    note = Path.home() / ".afk-editor" / "profil" / kind / "catatan.md"
    text = note.read_text(encoding="utf-8")
    recurring, rest = text.split("## Pola berulang")[1].split("## Muncul sekali")
    names = dict(re.findall(r"^\| ([A-Z]{2}\d\d) \|.*\| (.+?) \|$", rest, re.M))
    lines = [x for x in recurring.splitlines() if x.startswith("- ") or re.match(r"\*\*.+\*\*:", x)]
    assert len(lines) >= 10
    for line in lines:
        codes = re.findall(r"\b[A-Z]{2}\d\d\b", line)
        assert codes and all(names[c].strip() for c in codes), line
        assert re.search(r"\b\d:\d\d", line), line
