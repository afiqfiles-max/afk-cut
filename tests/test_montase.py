"""The highlight looks: plans, what is seen, and the pictures themselves (AC-50 to AC-55)."""

import copy
from pathlib import Path

import cv2
import numpy as np
import pytest
from PIL import Image
from proyek import make, write_brief
from test_event import metronome, refused, scores

from afk_editor import ambang, edl, event, media, montase, orang, periksa, qc
from afk_editor.alat import Gagal, ffmpeg, write_json
from afk_editor.montase_alat import layar
from afk_editor.montase_alat.huruf import Type, shape

EVERY = [(style, kind) for style, look in montase.LOOKS.items() for kind in look.KINDS]
FACTS = "- Acara Uji: spanduk\n- Kota Uji: spanduk\n"


def shot_for(style: str, name: str) -> dict:
    """The least a plan must say to use this kind of shot."""
    kind = montase.LOOKS[style].KINDS[name]
    shot = {"jenis": name}
    if kind.asked:
        shot["judul"] = True
    for key in kind.needs:
        shot[key] = "ukiran.png" if key == "gambar" else "KATA"
    if kind.items[0]:
        shot["isi"] = [{"sumber": "B.mp4", "masuk": n * 0.4} for n in range(kind.items[1])]
    return shot


def plan_of(style: str, shots: list[dict], seconds=2.0) -> dict:
    cuts = [
        {"id": n + 1, "sumber": "A.mp4", "masuk": n * seconds, "keluar": (n + 1) * seconds}
        | {"alasan": "uji", "suara": "bisu", "shot": shot}
        for n, shot in enumerate(shots)
    ]
    return {
        "jenis": "event",
        "fps": 25,
        "ukuran": [270, 480],
        "montase": style,
        "judul": "ACARA\nUJI",
        "info": [],
        "potongan": cuts,
    }


@pytest.fixture
def montage(tmp_path):
    """An event of ten clips on a 120 BPM song, cut as a recap."""
    names = [f"C{n}.mp4" for n in range(10)]
    project = make(tmp_path / "acara", {name: ([], 8.0) for name in names}, real=False)
    scores(project)
    metronome(project / "lagu.wav")
    write_json(project / "edit" / "momen.json", {"momen": []})
    write_brief(project, Jenis="event", Musik="lagu.wav")
    (project / "edit" / "FAKTA.md").write_text(FACTS, encoding="utf-8")
    beats = [(2, "biasa"), (4, "lantai"), (1, "biasa"), (2, "biasa"), (3, "intim"), (4, "gelap")]
    cuts = [
        {"id": n + 1, "sumber": names[n], "masuk": 2.0, "keluar": 2.0 + size / 2}
        | {"alasan": "uji", "suara": "bisu", "shot": {"jenis": kind}}
        for n, (size, kind) in enumerate(beats)
    ]
    plan = {"jenis": "event", "fps": 25, "ukuran": [1080, 1920], "montase": "recap"}
    plan |= {"judul": "ACARA UJI", "info": ["KOTA UJI"], "potongan": cuts, "dibuang": []}
    write_json(edl.edl_path(project), plan | {"musik": {"berkas": "lagu.wav", "masuk": 0.4}})
    return project


@pytest.fixture(scope="module")
def footage(tmp_path_factory):
    """Two clips with one figure walking over a textured floor, and an old picture."""
    folder = tmp_path_factory.mktemp("rekaman")
    noise = np.random.default_rng(5).integers(60, 200, (36, 64, 3), np.uint8)
    floor = cv2.resize(noise, (640, 360), interpolation=cv2.INTER_CUBIC)
    for name in ("A.mp4", "B.mp4"):
        for n in range(150):
            image, x = floor.copy(), 240 + n
            cv2.ellipse(image, (x, 230), (45, 110), 0, 0, 360, (30, 30, 160), -1)
            cv2.circle(image, (x, 95), 30, (140, 170, 220), -1)
            cv2.imwrite(str(folder / f"{n:03d}.png"), image)
        ffmpeg(
            ["-framerate", 25, "-i", folder / "%03d.png", "-c:v", "libx264", "-preset"]
            + ["ultrafast", "-pix_fmt", "yuv420p", folder / name],
            "Fixture",
        )
    clips = {
        name: media.probe(folder / name) | {"sha256": name, "id": name[0]}
        for name in ("A.mp4", "B.mp4")
    }
    (folder / "edit" / "aset").mkdir(parents=True)
    page = Image.new("RGB", (300, 220), "white")
    page.paste((20, 20, 20), (60, 60, 240, 160))
    page.save(folder / "edit" / "aset" / "ukiran.png")
    return folder, clips


@pytest.fixture
def figure(monkeypatch):
    """The figure's outline from its colour, so the tests need no downloaded model."""

    def outline(image):
        blue, _, red = (image[..., n].astype(np.float32) for n in range(3))
        return (red - blue > 50).astype(np.float32)

    def cut_out(image):
        return cv2.resize(outline(image), (orang.SIDE, orang.SIDE))

    def lifted(image, quick=False):
        return np.dstack([image, (outline(image) * 255).astype(np.uint8)])

    monkeypatch.setattr(orang, "cut_out", cut_out)
    monkeypatch.setattr(orang, "lifted", lifted)


def drawn(footage, plan, number=0, frames=(2, 14, 40)):
    folder, clips = footage
    film, shots = montase.describe(folder, plan, clips, (None, {}))
    layar.setup(plan["ukuran"][0], True)
    return [montase.frame(film, shots[number], k) for k in frames]


# --- AC-50 ----------------------------------------------------------------------------------


@pytest.mark.parametrize("style,kind", EVERY)
def test_ac_50_tiap_shot_bisa_digambar(footage, figure, style, kind):
    shots = [shot_for(style, kind), shot_for(style, next(iter(montase.LOOKS[style].KINDS)))]
    plan = plan_of(style, shots)
    assert montase.shape(footage[0], plan | {"ukuran": [1080, 1920]}, footage[1]) == []
    for image in drawn(footage, plan):
        assert image.shape == (480, 270, 3)
        assert np.isfinite(image).all()
        assert image.std() > 0.01


def test_ac_50_rencana_contoh_lolos(montage):
    assert periksa.problems(montage) == []


@pytest.mark.parametrize(
    "shot,message",
    [
        ({"jenis": "neon"}, "tidak dikenal. Pilih dari"),
        ({"jenis": "biasa", "warna": "biru"}, "'warna' tidak dipakai"),
        ({"jenis": "biasa", "dari": [0.5, 0.5, 9, 0]}, "'dari' harus"),
        ({"jenis": "aksen"}, "'isi' harus daftar"),
        ({"jenis": ["biasa"]}, "tidak dikenal. Pilih dari"),
        ({"jenis": "aksen", "isi": [{"sumber": ["C7.mp4"]}] * 2}, "harus menyebut 'sumber'"),
        ({"jenis": "gelap", "terang": 0.8}, "'terang' tidak dipakai"),
        ({"jenis": "biasa", "keluar": "kiri"}, "harus sama dengan 'masuk'"),
        ({"jenis": "biasa", "keluar": "larut"}, "larut hanya ada di gaya perjalanan"),
    ],
)
def test_ac_50_isian_asing_ditolak(montage, shot, message):
    assert message in refused(montage, lambda p: p["potongan"][2].update(shot=shot))


@pytest.mark.parametrize(
    "change,message",
    [
        ({"montase": "balet"}, "montase"),
        ({"ukuran": [1920, 1080]}, "9:16"),
        ({"judul": ""}, "butuh 'judul'"),
    ],
)
def test_ac_50_rencana_asing_ditolak(montage, change, message):
    try:
        found = refused(montage, lambda p: p.update(change))
    except Gagal as error:
        found = str(error)
    assert message in found


def test_ac_50_shot_melewati_ujung_klip_ditolak(montage):
    items = [{"sumber": "C7.mp4", "masuk": 7.95}, {"sumber": "C8.mp4", "masuk": 1.0}]
    found = refused(
        montage, lambda p: p["potongan"][2].update(shot={"jenis": "aksen", "isi": items})
    )
    assert "C7.mp4 habis di" in found


def alone(style: str, shot: dict, **changes) -> str:
    """What the rules for looks say about one shot of two seconds."""
    plan = plan_of(style, [shot]) | {"ukuran": [1080, 1920]}
    plan["potongan"][0] |= changes
    clips = {name: {"durasi": 6.0, "fps": 25} for name in ("A.mp4", "B.mp4")}
    return "\n".join(montase.shape(Path("."), plan, clips) or montase.titles(plan))


@pytest.mark.parametrize(
    "style,shot,message",
    [
        ("kinetik", {"jenis": "gema", "jumlah_pose": 7.5}, "angka bulat"),
        ("konser", {"jenis": "akhir", "saat": 20}, "'saat' harus sebelum"),
        ("konser", {"jenis": "mekar", "saat": 2}, "'saat' harus sebelum"),
        ("konser", {"jenis": "akhir", "saat": 1.7}, "judul butuh paling sedikit"),
    ],
)
def test_ac_50_isian_yang_merusak_gambar_ditolak(style, shot, message):
    assert message in alone(style, shot)


def test_ac_50_larut_butuh_rekaman_dan_waktu():
    def said(first_end, second_length):
        plan = plan_of("perjalanan", [{"jenis": "biasa", "keluar": "larut"}, {"jenis": "awan"}])
        plan["ukuran"] = [1080, 1920]
        plan["potongan"][0] |= {"masuk": first_end - 2, "keluar": first_end}
        plan["potongan"][1] |= {"sumber": "B.mp4", "masuk": 0, "keluar": second_length}
        clips = {name: {"durasi": 6.0, "fps": 25} for name in ("A.mp4", "B.mp4")}
        return "\n".join(montase.shape(Path("."), plan, clips))

    assert said(5.0, 2) == ""
    assert "A.mp4 habis di" in said(5.8, 2)
    assert "larut butuh potongan berikutnya paling sedikit" in said(5.0, 0.4)


# --- AC-51 ----------------------------------------------------------------------------------


def test_ac_51_gambar_di_dalam_shot_ikut_dihitung(montage):
    items = [{"sumber": "C7.mp4", "masuk": 1.0}, {"sumber": "C0.mp4", "masuk": 2.2}]

    def edit(plan):
        plan["potongan"][2]["shot"] = {"jenis": "aksen", "isi": items}

    found = refused(montage, edit)
    assert "C0.mp4" in found
    assert "dua kali" in found
    items[1]["sumber"] = "C8.mp4"
    assert refused(montage, edit) == ""


def test_ac_51_momen_wajib_di_dalam_isi(montage):
    moment = {"nomor": 1, "sumber": "C7.mp4", "detik": 1.1, "cacat": []}
    write_json(montage / "edit" / "momen.json", {"momen": [moment]})
    write_brief(montage, Jenis="event", Musik="lagu.wav", **{"Momen wajib": "1"})
    assert "omen" in "\n".join(periksa.problems(montage))
    items = [{"sumber": "C7.mp4", "masuk": 1.0}, {"sumber": "C8.mp4", "masuk": 1.0}]
    assert (
        refused(montage, lambda p: p["potongan"][2].update(shot={"jenis": "aksen", "isi": items}))
        == ""
    )


@pytest.mark.parametrize("frames,items", [(15, 4), (13, 4), (25, 6), (9, 3)])
def test_ac_51_gambar_bergiliran_semua_tampil(footage, monkeypatch, frames, items):
    """What the rules count is what is drawn, frame by frame."""
    shot = {"jenis": "aksen", "isi": [{"sumber": "B.mp4", "masuk": n / 2} for n in range(items)]}
    plan = plan_of("recap", [shot], frames / 25)
    seen = []

    def record(item, t):
        seen.append(item["mulai"])
        return np.zeros((480, 270, 3), np.float32), None, 0

    monkeypatch.setattr(montase.recap.bahan, "record", record)
    drawn(footage, plan, 0, range(frames))
    counted = [p.start for p in montase.shown(plan) for _ in range(p.count)]
    assert seen == counted
    assert len(set(seen)) == items


def test_ac_51_terlalu_banyak_gambar_bergiliran():
    items = [{"sumber": "B.mp4", "masuk": n / 2} for n in range(6)]
    found = alone("recap", {"jenis": "aksen", "isi": items}, keluar=0.5)
    assert "6 gambar butuh paling sedikit" in found


def test_ac_51_tiga_panel_memakai_detik_di_sekitarnya():
    plan = plan_of("konser", [{"jenis": "biasa"}, {"jenis": "tiga"}])
    assert montase.shown(plan)[1].start == pytest.approx(2 - ambang.PANEL_APART)


def test_ac_51_laju_tidak_boleh_melepas_ucapan():
    shot = {"jenis": "dekat", "laju": [3, 0.5, 0.4]}
    assert "lepas dari ucapan" in alone("editorial", shot, suara="asli")


def test_ac_51_terjemahan_ikut_kecepatan(footage):
    shot = {"jenis": "dekat", "terjemahan": [[0.4, 1.6, "kalimat"]]}
    plan = plan_of("editorial", [shot])
    plan["potongan"][0]["efek"] = [{"jenis": "lambat", "kecepatan": 0.8}]
    _, shots = montase.describe(footage[0], plan, footage[1], (None, {}))
    assert shots[0]["baris"] == [[pytest.approx(0.5), pytest.approx(2.0), "kalimat"]]


def test_ac_51_terjemahan_tidak_dicocokkan_dengan_kata():
    """A translation follows its own times; the words it stands for are not on screen."""
    plan = plan_of("editorial", [{"jenis": "dekat", "terjemahan": [[0, 1, "kata"]]}] * 2)
    plan["potongan"][1]["shot"] = {"jenis": "dekat"}
    assert montase.translated(plan) == {0}
    words = [{"kata": "damai", "mulai": 1.0, "selesai": 1.4}]
    heard = [{"kata": "damai", "mulai": 1.4, "selesai": 1.8}]
    assert [f["jenis"] for f in qc.speech(words, heard)[0]] == ["subtitle meleset"]
    assert qc.speech([words[0] | {"tertulis": False}], heard)[0] == []


def together(plan, off=0.0):
    """The third shot follows the song: 0.4 s into it plus three seconds of film."""
    cut = plan["potongan"][2]
    cut["shot"]["bareng"] = True
    cut["masuk"] = 3.4 + off
    cut["keluar"] = 3.9 + off


def test_ac_51_nyanyian_ikut_lagu(montage):
    assert refused(montage, together) == ""
    assert "'bareng' harus mulai" in refused(montage, lambda p: together(p, 0.06))


def test_ac_51_beat_membawa_nyanyian(montage):
    refused(montage, together)
    plan = edl.load(montage)
    plan["potongan"][0]["keluar"] += 0.12
    assert montase.out_of_tune(plan)
    event.snap(montage, plan, edl.inventory(montage))
    assert montase.out_of_tune(plan) == []


# --- AC-52 ----------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "change,message",
    [
        ({"judul": "ACARA UJI YANG NAMANYA PANJANG SEKALI"}, "terlalu panjang"),
        ({"judul": "GALA BUDI 2031"}, "FAKTA.md"),
        ({"info": ["KOTA LAIN 1999"]}, "FAKTA.md"),
        ({"info": ["KOTA UJI", "KOTA UJI"]}, "tidak pernah tampil"),
        ({"info": ["KOTA\nUJI"]}, "terlalu banyak baris"),
        ({"judul": "ACARA\nUJI\nACARA\nUJI"}, "judul paling banyak"),
        ({"judul": "ACARA 中"}, "huruf '中' tidak ada di font"),
    ],
)
def test_ac_52_tulisan_ditolak(montage, change, message):
    assert message in refused(montage, lambda p: p.update(change))


def test_ac_52_judul_recap_sebelum_detik_4(montage):
    found = refused(montage, lambda p: p["potongan"][1].update(shot={"jenis": "biasa"}))
    assert "paling lambat detik 4" in found


def test_ac_52_judul_yang_lolos_utuh():
    """A title that passes ends inside its own picture and inside the screen."""
    layar.setup(1080, False)
    for look in montase.LOOKS.values():
        for kind in look.KINDS.values():
            for setting in kind.title:
                picture = shape("ACARA", setting)
                edges = [picture[0], picture[-1], picture[:, 0], picture[:, -1]]
                assert max(edge.max() for edge in edges) == 0
                seen = np.flatnonzero(picture.max(axis=0) > 0.5)
                assert seen[-1] - seen[0] <= setting.width + 4


def test_ac_52_terjemahan_kepanjangan_ditolak(tmp_path, footage):
    shot = {"jenis": "dekat", "terjemahan": [[0, 2, "kata " * 30]]}
    plan = plan_of("editorial", [shot])
    assert "terlalu panjang" in "\n".join(montase.texts(tmp_path, plan, footage[1]))


def test_ac_52_judul_di_lantai_boleh_disapu(footage, figure):
    plan = plan_of("recap", [{"jenis": "lantai", "keluar": "kanan"}])
    assert drawn(footage, plan)[2].std() > 0.01


def test_ac_52_judul_recap_terbawa_keluar_ditolak(footage, figure):
    plan = plan_of("recap", [{"jenis": "lantai", "letak": [300, 1000]}])
    plan["judul"] = "ACARA PANJANG"
    with pytest.raises(Gagal, match="letak"):
        drawn(footage, plan)


# --- AC-53 ----------------------------------------------------------------------------------


@pytest.mark.parametrize("every,faulty", [(2, True), (5, False)])
def test_ac_53_kedip(tmp_path, every, faulty):
    """Turning every 2 frames is six flashes a second; every 5 frames is two and a half."""
    film = tmp_path / "kedip.mp4"
    ffmpeg(
        ["-f", "lavfi", "-i", "color=c=white:s=270x480:r=25", "-t", 3, "-vf"]
        + [f"drawbox=t=fill:c=black:enable='mod(floor(n/{every}),2)'", "-c:v", "libx264", film],
        "Fixture",
    )
    assert bool(qc.strobe(film, [270, 480])) is faulty


@pytest.mark.parametrize("each,faulty", [(4, True), (9, False)])
def test_ac_53_dua_belahan_bertukar_dan_menanjak(tmp_path, each, faulty):
    """Halves trading places, each change spread over two frames: the average never moves."""
    for n in range(75):
        turn, step = divmod(n, each)
        level = 0 if turn % 2 else 1
        level = 0.5 if step == 0 else level
        image = np.zeros((480, 270, 3), np.uint8)
        image[:, :135], image[:, 135:] = 190 * level, 190 * (1 - level)
        cv2.imwrite(str(tmp_path / f"{n:03d}.png"), image)
    film = tmp_path / "belahan.mp4"
    ffmpeg(["-framerate", 25, "-i", tmp_path / "%03d.png", "-c:v", "libx264", film], "Fixture")
    assert bool(qc.strobe(film, [270, 480])) is faulty


# --- AC-54 ----------------------------------------------------------------------------------


def travel(one: np.ndarray, two: np.ndarray) -> float:
    grey = [cv2.cvtColor(i.astype(np.float32), cv2.COLOR_BGR2GRAY) for i in (one, two)]
    return cv2.phaseCorrelate(*grey, cv2.createHanningWindow(grey[0].shape[::-1], cv2.CV_32F))[0][0]


def test_ac_54_sapuan_diteruskan_searah(footage, figure):
    plan = plan_of("recap", [{"jenis": "biasa"}, {"jenis": "biasa"}])
    plan["potongan"][0]["shot"]["keluar"] = plan["potongan"][1]["shot"]["masuk"] = "kanan"
    leaving = drawn(footage, plan, 0, (45, 46))
    entering = drawn(footage, plan, 1, (3, 4))
    ways = travel(*leaving), travel(*entering)
    assert ways[0] * ways[1] > 0


def detail(image: np.ndarray, axis: int) -> float:
    return float(np.abs(np.diff(image.mean(axis=2), axis=axis)).mean())


def test_ac_54_sapuan_kabur_searah_gerak(footage, figure):
    plan = plan_of("recap", [{"jenis": "biasa", "keluar": "kanan"}])
    plan["potongan"].append(copy.deepcopy(plan["potongan"][0]))
    still, fast = drawn(footage, plan, 0, (25, 49))
    assert detail(fast, 1) < 0.5 * detail(still, 1)


def test_ac_54_tanpa_jejak_bertingkat():
    """A bright bar thrown across the screen leaves a slope, not a row of bars."""
    layar.setup(270, True)
    bar = np.zeros((480, 270, 4), np.float32)
    bar[:, 20:24] = 1

    def move(t):
        return np.float32([[1, 0, 4000 * t], [0, 1, 0], [0, 0, 1]])

    row = layar.carry(bar, move, 0.02)[240, :, 3]
    peaks = (row[1:-1] > row[:-2] + 1e-3) & (row[1:-1] >= row[2:] + 1e-3)
    assert row.max() > 0
    assert peaks.sum() <= 1


# --- AC-55 ----------------------------------------------------------------------------------


def test_ac_55_panduan_memuat_semua_shot():
    """The guide is what an agent chooses from, so a shot missing there does not exist."""
    guide = Path("skill/afk-editor/references/montase.md").read_text(encoding="utf-8")
    for style, kind in EVERY:
        assert f"`{style}`" in guide
        assert f"`{kind}`" in guide


def test_ac_55_huruf_tiap_gaya_ada():
    layar.setup(270, True)
    fonts = {t.font for s in montase.LOOKS.values() for k in s.KINDS.values() for t in k.title}
    for font in fonts:
        assert shape("UJI", Type(font, 100, 900)).max() > 0.9


def test_ac_30_gambar_diam_diganti_ikut_terbaca(footage):
    plan = plan_of("editorial", [{"jenis": "ukiran", "gambar": "ukiran.png"}])
    assert montase.pictures(footage[0], plan) == [footage[0] / "edit" / "aset" / "ukiran.png"]


def test_ac_30_satu_shot_diubah_yang_lain_tetap(footage):
    plan = plan_of("majalah", [{"jenis": "zum"}, {"jenis": "zum"}])
    _, before = montase.describe(footage[0], plan, footage[1], (None, {}))
    plan["potongan"][1]["shot"]["terang"] = 0.8
    _, after = montase.describe(footage[0], plan, footage[1], (None, {}))
    assert before[0] == after[0]
    assert before[1] != after[1]
