"""The dynamic look: big words behind the head (AC-35) and a camera that flows (AC-36)."""

import copy

import cv2
import numpy as np
import pytest
from fixture import moving_crops
from proyek import make, say, write_brief

from afk_editor import ambang, dinamis, edl, gaya, media, orang, periksa, qc, tumpukan
from afk_editor.alat import Gagal

WORDS = say("rumah ini tidak akan lama di pasaran", 0.2)
LATER = say("hubungi saya hari ini", 4.0)
SMALL = [216, 384]


def cut(ident, start, end, **more):
    return {
        "id": ident,
        "sumber": "a.mp4",
        "masuk": start,
        "keluar": end,
        "alasan": "pembicara menatap kamera",
        "suara": "asli",
        "efek": [],
    } | more


def plan_of(cuts, stacks=(), size=(1080, 1920), fps=60):
    return {
        "jenis": "talking head",
        "fps": fps,
        "ukuran": list(size),
        "gaya_gambar": "dinamis",
        "potongan": cuts,
        "teks_besar": [list(map(list, s)) for s in stacks],
        "dibuang": [],
    }


@pytest.fixture
def project(tmp_path):
    return make(tmp_path / "p", {"a.mp4": ([*WORDS, *LATER], 6.0)}, real=False)


def groups_of(project, plan):
    return tumpukan.match(plan, edl.spoken(project, plan, edl.inventory(project)), "")


def whole(*stacks):
    return plan_of([cut(1, 0.0, 6.0)], stacks)


def test_ac_35_kata_besar_ikut_waktu_ucapan(project):
    plan = whole([("rumah ini", "biasa"), ("tidak akan", "kuas"), ("lama", "kunci")])
    groups, wrong = groups_of(project, plan)
    assert not wrong
    assert [i["mulai"] for i in groups[0]["isi"]] == [0.2, 0.9, 1.6]
    assert groups[0]["isi"][2]["teks"] == "LAMA"


def test_ac_35_teks_yang_tidak_diucapkan_ditolak(project):
    wrong = periksa.problems(project, whole([("rumah murah", "kunci")]))
    assert any("'rumah murah' tidak ditemukan di ucapan" in w for w in wrong)


def test_ac_35_teks_melewati_sambungan_ditolak(project):
    stacks = [[("lama di", "biasa"), ("pasaran", "kunci")]]
    plan = plan_of([cut(1, 0.0, 1.925), cut(2, 1.925, 6.0)], stacks)
    wrong = periksa.problems(project, plan)
    assert any("melewati sambungan gambar" in w for w in wrong), wrong
    plan = whole(*stacks)
    plan["potongan"][0]["jeda_sengaja"] = "uji"
    assert periksa.problems(project, plan) == []


def test_ac_35_gaya_tak_dikenal_dan_bentuk_salah(project):
    assert any("pelangi" in w for w in periksa.problems(project, whole([("lama", "pelangi")])))
    assert any("teks_besar" in w for w in edl.misshapen(whole() | {"teks_besar": [["lama"]]}))
    assert any("gaya_gambar" in w for w in edl.misshapen(whole() | {"gaya_gambar": "heboh"}))


def spec_of(project, plan, n=0):
    groups, _ = groups_of(project, plan)
    clips = edl.inventory(project)
    clips["a.mp4"]["sha256"] = "x"
    return dinamis.describe(project, plan, clips, (None, {}), groups)[n]


class Standing:
    """A speaker who never moves, with the head at the given top."""

    def __init__(self, top):
        self.spot, self.tall = np.array([540.0, top]), 350.0

    def head(self, _):
        return self.spot

    focus = head


def shot(spec, speaker=None):
    made = dinamis.Shot.__new__(dinamis.Shot)
    made.spec, made.speaker = spec, speaker
    return made


def ink(made, t, hold=None):
    image = np.full((1920, 1080, 3), 128, np.float32)
    zoom = float(np.exp(dinamis.log_zoom(made.spec, t)))
    made.write(image, t, zoom, made.speaker.spot if made.speaker else None, hold)
    return np.abs(image - 128).max(axis=2)


def test_ac_35_kata_muncul_paling_lambat_100_ms(project):
    made = shot(spec_of(project, whole([("rumah ini", "tegas"), ("tidak akan lama", "kunci")])))
    before = (ink(made, 0.17) > 60).sum()
    after = (ink(made, 0.30) > 60).sum()
    assert before == 0 and after > 5000
    assert (ink(made, 1.0) > 60).sum() > after * 1.3


def test_ac_35_kepala_menutup_kata_kunci(project):
    made = shot(spec_of(project, whole([("lama", "kunci")])), Standing(900))
    hold = np.zeros((1920, 1080), np.float32)
    hold[840:, 440:640] = 1
    free, covered = ink(made, 1.9), ink(made, 1.9, hold)
    assert (free[840:, 440:640] > 60).any()
    assert covered[840:, 440:640].max() == 0
    assert np.array_equal(free[:, :400], covered[:, :400])


def test_ac_35_baris_kecil_terakhir_ada_di_samping_kepala(project):
    made = shot(spec_of(project, whole([("tidak akan", "tegas"), ("lama", "biasa")])))
    word = made.spec["tumpukan"][0]["isi"][1]
    for middle, side in ((500, 1), (580, -1)):
        made.speaker = Standing(900)
        made.speaker.spot = np.array([float(middle), 900.0])
        hold = np.zeros((1920, 1080), np.float32)
        hold[880:, middle - 90 : middle + 90] = 1
        # Letters only: the soft shadow of the row above may reach the hair.
        bottom = [ink(made, 1.9, h)[900:1000] > 60 for h in (None, hold)]
        assert np.array_equal(*bottom) and bottom[0].any()
        columns = np.flatnonzero(bottom[0].any(axis=0))
        assert (columns.mean() - 540) * side > 0
    assert word["samping"]


def test_ac_35_baris_kuas_terakhir_tetap_di_tengah(project):
    spec = spec_of(project, whole([("rumah ini", "biasa"), ("tidak akan lama", "kuas")]))
    plain, brush = spec["tumpukan"][0]["isi"]
    assert not brush["samping"] and brush["x"] == pytest.approx(0, abs=1)
    assert abs(plain["x"]) + plain["lebar"] / 2 <= ambang.ROW_WIDTH / 2


def test_ac_35_tanpa_ruang_di_atas_kepala_teks_pindah_ke_depan(project):
    made = shot(spec_of(project, whole([("lama", "kunci")])), Standing(250))
    hold = np.ones((1920, 1080), np.float32)
    rows = np.flatnonzero((ink(made, 1.9, hold) > 60).any(axis=1))
    assert rows.min() > 250 + 350 and rows.max() < 1920 * 0.85


def test_ac_35_layar_datar_teks_tidak_menutupi_wajah(project):
    stack = [("rumah ini", "tegas"), ("tidak akan", "kuas"), ("lama", "kunci")]
    plan = plan_of([cut(1, 0.0, 6.0)], [stack], size=(1920, 1080))
    made = shot(spec_of(project, plan), Standing(160))
    made.speaker.spot[0] = 960
    image = np.full((1080, 1920, 3), 128, np.float32)
    made.write(image, 1.9, 1.05, made.speaker.spot, np.ones((1080, 1920), np.float32))
    rows = np.flatnonzero((np.abs(image - 128).max(axis=2) > 60).any(axis=1))
    assert rows.min() > 160 + 350 and rows.max() < 1080 * 0.9


def test_ac_35_baris_yang_tidak_bersambung_ditolak(project):
    wrong = periksa.problems(project, whole([("rumah", "biasa"), ("pasaran", "kunci")]))
    assert any("ada kata lain yang terucap" in w for w in wrong)
    # "ini" is said twice; the one right after "hari" is meant.
    groups, wrong = groups_of(project, whole([("hari", "biasa"), ("ini", "kunci")]))
    assert not wrong and [i["mulai"] for i in groups[-1]["isi"]] == [4.7, 5.05]


def test_ac_35_frasa_terpotong_sambungan_ditolak(project):
    plan = plan_of([cut(1, 0.0, 1.925), cut(2, 1.925, 6.0)], [[("lama di pasaran", "kunci")]])
    assert any("melewati sambungan" in w for w in periksa.problems(project, plan))


def test_teks_kecil_bisa_dimatikan_dan_ucapan_pendek_tetap_ada(tmp_path):
    words = [*say("rumah ini lama", 0.2), *say("harga murah", 3.0)]
    project = make(tmp_path / "q", {"a.mp4": (words, 6.0)}, real=False)
    groups, _ = groups_of(project, whole([("rumah ini", "kunci")]))
    assert [g["isi"][0]["teks"] for g in groups] == ["RUMAH INI", "harga murah"]
    groups, _ = groups_of(project, whole() | {"teks": False})
    assert groups == []


def test_grafis_layar_penuh_tidak_diubah(project):
    name = f"{edl.GRAPHICS}/judul.mp4"
    plan = plan_of([cut(1, 0.0, 2.65), cut(2, 0.0, 1.0, sumber=name, suara="bisu")])
    clips = edl.inventory(project)
    clips["a.mp4"]["sha256"] = "x"
    clips[name] = clips["a.mp4"] | {"id": "judul"}
    one, two = dinamis.describe(project, plan, clips, (None, {}), [])
    assert two["grafis"] and one["dorong_keluar"] == 0 and two["sebelum"] is None
    assert [dinamis.log_zoom(two, t) for t in (0, 0.5, 1)] == [0, 0, 0]


def test_pelacakan_ikut_berubah_saat_warna_berubah(project):
    spec = spec_of(project, whole())
    darker = spec | {"warna": {"terang": -0.6}}
    assert dinamis.track_path(project, spec) != dinamis.track_path(project, darker)


def test_ac_35_teks_tidak_keluar_layar(project):
    longest = "rumah ini tidak akan lama di pasaran"
    for style in tumpukan.STYLES:
        made = shot(spec_of(project, whole([(longest, style)])))
        seen = ink(made, 2.6) > 60
        assert seen.any() and not seen[:, :20].any() and not seen[:, -20:].any()


def test_ac_36_arah_zoom_sama_di_tiap_sambungan(project):
    stacks = [[("lama", "kunci")], [("hari ini", "kunci")]]
    cuts = [cut(1, 0.0, 2.65), cut(2, 2.65, 3.9, suara="bisu"), cut(3, 3.9, 6.0)]
    plan = plan_of(cuts, stacks)
    specs = [spec_of(project, plan, n) for n in range(3)]
    for one, two in zip(specs, specs[1:], strict=False):
        end = one["jumlah"] / 60
        leaving = (dinamis.log_zoom(one, end) - dinamis.log_zoom(one, end - 0.01)) / 0.01
        landing = (dinamis.log_zoom(two, 0.01) - dinamis.log_zoom(two, 0)) / 0.01
        assert leaving > 0.5 and landing > 0.5
        assert abs(leaving - landing) < 0.25 * leaving
    # Zoomed out past the picture, its edge would show as a mirror image.
    for spec in specs:
        moments = np.arange(0, spec["jumlah"]) / 60
        assert min(dinamis.log_zoom(spec, t) for t in moments) > -1.5 * ambang.EDGE_SPARE


def test_ac_36_potongan_jeda_dalam_satu_take_tidak_didorong(project):
    plan = plan_of([cut(1, 0.0, 2.7), cut(2, 3.9, 6.0)])
    specs = [spec_of(project, plan, n) for n in range(2)]
    assert specs[0]["dorong_keluar"] == specs[1]["dorong_masuk"] == 0
    assert specs[1]["sebelum"] is None


def test_ac_36_frame_ganda_dikenali_gambar_diam_tidak():
    doubled = np.array([255.0] + [3.0, 0.1] * 6)
    assert dinamis.distinct(doubled).tolist() == [0, 1, 3, 5, 7, 9, 11]
    # 24 fps footage saved as 60 shows its frames twice and three times in turn.
    uneven = np.array([255.0] + [3.0, 0.0, 3.0, 0.0, 0.0] * 3)
    assert dinamis.distinct(uneven).tolist() == [0, 1, 3, 6, 8, 11, 13]
    still = np.array([255.0] + [0.1] * 12)
    assert len(dinamis.distinct(still)) == 13


def test_ac_36_potongan_mirip_dikenali_sebagai_potongan():
    def found(change):
        change = np.array(change)
        return list(np.flatnonzero(dinamis.jumps(change, dinamis.distinct(change)))[1:])

    assert found([255, 1.0, 0.8, 1.2, 23.1, 4.6, 5.5, 4.6]) == [4]
    # A fast move builds up, and footage saved four times over repeats itself.
    assert found([255, 6, 9, 12, 14, 12, 9]) == []
    assert found([255, 0, 0, 0, 9, 0, 0, 0, 9, 0, 0, 0, 9]) == []


def test_ac_36_gerak_yang_salah_dibaca_tidak_dicampur():
    rng = np.random.default_rng(1)
    noise = [cv2.resize(rng.integers(0, 255, (12, 7, 3), np.uint8), (180, 320)) for _ in range(4)]
    footage = object.__new__(dinamis.Footage)
    footage.frames = [cv2.imencode(".png", one)[1] for one in noise]
    footage.first, footage.last = 0, 3
    footage.keep, footage.cuts = np.arange(4), np.zeros(4, bool)
    footage.load, footage.flow = footage._load, footage._flow
    assert (footage.at(1.3) == noise[1]).all()
    assert (footage.at(1.7) == noise[2]).all()


def test_ac_36_frame_ganda_menjadi_gerak_rata(tmp_path):
    # Every place is filmed twice, as when 30 fps footage is saved as 60.
    boxes = [(40 + 6 * (n // 2), 100) for n in range(80)]
    clip = moving_crops(tmp_path / "a.mp4", boxes, fps=60)
    project = make(tmp_path / "p", {}, real=False)
    clip.replace(project / "a.mp4")
    info = media.probe(project / "a.mp4") | {"sha256": "x", "id": "a"}
    plan = plan_of([cut(1, 0.2, 1.0, suara="bisu")], size=(640, 360))
    spec = dinamis.describe(project, plan, {"a.mp4": info}, (None, {}), [])[0]
    spec["melengkung"] = False
    found = dinamis.Footage(project, spec, 12, 40)
    grey = [cv2.cvtColor(found.at(p).astype(np.uint8), cv2.COLOR_BGR2GRAY) for p in range(14, 34)]
    steps = [
        abs(cv2.phaseCorrelate(a.astype(np.float64), b.astype(np.float64))[0][0])
        for a, b in zip(grey, grey[1:], strict=False)
    ]
    assert min(steps) > 2 and max(steps) < 4


def test_ac_12_cuplikan_hanya_sebagai_pembuka(project):
    first = cut(1, 3.95, 6.0, cuplikan=True)
    rest = cut(2, 0.0, 2.8)
    assert not any("mundur" in w for w in periksa.problems(project, plan_of([first, rest])))
    bare = cut(1, 3.95, 6.0)
    assert any("mundur" in w for w in periksa.problems(project, plan_of([bare, rest])))
    twice = [first, cut(2, 0.0, 6.0)]
    assert any("dipakai lagi" in w for w in periksa.problems(project, plan_of(twice)))
    late = [cut(1, 0.0, 2.8), cut(2, 3.95, 6.0, cuplikan=True)]
    assert any(
        "hanya untuk potongan pertama" in w for w in periksa.problems(project, plan_of(late))
    )


def test_kamera_dan_transisi_buatan_tangan_ditolak(project):
    push = {"jenis": "zoom", "dari": 1.0, "ke": 1.2, "alasan": "kata kunci"}
    wrong = periksa.problems(project, plan_of([cut(1, 0.0, 6.0, efek=[push])]))
    assert any("menggerakkan kamera" in w for w in wrong)
    fast = {"jenis": "cepat", "kecepatan": 5, "alasan": "satu ketukan"}
    wrong = periksa.problems(project, plan_of([cut(1, 0.0, 6.0, efek=[fast])]))
    assert any("efek cepat butuh kecepatan" in w for w in wrong)


def test_gaya_dinamis_ditolak_di_luar_talking_head(project):
    write_brief(project, Jenis="event")
    plan = plan_of([cut(1, 0.0, 6.0)]) | {"jenis": "event"}
    assert any("hanya untuk talking head" in w for w in periksa.problems(project, plan))


def test_qc_tidak_membandingkan_kamera_buatan_gaya():
    profile = {"ukuran": {key: {"nilai": 1.0} for key in qc.COMPARED}}
    plan = plan_of([cut(1, 0.0, 4.0)])
    values, left_out = qc.judged(plan, scanned(100))
    assert set(left_out) == set(qc.BY_DESIGN)
    flagged = {f["rincian"].split(":")[0] for f in qc.against_profile(values, profile, {})}
    assert flagged and not flagged & {gaya.LABELS[key] for key in qc.BY_DESIGN}


def scanned(count, cuts=(), light=100.0):
    looks = [(i, None) for i in range(0, count, 5)]
    level = np.full(len(looks), light)
    return {
        "fps": 25, "change": np.zeros(count), "looks": looks, "cuts": list(cuts), "soft": [],
        "zooms": [], "terang": level, "saturasi": level.copy(),
    }  # fmt: skip


def test_ac_29_gaya_satu_bagian_tidak_membebaskan_bagian_lain():
    page = {"adegan": "infografis", "potongan": [cut(1, 0.0, 4.0)]}
    moving = {"gaya_gambar": "dinamis", "potongan": [cut(2, 4.0, 8.0)]}
    bare = {"potongan": [cut(3, 8.0, 12.0)]}
    plan = {"fps": 25, "ukuran": [1080, 1920], "jenis": "talking head"}
    plan["bagian"] = [page, moving, bare]
    # Cuts inside the page do not count; the joins at 100 and 200 belong to nobody.
    found = scanned(300, cuts=[20, 40, 60, 80, 100, 150, 200, 250])
    found["terang"][:20] = 250.0
    values, left_out = qc.judged(plan, found)
    assert values["terang"] == 100.0 and values["shot_median"] == 2.0
    assert values["potongan_per_menit"] == pytest.approx(15)
    assert left_out["terang"] == ["infografis"]
    assert left_out["zoom_per_menit"] == ["infografis", "dinamis"]
    assert values["zoom_per_menit"] == 0.0
    plan["bagian"] = [page]
    assert qc.judged(plan, scanned(100))[0]["terang"] is None
    # Three plain frames between two pages fall between the colour samples.
    first = page | {"potongan": [cut(1, 0.0, 4.04)]}
    plan["bagian"] = [first, {"potongan": [cut(2, 0.0, 0.12)]}, page]
    values, left_out = qc.judged(plan, scanned(204))
    assert values["terang"] is None and left_out["terang"] == ["infografis"]


def person(left=130, top=60):
    mask = np.zeros((320, 320), np.float32)
    cv2.circle(mask, (left + 30, top + 35), 30, 1, -1)
    cv2.rectangle(mask, (left - 30, top + 75), (left + 90, 319), 1, -1)
    cv2.rectangle(mask, (left + 20, top + 60), (left + 40, top + 80), 1, -1)
    return mask


def test_kepala_ditemukan_dari_bentuk_orang():
    x, y, width = orang.head(person())
    assert abs(x * 320 - 160) < 6 and abs(y * 320 - 65) < 4
    assert 35 < width * 320 < 80
    raised = person()
    raised[20:200, 225:240] = 1
    raised[140:155, 200:240] = 1
    assert abs(orang.head(raised)[1] * 320 - 65) < 4
    assert orang.head(np.zeros((320, 320), np.float32)) is None


def test_model_rusak_tidak_dipakai(tmp_path, monkeypatch):
    monkeypatch.setenv("AFK_HOME", str(tmp_path / "rumah"))
    broken = tmp_path / "model.onnx"
    broken.write_bytes(b"bukan model")
    monkeypatch.setattr(orang, "ADDRESS", broken.as_uri())
    with pytest.raises(Gagal, match="rusak saat diunduh"):
        orang.model_path()
    assert not list((tmp_path / "rumah" / "model").iterdir())


def test_ac_30_revisi_satu_potongan_tidak_menggambar_ulang_yang_lain(tmp_path):
    project = make(tmp_path / "p", {"a.mp4": ([*WORDS, *LATER], 6.0)})
    clips = edl.inventory(project)
    cuts = [cut(1, 0.0, 1.0, suara="bisu"), cut(2, 1.5, 2.3, suara="bisu")]
    cuts += [cut(3, 3.0, 3.8, suara="bisu"), cut(4, 4.4, 5.0, suara="bisu")]
    plan = plan_of(cuts, size=SMALL, fps=25)
    made = dinamis.pieces(project, plan, clips, (None, {}), [], lambda _: None)
    assert [count for _, _, count in made] == [25, 20, 20, 15]
    for file, _, count in made:
        assert sum(1 for _ in media.frames(file, None, 54, 96)) == count
    twin = plan | {"potongan": [cut(n, 2.0, 2.4, suara="bisu") for n in range(4)]}
    same = dinamis.pieces(project, twin, clips, (None, {}), [], lambda _: None)
    assert same[1][0] == same[2][0] and all(f.exists() for f, _, _ in same)
    changed = copy.deepcopy(plan)
    changed["potongan"][3]["keluar"] = 5.2
    again = dinamis.pieces(project, changed, clips, (None, {}), [], lambda _: None)
    assert [a[0] == b[0] for a, b in zip(made, again, strict=True)] == [True, True, True, False]


def test_kamera_tetap_dalam_batas():
    stacks = [
        {"kecil": False, "mulai": t, "tukar": False, "isi": [{"gaya": "kunci", "mulai": t + 0.3}]}
        for t in np.arange(0.2, 9, 0.9)
    ]
    keys = dinamis.camera(10.0, stacks, True)
    times = [t for t, _ in keys]
    assert times == sorted(times)
    most = np.log(ambang.CAMERA_START) + ambang.CAMERA_MOST + ambang.CAMERA_DRIFT_MOST
    assert max(level for _, level in keys) <= most


def test_ac_43_kata_kunci_terbaca_di_gambar_abu_abu():
    white = np.full((64, 36, 3), 255, np.float32)
    plain = dinamis.grade(white, {"hitam_putih": True, "warna_kunci": None})
    gold = dinamis.grade(white, {"hitam_putih": True, "warna_kunci": ambang.GOLD})
    assert plain.max() > 230
    assert gold.max() < 150
