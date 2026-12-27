import io
import json
import re
import urllib.error

import numpy as np
import pytest
import soundfile
from proyek import make, write_brief

from afk_editor import cli, edl, event, media, momen, musik, periksa, render, serah
from afk_editor.alat import Gagal, ffmpeg, read_json, write_json

ID = "d287ca44-a7ed-4379-bcf4-166fbc4d2148"
SONG = {
    "id": ID,
    "title": "Lagu\nUji | satu",
    "creator": "Pembuat",
    "url": "https://contoh.test/lagu.mp3",
    "license": "by",
    "license_version": "4.0",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "foreign_landing_url": "https://contoh.test/lagu",
    "duration": 60000,
    "filetype": "mp3",
}


def metronome(path, bpm=120.0, seconds=30.0, first=0.4, rate=48000):
    sound = np.random.default_rng(3).normal(0, 0.002, round(seconds * rate))
    truth = np.arange(first, seconds - 0.1, 60 / bpm)
    t = np.arange(round(0.08 * rate)) / rate
    for n, at in enumerate(truth):
        hit = np.sin(2 * np.pi * (110 if n % 4 else 80) * t) * np.exp(-t * 40) * 0.8
        start = round(at * rate)
        sound[start : start + len(hit)] += hit
    soundfile.write(path, sound, rate)
    return truth


def scores(project, seed=0):
    """Fake score files, so choosing moments is tested without rendering proxies."""
    rng = np.random.default_rng(seed)
    clips = edl.inventory(project)
    for clip in clips.values():
        rows = [
            {"detik": s, "tajam": float(rng.uniform(50, 100)), "goyang": 1.0, "terang": 120}
            for s in range(int(clip["durasi"]))
        ]
        sound = rng.uniform(-40, -35, len(rows)).tolist()
        write_json(
            project / "edit" / "proxy" / f"{clip['id']}.skor.json",
            {"gambar": rows, "suara_db": sound},
        )
        clip |= {"skor": {"tajam": 80.0}, "masalah": []}
    write_json(project / "edit" / "inventaris.json", {"klip": clips})
    return clips


@pytest.fixture
def event_plan(tmp_path):
    """Eight clips cut to a 120 BPM song in shots of one to three beats."""
    project = make(tmp_path / "acara uji", {f"C{n}.mp4": ([], 8.0) for n in range(8)}, real=False)
    scores(project)
    metronome(project / "lagu.wav")
    write_json(
        project / "edit" / "momen.json",
        {
            "momen": [
                {"nomor": n + 1, "sumber": f"C{n}.mp4", "detik": 2.4, "cacat": []} for n in range(8)
            ]
        },
    )
    write_brief(project, Jenis="event", Rasio="16:9", Musik="lagu.wav", **{"Momen wajib": "1, 4"})
    sizes = [1.4, 0.5, 1.0, 0.5, 1.5, 0.5, 1.0, 2.0]
    cuts = [
        {"id": n + 1, "sumber": f"C{n}.mp4", "masuk": 2.0, "keluar": 2.0 + size}
        | {"alasan": "uji", "suara": "latar", "efek": []}
        for n, size in enumerate(sizes)
    ]
    plan = {"jenis": "event", "fps": 25, "ukuran": [1920, 1080], "potongan": cuts}
    write_json(edl.edl_path(project), plan | {"musik": {"berkas": "lagu.wav", "masuk": 0.0}})
    return project


def refused(project, edit) -> str:
    plan = edl.load(project)
    edit(plan)
    write_json(edl.edl_path(project), plan)
    return "\n".join(periksa.problems(project))


@pytest.mark.parametrize("clips,seconds,photos", [(40, 5.0, 24), (15, 5.0, 15), (3, 40.0, 12)])
def test_ac_15_jumlah_dan_sebaran_momen(tmp_path, clips, seconds, photos):
    names = {f"C{n}.mp4": ([], seconds) for n in range(clips)}
    project = make(tmp_path / "p", names, real=False)
    found = momen.seconds_of(project, scores(project))
    momen.rate(found)
    chosen = momen.choose(found)
    assert len(chosen) == photos
    assert len({c["sumber"] for c in chosen}) == min(clips, photos)
    if clips == 40:
        orders = [c["urutan"] for c in chosen]
        assert min(orders) <= 1 and max(orders) >= 38


def test_ac_15_sorak_mengangkat_momen(tmp_path):
    project = make(tmp_path / "p", {"A.mp4": ([], 30.0)}, real=False)
    clips = scores(project)
    path = project / "edit" / "proxy" / f"{clips['A.mp4']['id']}.skor.json"
    score = read_json(path)
    score["suara_db"][17] = -10
    write_json(path, score)
    found = momen.seconds_of(project, clips)
    momen.rate(found)
    assert max(found, key=lambda f: f["nilai"])["detik"] == 17.5


def test_ac_15_halaman_momen(tmp_path):
    project = tmp_path / "acara & uji"
    project.mkdir()
    for n in range(2):
        source = f"testsrc2=s=640x360:r=25:d=20,hue=h={n * 90}"
        target = project / f"Klip {n} & é.mp4"
        ffmpeg(["-f", "lavfi", "-i", source, "-pix_fmt", "yuv420p", target], "Fixture")
    assert cli.main(["baca", str(project), "--tanpa-transkrip"]) == 0
    assert cli.main(["momen", str(project)]) == 0
    text = (project / "edit" / "momen.html").read_text(encoding="utf-8")
    assert re.findall(r"<b>(\d+)</b>", text) == [str(n) for n in range(1, 13)]
    assert len(re.findall(r"<figcaption>Klip \d &amp; é\.mp4 · 0:\d\d\.\d\d", text)) == 12
    assert "font-size:40px" in text and list((project / "edit" / "lembar").glob("momen-*.jpg"))


def test_ac_16_momen_wajib(event_plan):
    assert periksa.problems(event_plan) == []
    message = refused(event_plan, lambda p: p["potongan"][3].update(masuk=5.0, keluar=5.5))
    assert "Momen wajib 4 (C3.mp4 0:02.40) belum terlihat" in message
    write_brief(event_plan, Jenis="event", Rasio="16:9", Musik="lagu.wav", **{"Momen wajib": "99"})
    assert "Momen wajib 99 tidak ada" in "\n".join(periksa.problems(event_plan))


def test_ec_10_momen_buram_dibuat_pendek(event_plan):
    path = event_plan / "edit" / "momen.json"
    data = read_json(path)
    data["momen"][0]["cacat"] = ["buram"]
    write_json(path, data)
    assert periksa.problems(event_plan) == []
    assert "Momen wajib 1 buram" in "\n".join(serah.remarks(event_plan, edl.load(event_plan)))
    assert "Pendekkan" in refused(event_plan, lambda p: p["potongan"][0].update(keluar=4.4))


@pytest.mark.parametrize("bpm", [92, 120, 128])
def test_ac_17_peta_beat(tmp_path, bpm):
    truth = metronome(tmp_path / "m.wav", bpm)
    found = musik.beat_map(tmp_path / "m.wav")
    assert found["jelas"]
    gaps = [np.abs(truth - b).min() for b in found["beat"]]
    assert max(gaps) <= 0.02 and len(found["beat"]) >= len(truth) - 3


def test_ac_17_lagu_tanpa_beat_tidak_dipaksa(tmp_path, event_plan):
    noise = np.random.default_rng(5).normal(0, 0.1, 48000 * 30)
    soundfile.write(event_plan / "lagu.wav", noise, 48000)
    assert not musik.beat_map(event_plan / "lagu.wav")["jelas"]
    assert periksa.problems(event_plan) == []


def test_ac_17_potongan_di_beat(event_plan):
    message = refused(
        event_plan, lambda p: [c.update(keluar=c["keluar"] + 0.2) for c in p["potongan"][:4]]
    )
    assert "sambungan montage jatuh di beat" in message and "minimal 80%" in message
    assert cli.main(["periksa", str(event_plan), "--beat"]) == 0


def test_ac_17_cuplikan_ucapan_dikecualikan(event_plan):
    clips = edl.inventory(event_plan)
    words = [{"kata": "halo", "mulai": 2.1, "selesai": 2.4}]
    write_json(
        event_plan / "edit" / "transkrip" / f"{clips['C1.mp4']['id']}.json",
        {"bagian": [{"kata": words}], "bunyi_tanpa_kata": []},
    )
    plan = edl.load(event_plan)
    assert event.excerpts(event_plan, plan, clips) == set()
    plan["potongan"][1]["suara"] = "asli"
    assert event.excerpts(event_plan, plan, clips) == {1}
    # One stray word in a long shot does not free it from the beat.
    plan["potongan"][1]["keluar"] = 3.5
    assert event.excerpts(event_plan, plan, clips) == set()


def test_shot_tidak_boleh_sama_panjang(event_plan):
    message = refused(
        event_plan,
        lambda p: [c.update(keluar=2.9 if n == 0 else 2.5) for n, c in enumerate(p["potongan"])],
    )
    assert "sama panjang" in message


def test_ac_18_footage_dua_kali_dan_tiga_berurutan(event_plan):
    def again(plan):
        plan["potongan"][5].update(sumber="C0.mp4", masuk=2.2, keluar=2.7)

    assert "C0.mp4 0:02.20-0:02.68 dipakai dua kali" in refused(event_plan, again)

    def three(plan):
        for n, start in ((5, 4.0), (6, 5.0), (7, 6.0)):
            size = plan["potongan"][n]["keluar"] - plan["potongan"][n]["masuk"]
            plan["potongan"][n].update(sumber="C5.mp4", masuk=start, keluar=start + min(size, 1))

    assert "semuanya dari C5.mp4" in refused(event_plan, three)


def test_ec_04_klip_berangin_tidak_didengar(event_plan):
    path = event_plan / "edit" / "inventaris.json"
    data = read_json(path)
    data["klip"]["C2.mp4"]["masalah"] = ["berangin atau berdengung keras"]
    write_json(path, data)
    assert periksa.problems(event_plan) == []
    assert "berangin" in refused(event_plan, lambda p: p["potongan"][2].update(suara="asli"))


def test_ec_12_lagu_lebih_pendek(event_plan):
    metronome(event_plan / "lagu.wav", seconds=8.2)
    message = "\n".join(periksa.problems(event_plan))
    assert "Musik habis di 0:08.20" in message


def openverse(monkeypatch, answers):
    asked = []

    def fake(request, timeout):
        asked.append(request)
        answer = answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return io.BytesIO(answer if isinstance(answer, bytes) else json.dumps(answer).encode())

    monkeypatch.setattr(musik.urllib.request, "urlopen", fake)
    return asked


def test_ac_19_hanya_lisensi_yang_boleh(monkeypatch, capsys):
    kinds = ["cc0", "pdm", "by", "by-nc", "by-nd", "by-sa", "by-nc-sa", "sampling+", None]
    results = [SONG | {"license": k, "title": f"judul {k}"} for k in kinds]
    results.append(SONG | {"creator": None, "title": "tanpa pembuat"})
    asked = openverse(monkeypatch, [{"results": results}])
    assert cli.main(["musik", "cari", "gitar pelan"]) == 0
    text = capsys.readouterr().out
    assert [k for k in kinds if f"judul {k} " in text] == ["cc0", "pdm", "by"]
    assert "tanpa pembuat" not in text and "license=cc0%2Cpdm%2Cby" in asked[0].full_url


def test_ac_19_ambil_mencatat_kredit(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(musik, "home", lambda: tmp_path / "rumah")
    openverse(monkeypatch, [SONG, b"isi lagu", SONG])
    project = tmp_path / "p"
    for _ in range(2):
        assert cli.main(["musik", "ambil", str(project), ID]) == 0
    text = (project / "edit" / "KREDIT.md").read_text(encoding="utf-8")
    assert text.count("- Judul: Lagu Uji satu") == 1
    for part in ("Pembuat: Pembuat", "CC BY 4.0 (https://", "Tautan: https://contoh.test/lagu"):
        assert part in text
    song = next((tmp_path / "rumah" / "musik").iterdir())
    assert song.read_bytes() == b"isi lagu"
    plan = {"musik": {"berkas": str(song)}}
    assert not musik.uncredited(project, plan)
    (project / "edit" / "KREDIT.md").unlink()
    assert musik.uncredited(project, plan)


def test_ac_19_lisensi_berubah_saat_diambil(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(musik, "home", lambda: tmp_path)
    openverse(monkeypatch, [SONG | {"license": "by-nc"}])
    assert cli.main(["musik", "ambil", str(tmp_path / "p"), ID]) == 1
    assert "tidak boleh dipakai" in capsys.readouterr().err and not (tmp_path / "musik").exists()


@pytest.mark.parametrize(
    "answer", [urllib.error.URLError("putus"), TimeoutError("lama"), b"<html>", {"results": []}]
)
def test_ec_11_pencarian_gagal_pakai_suara_asli(monkeypatch, capsys, answer):
    openverse(monkeypatch, [answer])
    assert cli.main(["musik", "cari", "apa saja"]) == 1
    assert "tanpa musik" in capsys.readouterr().err


def test_ec_11_serah_menyebut_musik_belum_ada(event_plan):
    plan = edl.load(event_plan)
    del plan["musik"]
    assert "Musik belum ada" in serah.remarks(event_plan, plan)[0]


def test_alamat_bukan_https_ditolak():
    with pytest.raises(Gagal, match="bukan https"):
        musik.fetch("file:///C:/rahasia.txt")


def test_beat_dari_lagu_yang_dipotong_awalnya(event_plan):
    plan = edl.load(event_plan)
    plan["musik"]["masuk"] = 0.25
    write_json(edl.edl_path(event_plan), plan)
    assert "jatuh di beat" in "\n".join(periksa.problems(event_plan))
    assert cli.main(["periksa", str(event_plan), "--beat"]) == 0
    assert (
        media.sha256(event_plan / "lagu.wav") == read_json(event_plan / "edit/beat.json")["sha256"]
    )


def cover(source, start, end, at):
    return {"sumber": source, "masuk": start, "keluar": end, "mulai": at, "alasan": "uji"}


def test_ac_16_momen_tertutup_sisipan(event_plan):
    message = refused(event_plan, lambda p: p.update(sisipan=[cover("C7.mp4", 6.0, 7.4, 0.0)]))
    assert "Momen wajib 1" in message and "sisipan" in message


@pytest.mark.parametrize(
    "text,numbers",
    [
        ("1-5", [1, 2, 3, 4, 5]),
        ("1 sampai 3, 7", [1, 2, 3, 7]),
        ("semua", list(range(1, 9))),
        ("1, 5 (yang 2 orang ketawa)", [1, 5]),
        ("3, 7 dan 8 (rekomendasi)", [3, 7, 8]),
        ("tidak ada", []),
        ("", []),
    ],
)
def test_ac_16_cara_menulis_nomor(event_plan, text, numbers):
    assert momen.wanted(event_plan, {"Momen wajib": text}) == numbers


def test_ac_16_nomor_yang_tidak_terbaca(event_plan):
    for text in ("yang ada anaknya", "semua kecuali 3", "terserah, tapi 3 wajib", "12-3, 5"):
        with pytest.raises(Gagal, match="tidak terbaca"):
            momen.wanted(event_plan, {"Momen wajib": text})


def test_ac_16_lembar_tidak_dinomori_ulang(event_plan, capsys):
    assert cli.main(["momen", str(event_plan)]) == 1
    assert "--timpa" in capsys.readouterr().err


def test_ac_17_sisipan_ikut_dihitung_dan_ikut_bergeser(event_plan):
    two = [("C0.mp4", 0.0, 8.0), ("C1.mp4", 0.0, 7.0)]

    def flood(plan):
        plan["potongan"] = [
            {"id": n, "sumber": s, "masuk": a, "keluar": b, "alasan": "uji", "suara": "latar"}
            for n, (s, a, b) in enumerate(two)
        ]
        sizes = [0.7, 0.9, 1.1] * 5
        starts = np.cumsum([0.63, *sizes])
        plan["sisipan"] = [
            cover(f"C{2 + n % 6}.mp4", 1.0 + n, 1.0 + n + size - 0.2, round(float(start), 2))
            for n, (size, start) in enumerate(zip(sizes[:6], starts, strict=False))
        ]

    assert "sambungan montage jatuh di beat" in refused(event_plan, flood)


def test_ac_17_beat_membawa_sisipan(event_plan):
    plan = edl.load(event_plan)
    plan["potongan"][0]["keluar"] += 0.2
    begin = edl.timeline(plan)[4]["awal"] / 25
    plan["sisipan"] = [cover("C6.mp4", 5.0, 6.0, begin)]
    event.snap(event_plan, plan, edl.inventory(event_plan))
    assert plan["sisipan"][0]["mulai"] == pytest.approx(edl.timeline(plan)[4]["awal"] / 25)


def test_ac_17_shot_cepat_boleh_setengah_beat():
    beats = np.arange(0, 5, 0.5)
    assert 0.25 in event.grid_for(beats, 0.25) and 0.25 not in event.grid_for(beats, 0.5)


def test_ac_18_yang_terlihat_yang_dihitung(event_plan):
    def same(plan, middle):
        for n, start in ((4, 4.0), (5, 5.6), (6, 6.2)):
            size = plan["potongan"][n]["keluar"] - plan["potongan"][n]["masuk"]
            source = middle if n == 5 else "C5.mp4"
            plan["potongan"][n].update(sumber=source, masuk=start, keluar=start + size)

    at = edl.timeline(edl.load(event_plan))[5]["awal"] / 25

    def hidden(plan):
        same(plan, "C2.mp4")
        plan["sisipan"] = [cover("C5.mp4", 1.0, 1.5, at)]

    assert "semuanya dari C5.mp4" in refused(event_plan, hidden)

    def broken_up(plan):
        same(plan, "C5.mp4")
        plan["sisipan"] = [cover("C6.mp4", 1.0, 1.5, at)]

    assert "semuanya dari" not in refused(event_plan, broken_up)


def test_ec_10_momen_buram_yang_diperlambat(event_plan):
    path = event_plan / "edit" / "momen.json"
    data = read_json(path)
    data["momen"][0]["cacat"] = ["buram"]
    write_json(path, data)
    slow = [{"jenis": "lambat", "kecepatan": 0.5, "alasan": "uji"}]
    assert "Pendekkan" in refused(event_plan, lambda p: p["potongan"][0].update(efek=slow))


def test_lagu_dicari_di_folder_proyek(event_plan):
    assert cli.main(["musik", "peta", str(event_plan), "lagu.wav"]) == 0


def test_ac_19_salinan_lagu_unduhan_tetap_butuh_kredit(event_plan, afk_home):
    plan = edl.load(event_plan)
    assert not musik.uncredited(event_plan, plan)
    (afk_home / "musik").mkdir()
    (afk_home / "musik" / "senja-1234.mp3").write_bytes((event_plan / "lagu.wav").read_bytes())
    assert musik.uncredited(event_plan, plan)
    page = event_plan / "edit" / "KREDIT.md"
    page.write_text("# Kredit\n\n## lain.mp3\n\n- A\n\n## senja-1234.mp3\n\n- B\n", "utf-8")
    assert musik.credit_of(event_plan, plan) == "## senja-1234.mp3\n\n- B"
    assert not musik.uncredited(event_plan, plan | {"musik": None})


def test_ac_17_beat_tidak_merusak_rencana(event_plan):
    """Random inserts: moving to the beat may help less, but never breaks another rule."""
    rng = np.random.default_rng(11)
    plan = edl.load(event_plan)
    clips, tried = edl.inventory(event_plan), 0
    for _ in range(60):
        trial = json.loads(json.dumps(plan))
        for cut in trial["potongan"]:
            cut["keluar"] = round(cut["keluar"] + float(rng.uniform(0, 0.3)), 2)
        size, total = float(rng.uniform(0.3, 1.2)), edl.length(trial)
        start = round(float(rng.uniform(0, total - size)), 2)
        trial["sisipan"] = [cover(f"C{rng.integers(8)}.mp4", 6.0, round(6 + size, 2), start)]

        def broken(candidate):
            beat = event.rhythm(event_plan, candidate, clips)
            return [p for p in periksa.problems(event_plan, candidate) if p not in beat]

        if not broken(trial):
            tried += 1
            assert broken(periksa.fit_to_beat(event_plan, trial)[0]) == []
    assert tried >= 15


def test_larut_bersama_zoom_cepat(tmp_path):
    # The quick zoom lost its frame rate, and the dissolve then refused to start
    project = make(tmp_path / "p", {"A.mp4": ([], 4.0), "B.mp4": ([], 4.0)})
    clips = edl.inventory(project)
    effects = [
        {"jenis": "larut", "durasi": 0.32, "alasan": "uji"},
        {"jenis": "zoom", "dari": 1.0, "ke": 1.07, "durasi": 1.0, "alasan": "uji"},
    ]
    cut = {"sumber": "B.mp4", "masuk": 1.0, "keluar": 2.0, "jumlah": 25, "efek": effects}
    before = {"sumber": "A.mp4", "masuk": 0.0, "keluar": 1.0}
    made = render.segment(
        project, cut, before, {"fps": 25, "ukuran": [320, 180]}, clips, (None, {})
    )
    assert sum(1 for _ in media.frames(made, None, 32, 18)) == 25
