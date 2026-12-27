import numpy as np
import pytest
from fixture import clip, mixed_folder

from afk_editor import baca, cli, media, transkrip
from afk_editor.alat import ffmpeg, read_json, write_json


@pytest.fixture(scope="module")
def footage(tmp_path_factory):
    return mixed_folder(tmp_path_factory.mktemp("folder dengan spasi"))


@pytest.fixture(autouse=True)
def fake_speech(monkeypatch):
    calls = []

    def recognise(samples, language, names):
        calls.append(len(samples))
        return [{"kata": "halo", "mulai": 0.1, "selesai": 0.5}]

    monkeypatch.setattr(transkrip, "speech_pieces", lambda samples: [(0.5, 1.5)])
    monkeypatch.setattr(transkrip.transcribe, "__defaults__", (None, None, recognise))
    return calls


def test_ac_03_folder_campuran(footage):
    hashes = {p: media.sha256(p) for p in footage.iterdir() if p.is_file()}
    assert cli.main(["baca", str(footage)]) == 0
    index = read_json(footage / "edit" / "inventaris.json")
    assert set(index["klip"]) == {
        "datar 1.mp4", "tegak.mp4", "bisu.mp4", "日本 klip.mov", "hp.mp4",
    }  # fmt: skip
    assert list(index["gagal"]) == ["rusak.mp4"]
    assert "Salin ulang" in index["gagal"]["rusak.mp4"]
    assert index["klip"]["tegak.mp4"]["orientasi"] == "tegak"
    assert index["klip"]["hp.mp4"]["fps_berubah"]
    assert not index["klip"]["datar 1.mp4"]["fps_berubah"]
    assert "tanpa suara" in index["klip"]["bisu.mp4"]["masalah"]
    assert index["lembar"]
    # AC-05: reading leaves every source byte-identical
    assert hashes == {p: media.sha256(p) for p in hashes}


def test_ec_02_proxy_vfr_jadi_tetap(footage):
    cli.main(["baca", str(footage)])
    entry = read_json(footage / "edit" / "inventaris.json")["klip"]["hp.mp4"]
    proxy = media.probe(footage / "edit" / "proxy" / f"{entry['id']}.mp4")
    assert not proxy["fps_berubah"]
    assert proxy["durasi"] == pytest.approx(4, abs=0.1)


def test_ac_04_tidak_dibuat_ulang(tmp_path, fake_speech):
    clip(tmp_path / "a.mp4", seconds=2)
    assert cli.main(["baca", str(tmp_path)]) == 0
    made = {p: p.stat().st_mtime_ns for p in (tmp_path / "edit").rglob("*.*")}
    calls = len(fake_speech)
    assert cli.main(["baca", str(tmp_path)]) == 0
    assert len(fake_speech) == calls == 1
    for path, stamp in made.items():
        if path.parent.name in ("proxy", "transkrip", "lembar"):
            assert path.stat().st_mtime_ns == stamp, path
    clip(tmp_path / "a.mp4", seconds=3)
    assert cli.main(["baca", str(tmp_path)]) == 0
    assert len(fake_speech) == 2


def test_ec_01_folder_kosong(tmp_path, capsys):
    assert cli.main(["baca", str(tmp_path)]) == 1
    message = capsys.readouterr().err
    assert str(tmp_path) in message and "MP4" in message


def test_ec_08_disk_kurang(tmp_path, monkeypatch, capsys):
    clip(tmp_path / "a.mp4", seconds=1)
    monkeypatch.setattr(baca.shutil, "disk_usage", lambda p: type("U", (), {"free": 10}))
    assert cli.main(["baca", str(tmp_path)]) == 1
    assert "Kosongkan" in capsys.readouterr().err
    assert not (tmp_path / "edit").exists()


def test_ec_09_lanjut_setelah_mati(tmp_path, monkeypatch, fake_speech):
    clip(tmp_path / "a.mp4", seconds=1)
    clip(tmp_path / "b.mp4", seconds=1)
    real = baca.make_proxy

    def die_on_b(source, info, target):
        if source.name == "b.mp4":
            raise KeyboardInterrupt
        real(source, info, target)

    monkeypatch.setattr(baca, "make_proxy", die_on_b)
    with pytest.raises(KeyboardInterrupt):
        cli.main(["baca", str(tmp_path)])
    monkeypatch.setattr(baca, "make_proxy", real)
    assert cli.main(["baca", str(tmp_path)]) == 0
    assert len(fake_speech) == 2


def test_ec_05_teks_tanpa_bunyi_dan_bunyi_tanpa_kata():
    rate = media.AUDIO_RATE
    tone = 0.3 * np.sin(np.arange(rate) * 0.2).astype(np.float32)
    quiet = np.zeros(rate, np.float32)
    samples = np.concatenate([tone, quiet, tone, quiet])

    def recognise(part, language, names):
        return [
            {"kata": "ada", "mulai": 0.0, "selesai": 0.9},
            {"kata": "karangan", "mulai": 1.2, "selesai": 1.8},
        ]

    result = transkrip.transcribe(samples, "id", pieces=[(0.0, 4.0)], recognise=recognise)
    assert result["bagian"][0]["teks"] == "ada"
    assert result["teks_tanpa_bunyi"][0]["kata"] == "karangan"
    assert result["bunyi_tanpa_kata"][0]["mulai"] == pytest.approx(2.0, abs=0.05)


def test_ac_03_suara_lebih_panjang_dari_gambar(tmp_path):
    ffmpeg(
        ["-f", "lavfi", "-t", 2, "-i", "testsrc2=s=320x180:r=25", "-f", "lavfi", "-t", 9]
        + ["-i", "sine=f=440", "-c:v", "libx264", "-preset", "ultrafast", tmp_path / "a.mp4"],
        "Fixture",
    )
    clip(tmp_path / "b.mp4", seconds=2)
    assert cli.main(["baca", str(tmp_path)]) == 0
    index = read_json(tmp_path / "edit" / "inventaris.json")
    assert index["lembar"] and index["klip"]["a.mp4"]["durasi"] == pytest.approx(2, abs=0.1)
    assert "lebih panjang dari gambar" in index["klip"]["a.mp4"]["masalah"][0]


def test_ec_09_lembar_dibuat_ulang_setelah_mati(tmp_path, monkeypatch):
    clip(tmp_path / "a.mp4", seconds=1)
    cli.main(["baca", str(tmp_path)])
    clip(tmp_path / "b.mp4", seconds=1)
    real = baca.make_sheets

    def die(*_):
        raise KeyboardInterrupt

    monkeypatch.setattr(baca, "make_sheets", die)
    with pytest.raises(KeyboardInterrupt):
        cli.main(["baca", str(tmp_path)])
    monkeypatch.setattr(baca, "make_sheets", real)
    cli.main(["baca", str(tmp_path)])
    index = read_json(tmp_path / "edit" / "inventaris.json")
    assert set(index["tanda_lembar"]) == {"a.mp4", "b.mp4"}


def test_ec_09_proxy_disimpan_sebelum_transkrip(tmp_path, monkeypatch):
    clip(tmp_path / "a.mp4", seconds=1)
    made = []
    real_proxy, real_speech = baca.make_proxy, baca.read_speech
    monkeypatch.setattr(baca, "make_proxy", lambda *a: (made.append(1), real_proxy(*a)))

    def die(*_):
        raise KeyboardInterrupt

    monkeypatch.setattr(baca, "read_speech", die)
    with pytest.raises(KeyboardInterrupt):
        cli.main(["baca", str(tmp_path)])
    monkeypatch.setattr(baca, "read_speech", real_speech)
    assert cli.main(["baca", str(tmp_path)]) == 0
    assert len(made) == 1


def test_baca_tanpa_laptop_json_berhenti_di_awal(tmp_path, afk_home):
    clip(tmp_path / "a.mp4", seconds=1)
    (afk_home / "laptop.json").unlink()
    assert cli.main(["baca", str(tmp_path)]) == 1
    assert not (tmp_path / "edit" / "proxy").exists()


def test_ec_03_hdr_hanya_bertanda_transfer(tmp_path):
    clip(tmp_path / "hlg.mp4", seconds=1, extra=("-vf", "setparams=color_trc=arib-std-b67"))
    assert cli.main(["baca", str(tmp_path)]) == 0
    entry = read_json(tmp_path / "edit" / "inventaris.json")["klip"]["hlg.mp4"]
    assert entry["hdr"] == "HDR HLG"


def said(*words):
    return [{"kata": k, "mulai": a, "selesai": b} for k, a, b in words]


def test_ec_05_potongan_pendek_didengar_bersama():
    # Whisper invents a sentence for a piece of a second, so neighbours are heard together
    lengths = []

    def recognise(samples, language, names):
        lengths.append(len(samples) / media.AUDIO_RATE)
        return said(("Saya", 0.1, 0.6), ("tinggal", 1.6, 2.2), ("di", 3.1, 3.5))

    samples = np.random.default_rng(1).normal(0, 0.1, media.AUDIO_RATE * 4).astype(np.float32)
    pieces = [(0.0, 1.0), (1.5, 2.5), (3.0, 4.0)]
    levels_apart = samples.copy()
    for a, b in ((1.0, 1.5), (2.5, 3.0)):
        levels_apart[int(a * media.AUDIO_RATE) : int(b * media.AUDIO_RATE)] = 0
    result = transkrip.transcribe(levels_apart, "id", pieces=pieces, recognise=recognise)
    assert lengths == [4.0]
    assert [p["teks"] for p in result["bagian"]] == ["Saya", "tinggal", "di"]
    assert [p["mulai"] for p in result["bagian"]] == [0.0, 1.5, 3.0]


def test_ec_05_potongan_panjang_tidak_digabung():
    pieces = [(0.0, 12.0), (13.0, 24.0), (25.0, 26.0)]
    assert transkrip.stretches(pieces) == [pieces[:1], pieces[1:]]
    assert transkrip.stretches([(0.0, 9.0), (9.5, 30.0)]) == [[(0.0, 9.0)], [(9.5, 30.0)]]
    assert transkrip.stretches([]) == []


@pytest.mark.parametrize(
    ("again", "texts"),
    [("Nama saya", ["Nama saya", "Nama saya"]), ("Terima kasih telah menonton!", ["Nama saya"])],
)
def test_ac_11_ulangan_yang_terlewat_didengar_lagi(again, texts):
    def recognise(samples, language, names):
        whole = len(samples) > 3 * media.AUDIO_RATE
        return said(("Nama saya" if whole else again, 0.2, 1.8))

    samples = np.random.default_rng(1).normal(0, 0.1, media.AUDIO_RATE * 5).astype(np.float32)
    samples[2 * media.AUDIO_RATE : 3 * media.AUDIO_RATE] = 0
    result = transkrip.transcribe(
        samples, "id", pieces=[(0.0, 2.0), (3.0, 5.0)], recognise=recognise
    )
    assert [p["teks"] for p in result["bagian"]] == texts
    # What is not trusted stays visible as sound without words
    assert bool(result["bunyi_tanpa_kata"]) == (len(texts) == 1)


# A lying-down clip: its left edge is red, so the right turn puts red on top.
LYING = "drawbox=x=0:y=0:w=iw/4:h=ih:color=red:t=fill"


def lying(path, size="640x360", **options):
    return clip(path, seconds=1, size=size, color="blue", extra=("-vf", LYING), **options)


def is_red(pixel):
    return pixel[0] > 150 and pixel[2] < 100


def test_ac_03_piksel_lonjong_ditampilkan_benar(tmp_path):
    clip(tmp_path / "sony.mp4", seconds=1, size="1440x1080", extra=("-vf", "setsar=4/3"))
    clip(tmp_path / "biasa.mp4", seconds=1)
    assert cli.main(["baca", str(tmp_path)]) == 0
    clips = read_json(tmp_path / "edit" / "inventaris.json")["klip"]
    assert clips["sony.mp4"]["ukuran"] == [1920, 1080]
    assert "piksel lonjong, ditampilkan 1920x1080" in clips["sony.mp4"]["masalah"]
    assert not clips["biasa.mp4"]["lonjong"]
    proxy = media.probe(tmp_path / "edit" / "proxy" / f"{clips['sony.mp4']['id']}.mp4")
    width, height = proxy["ukuran"]
    assert not proxy["lonjong"] and width / height == pytest.approx(16 / 9, abs=0.01)


@pytest.mark.parametrize(
    ("direction", "size", "red", "blue"),
    [
        ("kanan", [360, 640], (10, 180), (630, 180)),
        ("kiri", [360, 640], (630, 180), (10, 180)),
        ("balik", [640, 360], (180, 630), (180, 10)),
    ],
)
def test_ac_03_klip_rebah_ditegakkan(tmp_path, direction, size, red, blue):
    lying(tmp_path / "MAH1.mp4")
    lying(tmp_path / "lain.mp4")
    before = media.sha256(tmp_path / "MAH1.mp4")
    assert cli.main(["baca", str(tmp_path), "--putar", direction, "mah*.mp4"]) == 0
    clips = read_json(tmp_path / "edit" / "inventaris.json")["klip"]
    assert clips["MAH1.mp4"]["ukuran"] == size
    assert clips["lain.mp4"]["ukuran"] == [640, 360]
    frame = media.frame_at(tmp_path / "edit/proxy" / f"{clips['MAH1.mp4']['id']}.mp4", 0.5, *size)
    assert is_red(frame[red]) and not is_red(frame[blue])
    assert media.sha256(tmp_path / "MAH1.mp4") == before


def test_ac_04_putaran_diingat_dan_transkrip_tetap(tmp_path, fake_speech):
    lying(tmp_path / "a.mp4")
    cli.main(["baca", str(tmp_path)])
    index = tmp_path / "edit" / "inventaris.json"
    words = tmp_path / "edit/transkrip" / f"{read_json(index)['klip']['a.mp4']['id']}.json"
    stamp = words.stat().st_mtime_ns
    cli.main(["baca", str(tmp_path), "--putar", "kanan", "a.mp4"])
    proxy = tmp_path / "edit/proxy" / f"{read_json(index)['klip']['a.mp4']['id']}.mp4"
    made = proxy.stat().st_mtime_ns
    cli.main(["baca", str(tmp_path)])
    assert read_json(index)["klip"]["a.mp4"]["putar"] == "kanan"
    assert proxy.stat().st_mtime_ns == made and words.stat().st_mtime_ns == stamp
    cli.main(["baca", str(tmp_path), "--putar", "tidak", "a.mp4"])
    assert read_json(index)["klip"]["a.mp4"]["ukuran"] == [640, 360]
    assert len(fake_speech) == 1


@pytest.mark.parametrize("stop_at", ["score_picture", "score_sound", "read_speech"])
def test_ac_04_putaran_terhenti_tidak_menyisakan_proxy_lain_arah(tmp_path, monkeypatch, stop_at):
    lying(tmp_path / "a.mp4")
    cli.main(["baca", str(tmp_path)])

    def stopped(*args, **options):
        raise KeyboardInterrupt

    with monkeypatch.context() as patch:
        patch.setattr(baca, stop_at, stopped)
        with pytest.raises(KeyboardInterrupt):
            cli.main(["baca", str(tmp_path), "--putar", "kanan", "a.mp4"])
    assert cli.main(["baca", str(tmp_path)]) == 0
    entry = read_json(tmp_path / "edit" / "inventaris.json")["klip"]["a.mp4"]
    proxy = media.probe(tmp_path / "edit/proxy" / f"{entry['id']}.mp4")
    assert proxy["orientasi"] == entry["orientasi"]


@pytest.mark.parametrize("pattern", ["MAH*.mp4", "mah [1].mp4", "kamera 1/mah [1].mp4"])
def test_putar_menemukan_klip_di_subfolder_dan_nama_berkurung(pattern):
    names = ["kamera 1/MAH [1].mp4", "lain.mp4"]
    assert baca.wanted_turns([["kiri", pattern]], names) == {names[0]: "kiri"}


def test_ac_04_inventaris_lama_tanpa_catatan_piksel(tmp_path, fake_speech):
    clip(tmp_path / "a.mp4", seconds=1)
    clip(tmp_path / "sony.mp4", seconds=1, size="1440x1080", extra=("-vf", "setsar=4/3"))
    cli.main(["baca", str(tmp_path)])
    index = tmp_path / "edit" / "inventaris.json"
    old = read_json(index)
    for entry in old["klip"].values():
        del entry["lonjong"]
    old["klip"]["sony.mp4"]["ukuran"] = [1440, 1080]
    write_json(index, old)
    stamps = {p.name: p.stat().st_mtime_ns for p in (tmp_path / "edit/proxy").glob("*.mp4")}
    cli.main(["baca", str(tmp_path)])
    clips = read_json(index)["klip"]
    assert clips["sony.mp4"]["ukuran"] == [1920, 1080]
    now = {p.name: p.stat().st_mtime_ns for p in (tmp_path / "edit/proxy").glob("*.mp4")}
    changed = {name for name in now if now[name] != stamps[name]}
    assert changed == {f"{clips['sony.mp4']['id']}.mp4"}
    assert len(fake_speech) == 2


@pytest.mark.parametrize("words", [["miring", "a.mp4"], ["kanan"], ["kanan", "tidak-ada.mp4"]])
def test_putar_yang_salah_ditolak(tmp_path, words, capsys):
    clip(tmp_path / "a.mp4", seconds=1)
    assert cli.main(["baca", str(tmp_path), "--putar", *words]) == 1
    assert capsys.readouterr().err.strip()
