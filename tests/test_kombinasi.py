"""Several looks in one film: rules, joins and redrawing only what changed (AC-56 to AC-59)."""

import copy

import cv2
import numpy as np
import pytest
from proyek import make, say, write_brief
from test_adegan import GLOW, head_in_the_middle  # noqa: F401
from test_event import metronome, scores
from test_grafis import needs_browser
from test_montase import montage  # noqa: F401

from afk_editor import (
    adegan,
    ambang,
    cli,
    edl,
    event,
    gabung,
    media,
    montase,
    orang,
    periksa,
    render,
    subtitle,
    versi,
)
from afk_editor.alat import Gagal, read_json, write_json
from afk_editor.montase_alat import layar
from afk_editor.montase_alat.cahaya import accents, colour

WORDS = say("kita bahas lampu yang tepat hari ini", 0.05)


def cut(ident, source, start, seconds, shot=None, **more) -> dict:
    one = {"id": ident, "sumber": source, "masuk": start, "keluar": start + seconds}
    one |= {"alasan": "uji", "suara": "bisu"} | more
    return one | ({"shot": shot} if shot else {})


@pytest.fixture
def two(montage):  # noqa: F811
    """The recap of the highlight tests, followed by a second look on the same song."""
    plan = read_json(edl.edl_path(montage))
    first = {k: plan.pop(k) for k in ("montase", "judul", "info", "potongan")}
    first["alasan"] = "acaranya ramai"
    second = {"montase": "kinetik", "sambung": "kanan", "alasan": "arah geraknya jelas"}
    second["judul"] = "ACARA UJI"
    names = [f"C{n}.mp4" for n in range(6, 10)]
    second["potongan"] = [
        cut(10 + n, name, 2.0, 1.0, {"jenis": "jalan"}) for n, name in enumerate(names)
    ]
    write_json(edl.edl_path(montage), plan | {"bagian": [first, second]})
    return montage


def told(project, edit=lambda plan: None) -> str:
    """What the checker says after this change to the plan."""
    plan = read_json(edl.edl_path(project))
    edit(plan)
    write_json(edl.edl_path(project), plan)
    try:
        return "\n".join(periksa.problems(project))
    except Gagal as fault:
        return str(fault)


# --- AC-56 ----------------------------------------------------------------------------------


def test_ac_56_dua_gaya_lolos(two):
    assert told(two) == ""


def add(look: str, times=1):
    def edit(plan):
        for n in range(times):
            shots = [cut(f"{look}{n}", "C0.mp4", 4.5 + n * 0.5, 0.5, {"jenis": "zum"})]
            plan["bagian"].append({"montase": look, "alasan": "uji", "potongan": shots})

    return edit


def four_looks(plan):
    for look in ("majalah", "konser"):
        add(look)(plan)


@pytest.mark.parametrize(
    "edit,message",
    [
        (four_looks, "memakai 4 gaya"),
        (add("kinetik", 4), "6 bagian, paling banyak 5"),
        (lambda p: p["bagian"].pop(), "untuk dua gaya atau lebih"),
        (lambda p: p["bagian"][1].pop("alasan"), "Bagian 2 (kinetik): belum punya alasan"),
        (lambda p: p["bagian"][1].pop("montase"), "Bagian 2 (tanpa gaya): isi 'montase'"),
        (lambda p: p["bagian"][1].update(sambung="lompat"), "Bagian 2 (kinetik): 'sambung'"),
        (lambda p: p["bagian"][0].update(sambung="kiri"), "bagian pertama tidak punya"),
        (lambda p: p["bagian"][1].update(adegan="duduk"), "hanya memakai satu gaya"),
        (lambda p: p.update(montase="recap"), "ditulis di dalam 'bagian'"),
        (lambda p: p["bagian"][1].update(musik={}), "Bagian 2: musik tidak dipakai"),
        (
            lambda p: p["bagian"][1]["potongan"][0]["shot"].update(jenis="lantai"),
            "Bagian 2 (kinetik): Potongan 10",
        ),
        (
            lambda p: p["bagian"][1]["potongan"][0].update(sumber=edl.BLANK),
            "sumber 'kosong' hanya untuk gaya motion graphic",
        ),
    ],
)
def test_ac_56_kombinasi_ditolak(two, edit, message):
    assert message in told(two, edit)


def test_ac_56_gaya_yang_kembali_dihitung_sekali(two):
    """recap, kinetik, recap again are two looks."""

    def edit(plan):
        shots = [cut(20, "C0.mp4", 5.0, 1.0, {"jenis": "biasa"})]
        plan["bagian"].append({"montase": "recap", "judul": "ACARA UJI", "potongan": shots})
        plan["bagian"][-1]["alasan"] = "kembali ke keramaian"

    assert told(two, edit) == ""


# --- AC-57 ----------------------------------------------------------------------------------


def test_ac_57_rekaman_sama_di_bagian_lain_ditolak(two):
    def edit(plan):
        plan["bagian"][1]["potongan"][0]["sumber"] = "C0.mp4"

    assert "C0.mp4" in (said := told(two, edit)) and "dipakai dua kali" in said


def test_ac_57_slow_motion_dihitung_seluruh_video(two):
    def edit(plan):
        slow = {"jenis": "lambat", "kecepatan": 0.5, "alasan": "uji"}
        for part, n in ((0, 0), (1, 0), (1, 2)):
            one = plan["bagian"][part]["potongan"][n]
            one |= {"efek": [slow], "keluar": one["masuk"] + (one["keluar"] - one["masuk"]) / 2}

    assert "Slow motion 3 kali" in told(two, edit)


def test_ac_57_momen_wajib_di_bagian_kedua(two):
    source = {
        "nomor": 1,
        "sumber": "C7.mp4",
        "detik": 2.5,
        "masuk": 2.0,
        "keluar": 3.0,
        "cacat": [],
    }
    write_json(two / "edit" / "momen.json", {"momen": [source]})
    write_brief(two, Jenis="event", Musik="lagu.wav", **{"Momen wajib": "1"})
    assert told(two) == ""
    missing = told(two, lambda p: p["bagian"][1]["potongan"].pop(1))
    assert "omen" in missing and "1" in missing


def test_ac_57_beat_dari_lagu_yang_terus_berjalan(two):
    plan = edl.load(two)
    first, second = edl.parts(plan)
    seconds = edl.length(first)
    assert second["musik"]["masuk"] == pytest.approx(0.4 + seconds)
    assert event.rhythm(two, second, edl.inventory(two, plan)) == []

    # A quarter of a beat late: both the join and the cuts after it leave the beat.
    def late(plan):
        plan["bagian"][0]["potongan"][-1]["keluar"] += 0.2

    assert "Bagian 2 (kinetik)" in told(two, late)
    assert cli.main(["periksa", str(two), "--beat"]) == 0


# --- AC-58 ----------------------------------------------------------------------------------


@pytest.fixture
def halves(tmp_path):
    """Two finished parts: a page with a white bar near its top, and stripes."""
    size, made = (270, 480), []
    for n in range(2):
        path = tmp_path / f"{n}.mp4"
        writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), 25, size)
        for k in range(25):
            image = np.full((480, 270, 3), (90, 60, 30), np.uint8)
            if n:
                cv2.rectangle(image, (40, 20), (230, 60), (255, 255, 255), -1)
            else:
                image[:, (np.arange(270) // 15 + k) % 2 == 0] = (40, 160, 200)
            writer.write(image)
        writer.release()
        made.append([(path, 0, 25)])
    return made


def joined(tmp_path, halves, way) -> tuple[dict, list]:
    part = {"adegan": "infografis", "potongan": [cut(1, edl.BLANK, 0, 1.0)]}
    plan = {"fps": 25, "ukuran": [270, 480], "bagian": [part, copy.deepcopy(part)]}
    if way:
        plan["bagian"][1]["sambung"] = way
    return gabung.connect(tmp_path, edl.flat(plan), halves, lambda text: None)


def pictures(pieces) -> list[np.ndarray]:
    return [image.astype(np.float32) for image in gabung._frames(pieces, [270, 480])]


@pytest.mark.parametrize("way", [*layar.WHIPS, None])
def test_ac_58_panjang_tetap_dan_hanya_sambungan_berubah(tmp_path, halves, way):
    (tmp_path / "edit" / "bagian").mkdir(parents=True)
    film = joined(tmp_path, halves, way)
    assert sum(count for *_, count in film) == 50
    before, after = pictures(halves[0] + halves[1]), pictures(film)
    changed = [n for n in range(50) if np.abs(before[n] - after[n]).mean() > 3]
    if way is None:
        assert changed == []
        return
    lasts = round(ambang.WHIP_SECONDS * 25)
    assert 25 - lasts <= min(changed) < 25 <= max(changed) < 25 + lasts


def test_ac_58_sapuan_kabur_searah_gerak():
    noise = np.random.default_rng(4).integers(0, 255, (60, 34, 3), np.uint8)
    image = cv2.resize(noise, (270, 480), interpolation=cv2.INTER_CUBIC)
    layar.setup(270, True, 480)

    def detail(way, leaving, axis):
        k = 4 if leaving else 1
        seen = gabung.carried(image, k, 6, way, leaving)
        return np.abs(np.diff(seen.mean(axis=2), axis=axis)).mean()

    for leaving in (True, False):
        for way, along in (("kanan", 1), ("kiri", 1), ("atas", 0), ("bawah", 0)):
            assert detail(way, leaving, along) < 0.6 * detail(way, leaving, 1 - along), way


def test_ac_58_tulisan_tidak_tampil_terbalik(halves):
    """Past the edge lies a soft echo; a mirrored bar would be as bright as the bar itself."""
    image = pictures(halves[1])[0].astype(np.uint8)
    around = gabung._surrounded(np.ascontiguousarray(image))
    assert around.shape == (480 * 3, 270 * 3, 3)
    inner = around[480:960, 270:540].astype(int)
    assert np.abs(inner[30:-30, 30:-30] - image[30:-30, 30:-30].astype(int)).max() <= 1
    # Edges as steep as those of letters are gone outside.
    assert np.abs(np.diff(around[:470].astype(int), axis=0)).max() < 25


def test_ac_58_aksen_mengikuti_film():
    layar.setup(1080, False)
    plain = {code: colour(code) for code in ("#b6ff2e", "#4dffd2", "#e9ffd0", "#f3ecdf")}
    try:
        layar.setup(1080, False, hues=accents("#b6ff2e", "FF9A2E"))
        blue, green, red = colour("#b6ff2e")
        assert red > green > blue
        # A neighbour or a light tint is no longer green, and paper keeps its colour.
        for code in ("#4dffd2", "#e9ffd0"):
            assert colour(code)[2] > 0.95 * colour(code)[1], code
        assert np.allclose(colour("#f3ecdf"), plain["#f3ecdf"])
    finally:
        layar.setup(1080, False)
    assert np.allclose(colour("#4dffd2"), plain["#4dffd2"])


@needs_browser
def test_ac_58_tiga_jenis_dalam_satu_video(tmp_path, monkeypatch, capsys):
    """A talk on a page, highlight shots with a voice, and a drawn page, rendered as one film."""
    # Nobody is in the test picture, and the model that looks for people is a large download.
    monkeypatch.setattr(adegan, "cutouts", lambda *a, **k: [None] * 63)
    monkeypatch.setattr(orang, "model_path", lambda: None)
    spoken = say("lampu ini tepat", 0.1)
    project = make(
        tmp_path / "campur", {"A.mp4": (WORDS, 3.0), "B.mp4": (spoken, 3.0), "C.mp4": ([], 3.0)}
    )
    scores(project)
    metronome(project / "lagu.wav")
    write_brief(project, Jenis="event", Musik="lagu.wav", **{"Momen wajib": "tidak ada"})
    write_json(project / "edit" / "momen.json", {"momen": []})
    (project / "edit" / "FAKTA.md").write_text("- Acara Uji: spanduk\n", encoding="utf-8")
    talk = {"adegan": "duduk", "alasan": "ia menjelaskan", "potongan": []}
    talk["potongan"].append(cut(1, "A.mp4", 0.0, 2.52, suara="asli"))
    show = {"montase": "recap", "judul": "ACARA UJI", "alasan": "barangnya", "sambung": "kiri"}
    show["potongan"] = [
        cut(2, "B.mp4", 0.0, 1.48, {"jenis": "biasa"}, suara="asli", jeda_sengaja="uji"),
        cut(3, "C.mp4", 0.0, 2.0, {"jenis": "gelap"}),
    ]
    page = {"adegan": "infografis", "alasan": "ringkasan", "sambung": "zoom"}
    page["potongan"] = [cut(4, edl.BLANK, 0.0, 2.0)]
    plan = {"jenis": "event", "fps": 25, "ukuran": [1080, 1920], "dibuang": []}
    plan |= {"bagian": [talk, show, page], "musik": {"berkas": "lagu.wav", "masuk": 0.4}}
    write_json(edl.edl_path(project), plan)
    glow = 'kotak("#pentas", "", 540, 1500, 90, 90, "", { css: "box-shadow:0 0 40px var(--w5)" });'
    for number, style, extra in ((1, "duduk", GLOW), (3, "infografis", glow)):
        made = ["adegan", "baru", str(project), style, "--bagian", str(number)]
        assert cli.main(made) == 0
        script = project / "edit" / f"adegan-{number}" / "gerak.js"
        script.write_text(script.read_text(encoding="utf-8") + extra, encoding="utf-8")
    assert cli.main(["adegan", "cek", str(project)]) == 0, capsys.readouterr().err
    assert cli.main(["render", str(project), "--draf"]) == 0, capsys.readouterr().err
    draft = project / "edit" / "draf.mp4"
    assert media.probe(draft)["durasi"] == pytest.approx(8.0, abs=0.06)
    # The page draws its own words, so only the voice in the highlight gets captions.
    captions = " ".join(p.read_text(encoding="utf-8") for p in project.rglob("edit/bagian/*.ass"))
    assert "tepat" in captions.lower() and "bahas" not in captions.lower()
    plan = edl.load(project)
    assert gabung.joins(plan) == pytest.approx([2.52, 4.0, 6.0])
    assert gabung.spans(plan, adegan.wanted) == [(0.0, 2.52), (6.0, 8.0)]
    assert versi.scene_code(project / "edit") is not None


# --- AC-59 ----------------------------------------------------------------------------------


def test_ac_59_bagian_lain_tidak_digambar_ulang(two):
    plan = edl.load(two)
    clips = {n: c | {"sha256": n} for n, c in edl.inventory(two, plan).items()}

    def drawn(plan) -> list:
        return [montase.describe(two, p, clips, (None, {}))[1] for p in edl.parts(plan)]

    before = drawn(plan)
    changed = copy.deepcopy(plan)
    changed["bagian"][1]["potongan"][1]["masuk"] += 0.5
    changed["bagian"][1]["potongan"][1]["keluar"] += 0.5
    after = drawn(edl.flat(changed))
    assert after[0] == before[0]
    assert [n for n in range(4) if after[1][n] != before[1][n]] == [1]


def test_ac_59_sambungan_dipakai_lagi(tmp_path, halves):
    folder = tmp_path / "edit" / "bagian"
    folder.mkdir(parents=True)
    joined(tmp_path, halves, "kiri")
    made = {p: p.stat().st_mtime_ns for p in folder.iterdir()}
    assert len(made) == 2
    joined(tmp_path, halves, "kiri")
    assert {p: p.stat().st_mtime_ns for p in folder.iterdir()} == made
    joined(tmp_path, halves, "kanan")
    assert len(list(folder.iterdir())) == 4


# --- faults found by a second pair of eyes --------------------------------------------------


def film(folder, clips: dict, kind: str, parts: list[dict], voices=(), real=False):
    """A project with these clips and parts; `voices` are recordings without a picture."""
    project = make(folder / "film", clips, real=real)
    scores(project)
    (project / "edit" / "FAKTA.md").write_text("- Acara Uji: spanduk\n", encoding="utf-8")
    found = read_json(project / "edit" / "inventaris.json")
    for name in voices:
        found["klip"][name] |= {"narasi": True}
        found["klip"][name].pop("skor", None)
    write_json(project / "edit" / "inventaris.json", found)
    write_json(project / "edit" / "momen.json", {"momen": []})
    write_brief(project, Jenis=kind, **{"Momen wajib": "tidak ada"})
    plan = {"jenis": kind, "fps": 25, "ukuran": [1080, 1920], "dibuang": [], "bagian": parts}
    write_json(edl.edl_path(project), plan)
    return project


def talk(source="A.mp4", start=0.0, seconds=2.52, look="duduk", ident=1) -> dict:
    cuts = [cut(ident, source, start, seconds, suara="asli")]
    return {"adegan": look, "alasan": "ia menjelaskan", "potongan": cuts}


def page(seconds=2.0) -> dict:
    cuts = [cut(90, edl.BLANK, 0.0, seconds)]
    return {"adegan": "infografis", "alasan": "ringkasan", "potongan": cuts}


def highlight(*cuts, look="recap") -> dict:
    return {"montase": look, "judul": "ACARA UJI", "alasan": "barangnya", "potongan": list(cuts)}


def faults(project) -> str:
    """What the checker says, apart from pages nobody has made yet."""
    return "\n".join(p for p in periksa.problems(project) if "Halaman adegan" not in p)


SHOTS = (
    cut(2, "B.mp4", 0.0, 1.48, {"jenis": "biasa"}),
    cut(3, "C.mp4", 0.0, 2.0, {"jenis": "gelap"}),
)
SILENT = {"B.mp4": ([], 8.0), "C.mp4": ([], 8.0)}


@pytest.mark.parametrize("second,voices", [(page(), ()), (talk("V.mp4", 0, 1.3, "infografis"), 1)])
def test_ac_58_bagian_tanpa_gambar_tidak_dicari_warnanya(tmp_path, second, voices):
    second["potongan"][0]["id"] = 90
    clips = {"A.mp4": (WORDS, 2.52), "V.mp4": (say("ini suara lain", 0.05), 1.3)}
    project = film(
        tmp_path, clips, "talking head", [talk(), second], ["V.mp4"] if voices else (), True
    )
    plan = edl.load(project)
    assert render.clip_colour(project, plan, edl.inventory(project, plan)) == {}


def test_ac_57_voice_over_bersama_highlight(tmp_path):
    clips = SILENT | {"V.mp4": (WORDS, 2.52)}
    parts = [talk("V.mp4", look="infografis"), highlight(*SHOTS)]
    assert faults(film(tmp_path, clips, "event", parts, ["V.mp4"])) == ""


def test_ac_56_ucapan_hilang_tetap_ketahuan(tmp_path):
    clips = {"A.mp4": (WORDS, 2.52), "V.mp4": (say("ini suara lain", 0.05), 1.3)}
    clips["D.mp4"] = (say("tidak pernah dipakai", 0.05), 1.3)
    parts = [talk(seconds=1.08), talk("V.mp4", 0, 1.3, "infografis", 2)]
    said = faults(film(tmp_path, clips, "talking head", parts, ["V.mp4"]))
    assert "A.mp4 0:01.45: kata 'tepat' hilang tanpa catatan" in said
    assert "D.mp4 0:00.40: kata 'pernah' hilang tanpa catatan" in said
    assert "V.mp4" not in said


def test_ac_57_ucapan_boleh_lanjut_di_highlight(tmp_path):
    clips = SILENT | {"A.mp4": (WORDS, 2.52)}
    going_on = cut(4, "A.mp4", 1.07, 1.45, {"jenis": "biasa"}, suara="asli")
    parts = [talk(seconds=1.08), highlight(going_on, SHOTS[1])]
    assert faults(film(tmp_path, clips, "talking head", parts)) == ""


def test_ac_56_teks_mati_berlaku_di_bagian(two):
    plan = read_json(edl.edl_path(two)) | {"teks": False}
    write_json(edl.edl_path(two), plan)
    assert [p["teks"] for p in edl.parts(edl.load(two))] == [False, False]


def test_ac_56_kosong_dan_gaya_ganda_ditolak(tmp_path):
    parts = [highlight(*SHOTS), page() | {"gaya_gambar": "dinamis"}]
    project = film(tmp_path, SILENT, "event", parts)
    assert "Bagian 2 (infografis): 'gaya_gambar' hanya untuk talking head" in faults(project)

    def laid_over(plan):
        plan["bagian"][1].pop("gaya_gambar")
        over = cut(8, edl.BLANK, 0.0, 0.5) | {"mulai": 0.2}
        plan["bagian"][0]["sisipan"] = [over]

    assert "Bagian 1 (recap): sumber 'kosong' tidak bisa jadi sisipan" in told(project, laid_over)


def test_ac_56_judul_recap_tidak_boleh_terlambat(tmp_path):
    clips = {f"C{n}.mp4": ([], 8.0) for n in range(6)}
    plain = [cut(n, f"C{n}.mp4", 0.0, 1.6, {"jenis": "biasa"}) for n in range(4)]
    titled = cut(9, "C5.mp4", 0.0, 2.0, {"jenis": "gelap"})
    parts = [highlight(*plain), page(), highlight(titled)]
    assert "terbaca paling lambat detik 4" in faults(film(tmp_path, clips, "event", parts))


def test_ac_58_warna_netral_tidak_mengubah_aksen():
    assert accents("#b6ff2e", "FFFFFF") is None and accents("#b6ff2e", "808080") is None


def test_ac_57_geser_ke_beat_menyisakan_bahan_bagian_lain(two):
    plan = read_json(edl.edl_path(two))
    last = plan["bagian"][0]["potongan"][-2]
    later = plan["bagian"][1]["potongan"][1]
    later["sumber"] = last["sumber"]
    later["masuk"] = round(last["keluar"] + 0.01, 4)
    later["keluar"] = later["masuk"] + 1.0
    write_json(edl.edl_path(two), plan)
    plan = edl.load(two)
    clips = edl.inventory(two, plan)
    beats = list(np.arange(0, 60, 0.5))
    item = plan["bagian"][0]["potongan"][-2]
    wished = item | {"keluar": item["masuk"] + 1.4}
    alone = event._best_length(edl.parts(plan)[0], wished, 0, clips, [], beats)
    room = event._best_length(plan, wished | {"keluar": item["keluar"]}, 0, clips, [], beats)
    assert alone / 25 > room / 25 and room / 25 <= later["masuk"] - item["masuk"] + 1e-6


def test_ac_58_teks_bicara_hilang_saat_halaman_mulai():
    words = [{"kata": "tepat", "mulai": 3.6, "selesai": 3.95}]
    assert subtitle.spans([words], [4.0, 8.0]) == [(3.6, 4.0)]
    assert subtitle.spans([words], [8.0]) == [(3.6, pytest.approx(4.35))]


def test_ac_56_hening_di_ujung_bagian_tengah(tmp_path):
    clips = {"A.mp4": (say("lampu ini tepat", 0.05), 3.0)}
    parts = [talk(seconds=1.88), page()]
    project = film(tmp_path, clips, "talking head", parts)
    assert "Bagian 1 (duduk): Potongan 1" in faults(project) and "jeda 0." in faults(project)


def test_ac_59_versi_lama_tidak_mewarisi_halaman(tmp_path):
    old, now = tmp_path / "lama", tmp_path / "edit"
    for folder in (old / "adegan-2", now / "adegan-2", now / "adegan-3"):
        (folder / "assets").mkdir(parents=True)
        for name in versi.SCENE_FILES:
            (folder / name).write_text("x", encoding="utf-8")
    versi.bring_back(now, old)
    assert [s.name for s in versi.scenes(now)] == ["adegan-2"]


# --- faults found by a third pair of eyes ---------------------------------------------------


@pytest.mark.parametrize("size", [(270, 480), (480, 270), (270, 338), (270, 270)])
def test_ac_58_sapuan_mulai_dari_gambar_yang_sama(size):
    """The whip takes over from a still picture, in every ratio."""
    wide, tall = size
    noise = np.random.default_rng(4).integers(0, 255, (12, 12, 3), np.uint8)
    image = cv2.resize(noise, size, interpolation=cv2.INTER_CUBIC)
    layar.setup(wide, True, tall)
    try:
        for way in layar.WHIPS:
            still = gabung.carried(image, 0, 6, way, True) * 255
            assert still.shape == (tall, wide, 3)
            inner = np.s_[tall // 8 : -tall // 8, wide // 8 : -wide // 8]
            assert np.abs(still[inner] - image[inner]).mean() < 6, way
            # Under way, the picture has really left its place.
            gone = gabung.carried(image, 5, 6, way, True) * 255
            assert np.abs(gone[inner] - image[inner]).mean() > 15, way
    finally:
        layar.setup(1080, False)


def test_ac_30_potongan_pindah_bagian_ketahuan(two):
    edit = two / "edit"
    versi.save(edit, "v1")
    assert versi.compare(edit, edit / "versi" / "v1") == []
    plan = read_json(edl.edl_path(two))
    plan["bagian"][0]["potongan"].append(plan["bagian"][1]["potongan"].pop(0))
    write_json(edl.edl_path(two), plan)
    assert versi.compare(edit, edit / "versi" / "v1") == [
        "Potongan C6.mp4 0:02.00: pindah dari bagian 2 ke bagian 1"
    ]
    plan["bagian"][0]["potongan"][-1]["shot"] = {"jenis": "biasa"}
    write_json(edl.edl_path(two), plan)
    assert cli.main(["versi", str(two), "--balik", "1"]) == 0
    assert read_json(edit / "versi" / "sebelum-balik-1" / "edl.json") == plan


def test_ac_30_rencana_rusak_dijelaskan(two, capsys):
    versi.save(two / "edit", "v1")
    plan = read_json(edl.edl_path(two))
    plan["bagian"][1].pop("potongan")
    write_json(edl.edl_path(two), plan)
    assert cli.main(["versi", str(two)]) == 1
    assert "Bagian 2: belum punya 'potongan'" in capsys.readouterr().err


def test_ac_56_urutan_pembicara_bebas(tmp_path):
    voice = say("ini suara lain", 0.05)
    clips = {"A.mp4": ([*say("kita bahas", 0.05), *say("lampu ini", 1.55)], 2.3)}
    clips["V.mp4"] = (voice, 1.3)
    first, second = talk(seconds=0.76), talk(start=1.5, seconds=0.76, ident=3)
    between = talk("V.mp4", 0, 1.3, "infografis", 2)
    for n, parts in enumerate(([first, between, second], [between, first, second])):
        project = film(tmp_path / str(n), clips, "talking head", parts, ["V.mp4"])
        assert faults(project) == ""
    # One recording may still not run backwards.
    project = film(tmp_path / "mundur", clips, "talking head", [second, between, first], ["V.mp4"])
    assert "urutannya mundur" in faults(project)


def paged(seconds, look, ident) -> dict:
    return page(seconds) | {"adegan": look, "potongan": [cut(ident, edl.BLANK, 0.0, seconds)]}


def test_ac_59_halaman_ikut_bagiannya(tmp_path, capsys):
    parts = [paged(2.0, "infografis", 1), highlight(*SHOTS), paged(2.0, "gelap", 9)]
    project = film(tmp_path, SILENT, "event", parts)
    for number, look in ((1, "infografis"), (3, "gelap")):
        assert cli.main(["adegan", "baru", str(project), look, "--bagian", str(number)]) == 0
    plan = read_json(edl.edl_path(project))
    plan["bagian"].reverse()
    write_json(edl.edl_path(project), plan)
    found = edl.parts(edl.load(project))
    assert [adegan.folder(project, found[n]).name for n in (0, 2)] == ["adegan-3", "adegan-1"]
    # A part put in front takes a folder of its own.
    plan["bagian"][1:2] = []
    plan["bagian"].insert(0, highlight(*SHOTS))
    plan["bagian"].insert(0, paged(1.0, "infografis", 20))
    write_json(edl.edl_path(project), plan)
    assert cli.main(["adegan", "baru", str(project), "infografis", "--bagian", "1"]) == 0
    assert read_json(edl.edl_path(project))["bagian"][0]["halaman"] == "adegan-5"

    def shared(plan):
        plan["bagian"][0]["halaman"] = "adegan-1"

    assert "memakai halaman adegan-1 yang sama" in told(project, shared)
    capsys.readouterr()
    assert cli.main(["adegan", "baru", str(project), "infografis", "--bagian", "2"]) == 1


def test_ac_56_halaman_untuk_highlight_ditolak(two, capsys):
    before = edl.edl_path(two).read_bytes()
    assert cli.main(["adegan", "baru", str(two), "infografis", "--bagian", "1"]) == 1
    assert "recap tidak memakai halaman" in capsys.readouterr().err
    assert edl.edl_path(two).read_bytes() == before


def test_ac_58_warna_pembicara_tidak_dari_highlight(tmp_path):
    clips = {"A.mp4": (WORDS, 2.52), "B.mp4": ([], 5.0)}
    parts = [talk(), highlight(cut(2, "B.mp4", 0.0, 4.0, {"jenis": "biasa"}))]
    project = film(tmp_path, clips, "talking head", parts, real=True)
    plan = edl.load(project)
    found = edl.inventory(project, plan)
    assert render.clip_colour(project, plan, found) == {}
    saved = read_json(project / "edit" / "warna.json")
    assert saved["acuan"] == found["A.mp4"]["sha256"]


def test_ac_57_pindah_bagian_di_beat(two):
    """A page without speech ends off the beat; --beat moves its end, not only highlights."""

    def edit(plan):
        plan["bagian"].insert(1, page(2.2))

    said = told(two, edit)
    assert "Bagian 3 (kinetik) mulai di" in said and "Bagian 2" not in said.split("mulai di")[0]
    plan, moved = periksa.fit_to_beat(two, edl.load(two))
    assert moved == 1
    assert event.part_joins(two, plan, edl.inventory(two, plan)) == []


def test_ac_57_ucapan_boleh_lepas_dari_beat(tmp_path):
    clips = SILENT | {"A.mp4": (WORDS, 2.52)}
    project = film(tmp_path, clips, "event", [talk(seconds=2.52), highlight(*SHOTS)])
    metronome(project / "lagu.wav")
    plan = edl.load(project) | {"musik": {"berkas": "lagu.wav", "masuk": 0.4}}
    assert event.part_joins(project, plan, edl.inventory(project, plan)) == []


def test_ac_18_satu_klip_menyeberang_bagian(two):
    def edit(plan):
        for part, n, start in ((0, -1, 0.0), (1, 0, 3.0), (1, 1, 5.0)):
            one = plan["bagian"][part]["potongan"][n]
            size = one["keluar"] - one["masuk"]
            one |= {"sumber": "C9.mp4", "masuk": start, "keluar": start + size}
        plan["bagian"][0]["potongan"][-1]["shot"] = {"jenis": "biasa"}
        plan["bagian"][1]["potongan"][3]["sumber"] = "C5.mp4"

    assert "3 shot berurutan" in told(two, edit)
    # A page between them breaks the row.
    assert "3 shot berurutan" not in told(two, lambda p: p["bagian"].insert(1, page(2.0)))


def test_ac_18_sisipan_di_bagian_bicara_tidak_menggeser_hitungan(tmp_path):
    clips = {f"C{n}.mp4": ([], 8.0) for n in range(6)} | {"A.mp4": (WORDS, 2.52)}
    speaker = talk()
    speaker["sisipan"] = [cut(0, "C5.mp4", at, 0.4) | {"mulai": at} for at in (0.4, 1.2, 2.0)]
    ends = [cut(2, "C1.mp4", 0.0, 1.5, {"jenis": "biasa"})]
    ends.append(cut(3, "C0.mp4", 0.0, 1.5, {"jenis": "gelap"}))
    ends.append(cut(4, "C0.mp4", 2.0, 1.2, {"jenis": "biasa"}))
    begins = [cut(5 + n, "C0.mp4", 4.0 + 2 * n, 1.0, {"jenis": "jalan"}) for n in range(2)]
    parts = [speaker, highlight(*ends), highlight(*begins, look="kinetik")]
    said = faults(film(tmp_path, clips, "talking head", parts))
    assert "3 shot berurutan mulai 0:05.56 semuanya dari C0.mp4" in said


def test_ac_56_rekaman_suara_bukan_gambar(tmp_path):
    clips = SILENT | {"V.mp4": (WORDS, 2.52)}
    items = [{"sumber": name, "masuk": 0.0} for name in ("V.mp4", "B.mp4", "C.mp4")]
    for n, shot in enumerate(
        (
            cut(5, "V.mp4", 0.0, 1.0, {"jenis": "biasa"}),
            cut(5, "B.mp4", 4.0, 1.0, {"jenis": "aksen", "isi": items}),
        )
    ):
        parts = [highlight(*SHOTS, shot), talk("V.mp4", look="infografis")]
        project = film(tmp_path / str(n), clips, "event", parts, ["V.mp4"])
        assert "V.mp4 rekaman suara, tidak punya gambar" in faults(project)


def test_ac_56_ucapan_tanpa_bagian_bicara_ketahuan(tmp_path):
    clips = SILENT | {"A.mp4": (WORDS, 2.52)}
    project = film(tmp_path, clips, "talking head", [highlight(*SHOTS), page()])
    assert "hilang tanpa catatan" in faults(project)


def test_ac_52_judul_terlambat_di_bagian_lain(tmp_path):
    clips = {f"C{n}.mp4": ([], 8.0) for n in range(4)}
    opening = highlight(*[cut(n, f"C{n}.mp4", 0.0, 1.8, {"jenis": "biasa"}) for n in (1, 2)])
    late = highlight(cut(9, "C3.mp4", 0.0, 2.0, {"jenis": "gelap"}))
    said = faults(film(tmp_path / "a", clips, "event", [opening, page(4.0), late]))
    assert "Bagian 1 (recap): judul baru terbaca di 0:08.00" in said
    opening["potongan"].pop()
    said = faults(film(tmp_path / "b", clips, "event", [opening, page(1.5), late]))
    assert "judul baru terbaca" not in said


def test_warna_kunci_harus_tulisan(two):
    assert "'warna_kunci' harus" in told(two, lambda p: p.update(warna_kunci=123456))


def test_ac_56_ucapan_sama_dipisah_highlight(tmp_path):
    line = "lampu ini sangat tepat"
    words = [*say(line, 0.05), *say(line, 2.05)]
    clips = SILENT | {"A.mp4": (words, 3.5)}
    one, two = talk(seconds=1.45), talk(start=2.0, seconds=1.45, ident=8)
    apart = film(tmp_path / "a", clips, "talking head", [one, highlight(*SHOTS), two])
    assert "dua kali" not in faults(apart)
    close = film(tmp_path / "b", clips, "talking head", [one, two | {"adegan": "studio"}])
    assert "terdengar dua kali berurutan di 0:00.05" in faults(close)
