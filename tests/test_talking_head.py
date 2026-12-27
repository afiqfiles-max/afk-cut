import cv2
import numpy as np
import pytest
import soundfile
from fixture import clip
from proyek import make, say, voiced_clip, write_brief

from afk_editor import (
    brief,
    cli,
    dinamis,
    draf,
    edl,
    media,
    montase,
    periksa,
    qc,
    render,
    serah,
    subtitle,
    transkrip,
)
from afk_editor.alat import Gagal, ffmpeg, read_json, write_json
from afk_editor.montase_alat import bahan

RETAKES = [
    *say("Halo semuanya selamat datang", 0.5),
    *say("Hal pertama yang kamu butuhkan adalah", 3),
    *say("Hal pertama yang kamu butuhkan adalah jendela dengan cahaya lembut", 6.5),
    *say("Hal pertama yang kamu butuhkan adalah jendela dengan cahaya lembut", 11.5),
    *say("Terima kasih sudah menonton", 16.5),
]


def plan_of(project):
    return edl.load(project)


def change(project, edit):
    plan = plan_of(project)
    edit(plan)
    write_json(edl.edl_path(project), plan)


def refusal(project) -> str:
    return "\n".join(periksa.problems(project))


@pytest.fixture
def paper(tmp_path):
    """A plan without video files: enough for every rule."""
    project = make(tmp_path / "proyek uji", {"A.mp4": (RETAKES, 19.0)}, real=False)
    assert cli.main(["periksa", str(project), "--draf"]) == 0
    return project


@pytest.fixture(scope="module")
def rendered(tmp_path_factory):
    words = [*say("satu dua tiga empat", 0.5), *say("lima enam tujuh delapan", 3)]
    project = make(tmp_path_factory.mktemp("jadi") / "folder berspasi", {"A.mp4": (words, 5.0)})
    assert cli.main(["periksa", str(project), "--draf"]) == 0
    assert cli.main(["render", str(project)]) == 0
    return project


def heard_again(monkeypatch, words):
    result = {"bagian": [{"kata": words}] if words else [], "bunyi_tanpa_kata": []}
    monkeypatch.setattr(transkrip, "transcribe", lambda *a, **k: result)


def test_ac_07_brief_kosong_menghentikan_render(tmp_path, capsys):
    project = make(tmp_path / "p", {"A.mp4": (RETAKES, 19.0)}, real=False)
    write_brief(project, Platform="", Durasi="<!-- belum -->")
    assert cli.main(["render", str(project)]) == 1
    message = capsys.readouterr().err
    assert "Platform" in message and "Durasi" in message and "Tujuan" not in message


def test_ac_07_event_butuh_musik_dan_momen():
    assert brief.blanks({**dict.fromkeys(brief.EVERY, "x"), "Jenis": "event"}) == list(brief.EVENT)


def test_ac_11_pengulangan_terakhir_yang_utuh(paper):
    plan = plan_of(paper)
    starts = [c["masuk"] for c in plan["potongan"]]
    assert len(starts) == 3 and starts[1] == pytest.approx(11.42, abs=0.01)
    thrown = " ".join(d["ucapan"] for d in plan["dibuang"])
    assert thrown.count("Hal pertama") == 2 and "diulang" in plan["dibuang"][0]["alasan"]


def test_ac_11_pengulangan_yang_putus_tidak_menang():
    words = [
        *say("Kita mulai dari cahaya di ruangan ini dulu", 0),
        *say("Kita mulai dari cahaya", 5),
        *say("Lalu pindah ke suara", 9),
    ]
    dropped = draf.retakes(words)
    assert set(dropped) == {8, 9, 10, 11}


def test_ec_06_kata_bermakna_dan_kata_ulang_tidak_dibuang():
    words = say("Rasanya kayak pulang ke rumah eee hari hari gitu", 0)
    cuts, thrown = draf.cut_clip("A.mp4", words, [], 10.0)
    assert [d["ucapan"] for d in thrown] == ["eee"]
    assert len(cuts) == 2


def test_kata_diulang_dua_kali_dalam_satu_napas():
    words = say("saya mau saya mau cerita soal lampu", 0)
    assert set(draf.stutters(words, set())) == {0, 1}


@pytest.mark.parametrize(
    "edit,reason",
    [
        (lambda p: p["potongan"][0].update(keluar=1.0), "tengah kata"),
        (lambda p: p["potongan"].insert(0, p["potongan"].pop()), "mundur"),
        (lambda p: p["potongan"][1].update(alasan=" "), "belum punya alasan"),
        (lambda p: p["dibuang"].clear(), "hilang tanpa catatan"),
        (lambda p: p["potongan"][0].update(masuk=0.49), "terlalu mepet"),
        (lambda p: p["potongan"][0].update(keluar=99), "di luar klip"),
        (lambda p: p["potongan"][0]["efek"].append({"jenis": "zoom", "ke": 1.1}), "efek zoom"),
        (lambda p: p["dibuang"][0].update(ucapan=""), "belum punya ucapan"),
    ],
)
def test_ac_12_rencana_yang_melanggar_ditolak(paper, edit, reason):
    assert periksa.problems(paper) == []
    change(paper, edit)
    assert reason in refusal(paper)


def test_ec_15_tanpa_profil_tanpa_efek(paper):
    zoom = {"jenis": "zoom", "ke": 1.1, "alasan": "poin utama"}
    change(paper, lambda p: p["potongan"][0]["efek"].append(zoom))
    assert "Belum ada profil" in refusal(paper)
    sizes = {"zoom_per_menit": 6, "transisi_porsi": 0.05}
    write_json(
        paper / "edit" / "gaya.json",
        {"ukuran": {k: {"nilai": v, "sumber": "uji"} for k, v in sizes.items()}},
    )
    assert periksa.problems(paper) == []
    change(paper, lambda p: [c.update(efek=[zoom]) for c in p["potongan"]])
    assert "Zoom 3 kali" in refusal(paper)


def test_ac_13_kata_terpotong_dan_kalimat_ganda(rendered):
    words = read_json(rendered / "edit" / "render.json")["kata"]
    assert qc.speech(words, words)[0] == []
    lost = [w for w in words if w["kata"] != "empat"]
    assert [f["jenis"] for f in qc.speech(words, lost)[0]] == ["kata terpotong"]
    double = [*words[:4], *words[:4], *words[4:]]
    assert "kalimat ganda" in {f["jenis"] for f in qc.speech(words, double)[0]}


def test_ac_23_subtitle_meleset_ditemukan(rendered):
    words = read_json(rendered / "edit" / "render.json")["kata"]
    late = [{**w, "mulai": w["mulai"] + 0.15} for w in words]
    assert {f["jenis"] for f in qc.speech(words, late)[0]} == {"subtitle meleset"}
    text = (rendered / "edit" / "hasil.srt").read_text(encoding="utf-8")
    assert "00:00:00,080 --> " in text and "satu dua tiga empat" in text


def test_ac_24_ejaan_nama_dari_brief():
    said = "Bersama padel merdika dan sigin jai hari ini".split()
    fixed = brief.spell(said, "Padel Merdeka; sigin jai=Siginjai")
    assert " ".join(filter(None, fixed)) == "Bersama Padel Merdeka dan Siginjai hari ini"
    assert brief.spell(["hari", "ini,"], "Sari")[0] == "hari"
    words = say("halo budi santosa.", 0)
    assert "Budi Santoso." in subtitle.srt(words, "Budi Santoso", 2)


def test_ac_25_hitam_beku_klik(tmp_path):
    clip(tmp_path / "bagus.mp4", seconds=6)
    assert qc.picture(tmp_path / "bagus.mp4", 25, [640, 360]) == []
    broken = (
        "color=black:s=640x360:r=25:d=0.2[h];[0]split[a][b];[a]trim=0:2,setpts=PTS-STARTPTS[a1]"
    )
    broken += ";[b]trim=2:4,setpts=PTS-STARTPTS,loop=25:1:20[b1];[a1][h][b1]concat=n=3:v=1[v]"
    ffmpeg(
        ["-i", tmp_path / "bagus.mp4", "-filter_complex", broken, "-map", "[v]", "-r", 25]
        + [tmp_path / "rusak.mp4"],
        "Fixture",
    )
    found = qc.picture(tmp_path / "rusak.mp4", 25, [640, 360])
    assert [f["jenis"] for f in found] == ["frame hitam", "gambar beku"]
    assert found[0]["detik"] == pytest.approx(2, abs=0.05)
    assert found[1]["detik"] == pytest.approx(3, abs=0.15)
    rate = 48000
    tone = 0.2 * np.sin(2 * np.pi * 300 * np.arange(rate * 4) / rate)
    assert qc.clicks(tone, rate, [2.0]) == []
    tone[2 * rate :] = 0.2 * np.sin(2 * np.pi * 300 * np.arange(rate * 2) / rate + 1.6)
    assert [f["detik"] for f in qc.clicks(tone, rate, [1.0, 2.0])] == [2.0]


def test_ac_25_qc_gagal_keluar_1(rendered, monkeypatch, capsys):
    heard_again(monkeypatch, [])
    assert cli.main(["qc", str(rendered)]) == 1
    assert "kata terpotong" in capsys.readouterr().err
    assert read_json(rendered / "edit" / "qc.json")["lolos"] is False


def test_ac_29_qc_menandai_penyimpangan_dari_profil(rendered, monkeypatch, capsys):
    heard_again(monkeypatch, [])
    style, note = rendered / "edit" / "gaya.json", rendered / "edit" / "BRIEF.md"
    before = note.read_text(encoding="utf-8")
    far = {key: {"nilai": 1000.0, "sumber": "uji"} for key in qc.COMPARED}
    write_json(style, {"profil": "uji", "ukuran": far, "mata": {}, "aturan": []})
    try:
        assert cli.main(["qc", str(rendered)]) == 1
        assert "menyimpang dari gaya" in capsys.readouterr().err
        report = read_json(rendered / "edit" / "qc.json")
        assert sum(f["jenis"] == "menyimpang dari gaya" for f in report["temuan"]) == 6
        assert report["lolos"] is False and report["tidak_dibandingkan"] == []
        reasons = "".join(f"- Alasan {key}: bahan uji\n" for key in qc.COMPARED)
        note.write_text(before + "\n" + reasons, encoding="utf-8")
        cli.main(["qc", str(rendered)])
        assert "menyimpang dari gaya" not in capsys.readouterr().err
    finally:
        style.unlink()
        note.write_text(before, encoding="utf-8")


def test_ac_26_loudness_dan_musik(tmp_path, monkeypatch):
    words = [*say("satu dua tiga empat lima enam", 1), *say("tujuh delapan sembilan", 7)]
    project = make(tmp_path / "p", {"A.mp4": (words, 12.0)})
    song = project / "lagu.wav"
    rng = np.random.default_rng(2)
    beat = rng.normal(0, 0.5, 48000 * 14) * (0.6 + 0.4 * np.sin(np.arange(48000 * 14) / 4000))
    soundfile.write(song, beat.clip(-1, 1), 48000)
    cut = {"id": 1, "sumber": "A.mp4", "masuk": 0.0, "keluar": 12.0, "alasan": "uji"}
    cut["jeda_sengaja"] = "musik harus terdengar naik di antara ucapan"
    plan = {"jenis": "talking head", "fps": 25, "ukuran": [1080, 1920], "potongan": [cut]}
    write_json(edl.edl_path(project), plan | {"dibuang": [], "musik": {"berkas": "lagu.wav"}})
    assert cli.main(["render", str(project)]) == 0
    faults, numbers = qc.loudness(project / "edit" / "hasil.mp4")
    assert faults == [] and numbers["lufs"] == pytest.approx(-14, abs=1)
    made = read_json(project / "edit" / "render.json")["kata"]
    faults, gap = qc.music_gap(project / "edit" / "suara", made)
    assert faults == [] and gap >= 10
    loud, rate = soundfile.read(project / "edit" / "suara" / "musik.wav")
    soundfile.write(project / "edit" / "suara" / "musik.wav", loud * 4, rate, subtype="FLOAT")
    assert qc.music_gap(project / "edit" / "suara", made)[0]


def test_ac_27_dan_14_serah(rendered, monkeypatch, capsys):
    (rendered / "edit" / "qc.json").unlink(missing_ok=True)
    finals = lambda: sorted(p.name for p in (rendered / "edit").glob("final-*"))  # noqa: E731
    assert cli.main(["serah", str(rendered)]) == 1
    assert "QC belum dijalankan" in capsys.readouterr().err
    heard_again(monkeypatch, [])
    cli.main(["qc", str(rendered)])
    assert cli.main(["serah", str(rendered)]) == 1 and finals() == []
    heard_again(monkeypatch, read_json(rendered / "edit" / "render.json")["kata"])
    before = media.sha256(rendered / "A.mp4")
    assert cli.main(["qc", str(rendered)]) == 0, capsys.readouterr().err
    assert cli.main(["serah", str(rendered)]) == 0
    assert finals() == ["final-v1.mp4", "final-v1.srt"]
    # AC-05: the whole path leaves the source untouched
    assert media.sha256(rendered / "A.mp4") == before
    change(rendered, lambda p: p["potongan"][0].update(alasan="lain"))
    assert cli.main(["serah", str(rendered)]) == 1
    assert "berubah sejak QC" in capsys.readouterr().err


def test_ac_14_dibuang_sejumlah_rencana(paper):
    plan = plan_of(paper)
    text = serah.thrown_away(plan)
    assert text.count("| A.mp4 |") == len(plan["dibuang"]) == 1
    assert "0:03.00" in text and "cahaya lembut" in text


def test_ac_05_file_asli_berubah_ditolak(tmp_path):
    project = make(tmp_path / "p", {"A.mp4": (say("satu dua", 0.5), 2.0)})
    clips = edl.inventory(project)
    plan = {"potongan": [{"sumber": "A.mp4"}]}
    assert serah.changed_sources(project, plan, clips) == []
    voiced_clip(project / "A.mp4", say("lain", 0.2), 2.0)
    assert serah.changed_sources(project, plan, clips) == ["A.mp4"]


def test_panjang_gambar_sama_dengan_rencana(rendered):
    plan = plan_of(rendered)
    info = media.probe(rendered / "edit" / "hasil.mp4")
    assert info["durasi"] == pytest.approx(edl.length(plan), abs=0.5 / plan["fps"])
    assert info["ukuran"] == [1080, 1920]


def test_efek_dan_sisipan_tidak_mengubah_panjang(tmp_path):
    project = make(tmp_path / "p", {"A.mp4": ([], 6.0), "B.mp4": ([], 4.0)})
    reason = {"alasan": "uji"}
    cuts = [
        {"masuk": 0, "keluar": 1, "efek": [{"jenis": "zoom", "dari": 1.2, "ke": 1, "durasi": 0.4}]},
        {"masuk": 2, "keluar": 3, "efek": [{"jenis": "larut", "durasi": 0.4}]},
        {"masuk": 4, "keluar": 4.5, "efek": [{"jenis": "lambat", "kecepatan": 0.5}]},
        {"masuk": 5, "keluar": 6, "efek": [{"jenis": "gelap"}, {"jenis": "kilat"}]},
    ]
    for n, cut in enumerate(cuts, 1):
        cut |= {"id": n, "sumber": "A.mp4", "suara": "bisu", **reason}
        cut["efek"] = [e | reason for e in cut["efek"]]
    insert = {"sumber": "B.mp4", "masuk": 1, "keluar": 1.8, "mulai": 0.6, **reason}
    plan = {"jenis": "motion graphic", "fps": 25, "ukuran": [1080, 1920], "potongan": cuts}
    write_json(edl.edl_path(project), plan | {"sisipan": [insert]})
    write_json(
        project / "edit" / "gaya.json",
        {"ukuran": {k: {"nilai": 60} for k in ("zoom_per_menit", "transisi_porsi")}},
    )
    write_brief(project, Jenis="motion graphic")
    assert cli.main(["render", str(project)]) == 0
    info = media.probe(project / "edit" / "hasil.mp4")
    assert info["durasi"] == pytest.approx(4, abs=0.03)


def test_ac_14_ucapan_yang_dibisukan_harus_tercatat(paper):
    slow = [{"jenis": "lambat", "kecepatan": 0.5, "alasan": "uji"}]
    for edit in ({"suara": "bisu"}, {"suara": "latar"}, {"efek": slow}):
        before = plan_of(paper)
        change(paper, lambda p, edit=edit: p["potongan"][0].update(edit))
        assert "'Halo' hilang tanpa catatan" in refusal(paper)
        write_json(edl.edl_path(paper), before)


def test_ac_11_pengulangan_tanpa_jeda(tmp_path):
    sentence = "lampu yang bagus membuat wajah kamu terlihat jauh lebih hidup di kamera,"
    words = [*say(sentence, 0.5), *say(sentence, 4.75), *say(sentence, 9.0)]
    project = make(tmp_path / "p", {"A.mp4": (words, 14.0)}, real=False)
    assert cli.main(["periksa", str(project), "--draf"]) == 0
    cuts = plan_of(project)["potongan"]
    assert len(cuts) == 1 and cuts[0]["masuk"] == pytest.approx(8.92, abs=0.05)

    def all_takes(plan):
        plan["potongan"][0]["masuk"], plan["dibuang"] = 0.4, []

    change(project, all_takes)
    assert "terdengar dua kali" in refusal(project)
    change(project, lambda p: p["potongan"][0].update(ulang_sengaja="gaya bicara"))
    assert periksa.problems(project) == []


def test_ac_11_daftar_bukan_pengulangan():
    words = [
        *say("kamu bisa pakai lampu.", 0),
        *say("kamu bisa pakai jendela.", 3),
        *say("kamu bisa pakai reflektor.", 6),
    ]
    assert draf.retakes(words) == {}


@pytest.mark.parametrize(
    "words,seconds",
    [
        (say("saya eee mau cerita soal lampu", 0.5, gap=0), 4.0),
        (say("halo semua apa kabar", 0.0), 4.0),
        (say("halo semua", 0.5, each=0.5, gap=0), 1.5),
    ],
)
def test_ac_12_draf_lolos_saat_kata_berdempetan(tmp_path, words, seconds):
    project = make(tmp_path / "p", {"A.mp4": (words, seconds)}, real=False)
    assert cli.main(["periksa", str(project), "--draf"]) == 0


@pytest.mark.parametrize(
    "said,name",
    [
        ("orang yang ramah sekali", "Rahma"),
        ("Ramah sekali orangnya", "Rahma"),
        ("saya cinta kamu", "Sinta"),
        ("hasilnya bagus", "Bagas"),
        ("usaha mandiri", "Andri"),
        ("kami universitas negeri baik", "Universitas Terbuka"),
    ],
)
def test_ac_24_kata_biasa_tidak_menjadi_nama(said, name):
    assert " ".join(brief.spell(said.split(), name)) == said


def test_ac_24_nama_yang_terpecah_atau_salah_huruf():
    assert brief.spell(
        "di sigin jai hari ini".split(), "Siginjai"
    ) == "di Siginjai  hari ini".split(" ")
    assert brief.spell("bersama Sintha hari ini".split(), "Sinta")[1] == "Sinta"


@pytest.mark.parametrize(
    "text,span",
    [
        ("45 detik", (45, 45)),
        ("30-60 detik", (30, 60)),
        ("1 menit 30 detik", (90, 90)),
        ("90 detik (1,5 menit)", (90, 90)),
        ("30 detik sampai 1 menit", (30, 60)),
        ("1-2 menit", (60, 120)),
        ("1:30", (90, 90)),
        ("bebas", None),
        ("60 detik, 9:16", (60, 60)),
        ("satu menit", (60, 60)),
        ("setengah menit", (30, 30)),
    ],
)
def test_durasi_di_brief(text, span):
    assert brief.seconds(text) == span


@pytest.mark.parametrize(
    "edit",
    [
        lambda p: p["potongan"][0].pop("masuk"),
        lambda p: p["potongan"][0].update(masuk="0:01"),
        lambda p: p["potongan"][0].update(efek=None),
        lambda p: p["potongan"][0].update(efek=["zoom"]),
        lambda p: p["potongan"][0].update(fokus="kiri"),
        lambda p: p.update(potongan={"a": 1}),
        lambda p: p.update(fps="25"),
        lambda p: p["potongan"][0].pop("id"),
        lambda p: p["potongan"][0].update(warna="gelap"),
        lambda p: p.update(musik={"berkas": "a.mp3", "masuk": "0:10"}),
        lambda p: p.update(teks="x"),
        lambda p: p.update(teks={"posisi": "bawah"}),
        lambda p: p.update(teks={"ukuran": "x"}),
        lambda p: p.update(teks={"warna": "putih"}),
        lambda p: p.update(ukuran=[1081, 1921]),
        lambda p: p.update(sisipan=[{"sumber": "A.mp4", "masuk": 0, "keluar": 1}]),
    ],
)
def test_rencana_salah_bentuk_dijelaskan(paper, edit):
    change(paper, edit)
    with pytest.raises(Gagal, match="salah bentuk"):
        periksa.problems(paper)


@pytest.mark.parametrize("where", ["potongan", "sisipan"])
@pytest.mark.parametrize("kind", ["lambat", "cepat"])
@pytest.mark.parametrize("pace", [{}, {"kecepatan": 0}, {"kecepatan": -1}, {"kecepatan": None}])
def test_efek_tanpa_kecepatan_dijelaskan(paper, capsys, where, kind, pace):
    def edit(plan):
        effect = {"jenis": kind, "alasan": "uji"} | pace
        over = {"sumber": "A.mp4", "masuk": 0.0, "keluar": 1.0, "mulai": 0.2, "alasan": "uji"}
        plan["sisipan"] = [over]
        plan[where][0]["efek"] = [effect]

    change(paper, edit)
    assert cli.main(["periksa", str(paper)]) == 1
    said = capsys.readouterr().err
    assert f"{where} ke-1" in said and "'kecepatan'" in said and kind in said


def test_rencana_harus_cocok_dengan_brief(paper):
    good = plan_of(paper)
    for edit, reason in (
        ({"jenis": "Talking Head"}, "'jenis'"),
        ({"jenis": "event"}, "'jenis'"),
        ({"ukuran": [640, 360]}, "'ukuran'"),
    ):
        write_json(edl.edl_path(paper), good | edit)
        assert reason in refusal(paper)


def test_efek_di_sisipan_ikut_diperiksa(paper):
    base = {"sumber": "A.mp4", "masuk": 0.0, "keluar": 1.0, "mulai": 0.2, "alasan": "uji"}
    for effect, reason in (
        ({"jenis": "ngawur", "alasan": "x"}, "tidak dikenal"),
        ({"jenis": "zoom", "ke": 1.3}, "belum punya alasan"),
        ({"jenis": "zoom", "alasan": "x"}, "zoom butuh"),
        ({"jenis": "zoom", "ke": 1.3, "alasan": "x"}, "Belum ada profil"),
        ({"jenis": "lambat", "kecepatan": 0.2, "alasan": "x"}, "melewati akhir"),
    ):
        start = 8.0 if effect["jenis"] == "lambat" else 0.2
        change(
            paper, lambda p, e=effect, s=start: p.update(sisipan=[base | {"mulai": s, "efek": [e]}])
        )
        assert reason in refusal(paper), effect


def test_ac_13_kata_tengah_hilang_dan_dengar_ulang():
    names = "a1 b2 c3 d4 e5 f6 g7 h8".split()
    words = [
        {"kata": k, "mulai": i * 0.4, "selesai": i * 0.4 + 0.3, "potongan": i // 4}
        for i, k in enumerate(names)
    ]
    one = [{**w, "potongan": 0} for w in words]
    lost = qc.speech(one, [one[0], *one[4:]])[0]
    assert [f["jenis"] for f in lost] == ["kata terpotong"] * 3
    double = qc.speech(words, [*words[:4], *words[2:4], *words[4:]])[0]
    assert "kalimat ganda" in {f["jenis"] for f in double}
    late = [{**w, "mulai": w["mulai"] + (0.12 if i == 2 else 0)} for i, w in enumerate(words)]
    assert [f["jenis"] for f in qc.speech(words, late)[0]] == ["subtitle meleset"]
    # A second listen clears a slip of the recogniser, and confirms a real fault.
    assert qc.speech(words, late, lambda w: words)[0] == []
    assert len(qc.speech(words, late, lambda w: late)[0]) == 1
    assert qc.speech(words, late, None, {"c3"})[0] == []


def test_kata_sudah_dicek_butuh_alasan():
    line = {"Kata sudah dicek": "Tirai=cocok dengan sumber; gitu; lampu="}
    assert qc.checked_words(line) == {"tirai"}


def test_ac_25_subtitle_tidak_menutupi_gambar_rusak(tmp_path):
    words = say("satu dua tiga empat lima enam tujuh delapan sembilan sepuluh", 0.2)
    project = make(tmp_path / "p", {"A.mp4": (words, 4.0)})
    broken = "drawbox=c=black:t=fill:enable='between(t,1,1.4)',trim=0:2,loop=30:1:49,setpts=N/25/TB"
    ffmpeg(["-i", project / "A.mp4", "-vf", broken, "-t", 4, project / "B.mp4"], "Fixture")
    (project / "B.mp4").replace(project / "A.mp4")
    assert cli.main(["periksa", str(project), "--draf"]) == 0
    assert cli.main(["render", str(project)]) == 0
    found = qc.pictures(project / "edit", plan_of(project), 0.0)
    assert {f["jenis"] for f in found} == {"frame hitam", "gambar beku"}


def test_ec_02_gambar_yang_mulai_terlambat_tetap_sinkron(tmp_path):
    """The picture stream starts 0.4 s after the sound; a flash marks one shared moment."""
    source = "color=black:s=320x180:r=25:d=5,drawbox=c=white:t=fill:enable='between(t,1.6,1.8)'"
    ffmpeg(["-f", "lavfi", "-i", source, "-pix_fmt", "yuv420p", tmp_path / "v.mp4"], "Fixture")
    late = ["-itsoffset", 0.4, "-i", tmp_path / "v.mp4", "-f", "lavfi", "-i", "anullsrc=d=5"]
    project = make(tmp_path / "p", {"A.mp4": ([], 5.0)}, real=False)
    ffmpeg([*late, "-t", 5, "-map", "0:v", "-map", "1:a", project / "A.mp4"], "Fixture")
    clip = media.probe(project / "A.mp4") | {"sha256": "x"}
    cut = {"sumber": "A.mp4", "masuk": 0.0, "keluar": 4.0, "jumlah": 100}
    plan = {"fps": 25, "ukuran": [320, 180]}
    made = render.segment(project, cut, None, plan, {"A.mp4": clip}, (None, {}))
    light = [f.mean() for f in media.frames(made, None, 32, 18)]
    assert len(light) == 100 and int(np.argmax(np.array(light) > 128)) == pytest.approx(50, abs=1)


def test_larut_dibuat_ulang_saat_shot_sebelumnya_berubah(tmp_path):
    project = make(tmp_path / "p", {"A.mp4": ([], 3.0)})
    clips = edl.inventory(project)
    melt = [{"jenis": "larut", "alasan": "uji"}]
    cut = {"sumber": "A.mp4", "masuk": 2.0, "keluar": 2.4, "jumlah": 10, "efek": melt}
    before = {"sumber": "A.mp4", "masuk": 0.0, "keluar": 1.0}
    plan = {"fps": 25, "ukuran": [180, 320]}
    one = render.segment(project, cut, before, plan, clips, (None, {}))
    two = render.segment(project, cut, before | {"fokus": [0, 0.5]}, plan, clips, (None, {}))
    assert one != two


def test_ac_13_dua_kata_hilang_dan_kata_ingkar():
    names = "harga sewa itu tidak pernah naik lagi".split()
    words = [
        {"kata": k, "mulai": i * 0.4, "selesai": i * 0.4 + 0.3, "potongan": 0}
        for i, k in enumerate(names)
    ]
    assert len(qc.speech(words, words[:4] + words[6:])[0]) == 2
    assert "'tidak'" in qc.speech(words, words[:3] + words[4:])[0][0]["rincian"]
    assert qc.speech(words, words[:1] + words[2:])[0] == []


def test_ubah_ukuran_gambar_bukan_zoom(paper):
    crop = [{"jenis": "zoom", "dari": 1.2, "ke": 1.2, "alasan": "ganti ukuran"}]
    change(paper, lambda p: p["potongan"][0].update(efek=crop))
    assert periksa.problems(paper) == []


def test_buangan_selalu_lengkap(paper):
    change(paper, lambda p: p["dibuang"][0].pop("ucapan"))
    assert "belum punya ucapan" in refusal(paper)


def test_alasan_tidak_memaksa_render_ulang(paper):
    before = render.plan_code(paper)
    path = brief.path_of(paper)
    path.write_text(path.read_text("utf-8") + "- Alasan terang: ruangan gelap\n", "utf-8")
    assert render.plan_code(paper) == before
    path.write_text(path.read_text("utf-8") + "- Ejaan nama: Rahma\n", "utf-8")
    assert render.plan_code(paper) != before


def test_ac_30_warna_klip_lain_tidak_berubah(tmp_path):
    project = make(tmp_path / "p", {"A.mp4": ([], 4.0), "B.mp4": ([], 4.0)})
    clips = edl.inventory(project)
    for n, (name, shot) in enumerate(clips.items()):
        proxy = project / "edit" / "proxy" / f"{shot['id']}.mp4"
        proxy.parent.mkdir(exist_ok=True)
        shot["sha256"] = name
        look = f"eq=brightness={-0.1 * n}"
        ffmpeg(["-i", project / name, "-vf", look, "-an", proxy], "Fixture")
    cuts = [
        {"id": 1, "sumber": "A.mp4", "masuk": 0.0, "keluar": 2.0},
        {"id": 2, "sumber": "B.mp4", "masuk": 0.0, "keluar": 1.5},
    ]
    plan = {"jenis": "talking head", "potongan": cuts}
    first = render.clip_colour(project, plan, clips)
    assert set(first) == {"B.mp4"}
    cuts[0]["keluar"] = 0.5
    assert render.clip_colour(project, plan, clips) == first
    assert render.clip_colour(project, plan | {"potongan": cuts[1:]}, clips) == first
    # The reference clip was never measured and has left the folder: another one takes over.
    write_json(project / "edit" / "warna.json", {"acuan": "hilang", "rata": {}})
    assert render.clip_colour(project, plan | {"potongan": cuts[1:]}, clips) == {}


def test_ev_04_rekaman_bersih_hampir_tidak_disentuh(tmp_path):
    words = say("hari ini kita bahas cahaya. kamu cukup duduk dekat jendela.", 0.5)
    project = make(tmp_path / "p", {"A.mp4": (words, words[-1]["selesai"] + 0.5)}, real=False)
    assert cli.main(["periksa", str(project), "--draf"]) == 0
    plan = plan_of(project)
    assert len(plan["potongan"]) == 1 and plan["dibuang"] == []
    assert not plan["potongan"][0].get("efek")


def test_sisipan_tidak_menggeser_gambar_dari_suara(tmp_path):
    """Every frame has its own brightness, far from its neighbours, so one frame late is visible."""
    project = make(tmp_path / "p", {"A.mp4": ([], 5.0), "B.mp4": ([], 5.0)}, real=False)
    for name, step in (("A", 37), ("B", 61)):
        source = f"nullsrc=s=64x64:r=25:d=4,geq=lum='16+mod(N*{step},200)':cb=128:cr=128"
        coding = ["-pix_fmt", "yuv420p", "-qp", 0]
        ffmpeg(["-f", "lavfi", "-i", source, *coding, project / f"{name}.mp4"], "Fixture")
    clips = {n: media.probe(project / n) | {"sha256": n, "id": n} for n in ("A.mp4", "B.mp4")}
    cut = {"id": 1, "sumber": "A.mp4", "masuk": 0.0, "keluar": 4.0}
    plan = {"jenis": "event", "fps": 25, "ukuran": [64, 64], "potongan": [cut]}
    spans = [(0.4, 0.0, 0.4), (1.2, 1.0, 1.2), (1.4, 2.0, 2.4), (2.4, 3.0, 3.6), (3.4, 0.6, 0.9)]
    plan["sisipan"] = [
        {"sumber": "B.mp4", "masuk": a, "keluar": b, "mulai": s} for s, a, b in spans
    ]
    pieces = render.picture_pieces(project, plan, clips, (None, {}), lambda text: None)
    listing = project / "edit" / "bagian" / "urutan.ffconcat"
    render.concat_list(pieces, 25, listing)
    joined = tmp_path / "hasil.mkv"
    feed = ["-f", "concat", "-safe", 0, "-i", listing]
    ffmpeg([*feed, "-r", 25, "-frames:v", 100, "-c:v", "ffv1", joined], "Fixture")
    shown = [f.mean() for f in media.frames(joined, None, 32, 32)]
    table = {n: [f.mean() for f in media.frames(project / n, None, 32, 32)] for n in clips}
    assert len(shown) == 100
    for piece in edl.seen(plan):
        first = round(edl.footage(piece, 25)[0] * 25)
        for k in range(piece.count):
            assert shown[piece.start + k] == pytest.approx(
                table[piece.item["sumber"]][first + k], abs=10
            )


def test_sisipan_berurutan_tanpa_kedip():
    cut = {"id": 1, "sumber": "A.mp4", "masuk": 0.0, "keluar": 5.0}
    covers = [
        {"sumber": "B.mp4", "masuk": 0.0, "keluar": 1.0, "mulai": 1.7},
        {"sumber": "C.mp4", "masuk": 0.0, "keluar": 1.0, "mulai": 2.7},
    ]
    seen = edl.seen({"fps": 25, "potongan": [cut], "sisipan": covers})
    assert [p.item["sumber"][0] for p in seen] == ["A", "B", "C", "A"]


def test_grafis_tampil_tepat_di_frame_sambungan(tmp_path):
    """A title that ends or starts with a cut may not spill one frame past it."""
    project = make(tmp_path / "p", {"A.mp4": ([], 5.0)}, real=False)
    black = "color=black:s=64x64:r=25:d=4"
    ffmpeg(["-f", "lavfi", "-i", black, "-pix_fmt", "yuv420p", project / "A.mp4"], "Fixture")
    clips = {"A.mp4": media.probe(project / "A.mp4") | {"sha256": "A", "id": "A"}}
    cut = {"id": 1, "sumber": "A.mp4", "masuk": 0.0, "keluar": 3.0}
    cover = {"sumber": "A.mp4", "masuk": 3.0, "keluar": 3.8, "mulai": 0.6}
    plan = {"jenis": "event", "fps": 25, "ukuran": [64, 64], "potongan": [cut]}
    plan |= {"sisipan": [cover], "grafis": [{"nama": "judul", "mulai": 1.4}]}
    title = project / edl.GRAPHICS / "judul.mov"
    title.parent.mkdir(parents=True)
    white = "color=white:s=64x64:r=25:d=0.4,format=yuva444p10le"
    ffmpeg(["-f", "lavfi", "-i", white, "-c:v", "prores_ks", title], "Fixture")
    pieces = render.picture_pieces(project, plan, clips, (None, {}), lambda text: None)
    listing = project / "edit" / "bagian" / "urutan.ffconcat"
    render.concat_list(pieces, 25, listing)
    # The sound comes second, so graphics count from the third input.
    quiet = ["-f", "lavfi", "-i", "anullsrc"]
    inputs, graph = render.overlays(project, plan)
    feed = ["-f", "concat", "-safe", 0, "-i", listing, *quiet, *inputs]
    joined = tmp_path / "hasil.mkv"
    ffmpeg(
        [*feed, "-filter_complex", f"{graph}format=yuv420p[v]", "-map", "[v]"]
        + ["-r", 25, "-frames:v", 75, "-c:v", "ffv1", joined],
        "Fixture",
    )
    lit = [n for n, f in enumerate(media.frames(joined, None, 32, 32)) if f.mean() > 128]
    assert lit == list(range(35, 45))


@pytest.mark.parametrize("fps", [25, 30])
@pytest.mark.parametrize("way", ["render", "dinamis", "montase"])
def test_ac_03_klip_rebah_tegak_di_semua_jalur_render(tmp_path, fps, way):
    """1440x1080 with wide pixels, lying down: one round disc and red on top must come out."""
    shape = "geq=r='if(lt(X,360),255,if(lt(hypot((X-900)*4/3,Y-540),240),255,0))'"
    shape += ":g='if(lt(X,360),0,if(lt(hypot((X-900)*4/3,Y-540),240),255,0))':b=0"
    clip(tmp_path / "a.mp4", 1, "1440x1080", fps, "black", extra=("-vf", f"{shape},setsar=4/3"))
    info = media.turned(media.probe(tmp_path / "a.mp4"), "kanan")
    clips = {"a.mp4": {**info, "id": "a", "sha256": "x"}}
    assert info["ukuran"] == [1080, 1920]
    size = (540, 960)
    cut = {"id": 1, "sumber": "a.mp4", "masuk": 0.2, "keluar": 0.6, "jumlah": 10, "efek": []}
    plan = {"fps": 25, "ukuran": list(size), "potongan": [cut], "jenis": "event"}
    if way == "render":
        render.steady(tmp_path, plan, clips, None, lambda *_: None)
        made = render.segment(tmp_path, cut, None, plan, clips, (None, {}))
        frame = media.frame_at(made, 0.2, *size)
    elif way == "dinamis":
        spec = {"ukuran": size, "fokus": [0.5, 0.5], "fps_sumber": fps, "besar": 1.0, "hdr": None}
        spec |= {"lut": None, "warna_klip": None, "warna": None, "sumber": "a.mp4"}
        frame = next(dinamis.decode(tmp_path, spec | media.standing(info), 5, 1, size))[..., ::-1]
    else:
        spec = montase._footage(tmp_path, plan, clips, None, "a.mp4")
        footage = bahan.Clip(spec | {"awal": 0.2, "akhir": 0.5})
        frame = cv2.resize(footage.at(2), size)[..., ::-1]
    assert frame[60, 270, 0] > 150 and frame[60, 270, 1] < 90
    disc = frame[300:, :, 1] > 128
    height, width = np.ptp(np.where(disc.any(axis=1))), np.ptp(np.where(disc.any(axis=0)))
    assert width == pytest.approx(240, abs=8) and height == pytest.approx(width, abs=6)
