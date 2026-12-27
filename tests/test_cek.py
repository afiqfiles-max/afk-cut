import json
import platform

import pytest

from afk_editor import cek, cli, pasang
from afk_editor.alat import Gagal


@pytest.fixture
def complete(monkeypatch):
    monkeypatch.setattr(cek, "_version", lambda tool, flag: (99, 0))
    monkeypatch.setattr(cek.shutil, "which", lambda name: name)
    monkeypatch.setattr(cek, "find_browser", lambda: "chrome")
    monkeypatch.setattr(cek, "gpu_name", lambda: None)
    monkeypatch.setattr(cek, "ram_gb", lambda: 16)
    monkeypatch.setattr(cek.sys, "version_info", (3, 12, 0))
    monkeypatch.setattr(
        cek.shutil, "disk_usage", lambda p: type("Usage", (), {"free": 90 * 1024**3})
    )


@pytest.mark.parametrize("system", ["Windows", "Darwin", "Linux"])
@pytest.mark.parametrize("missing", ["FFmpeg", "Python", "Node", "Browser", "RAM", "Disk"])
def test_ac_01_yang_kurang_disertai_perintah(complete, monkeypatch, capsys, system, missing):
    monkeypatch.setattr(platform, "system", lambda: system)
    if missing in ("FFmpeg", "Node"):
        tool = missing.lower()
        monkeypatch.setattr(cek, "_version", lambda t, f: None if t == tool else (99, 0))
    elif missing == "Python":
        monkeypatch.setattr(cek.sys, "version_info", (3, 9, 0))
    elif missing == "Browser":
        monkeypatch.setattr(cek, "find_browser", lambda: None)
    elif missing == "RAM":
        monkeypatch.setattr(cek, "ram_gb", lambda: 2)
    else:
        monkeypatch.setattr(cek.shutil, "disk_usage", lambda p: type("U", (), {"free": 0}))
    assert cli.main(["cek"]) == 1
    out = capsys.readouterr().out
    assert [line.split()[1] for line in out.splitlines() if line.startswith("kurang")] == [missing]
    assert out.count("jalankan:") == 1


def test_ac_01_semua_siap(complete, capsys):
    assert cli.main(["cek"]) == 0
    out = capsys.readouterr().out
    for name in ("FFmpeg", "Python", "Node", "Browser", "RAM", "GPU", "Disk"):
        assert name in out


def _sample(path):
    cek.ffmpeg(["-f", "lavfi", "-i", "anoisesrc=d=60", "-ar", 16000, path], "Fixture")
    return path


def test_ac_02_memilih_model_dalam_batas_dua_kali(tmp_path, afk_home):
    seconds = {"large-v3-turbo": 300.0, "medium": 121.0, "small": 40.0}
    result = cek.measure(_sample(tmp_path / "s.wav"), timer=lambda name, *_: seconds[name])
    saved = json.loads((afk_home / "laptop.json").read_text(encoding="utf-8"))
    assert result == saved
    assert saved["model"] == "small" and saved["detik_proses"] == 40.0


def test_ac_02_semua_terlalu_lambat(tmp_path):
    with pytest.raises(Gagal, match="lebih lambat"):
        cek.measure(_sample(tmp_path / "s.wav"), timer=lambda *_: 500.0)


def test_pasang_menulis_path_afk_dan_tidak_menimpa_folder_lain(tmp_path, monkeypatch):
    skill = tmp_path / "skill"
    skill.mkdir()
    (skill / "SKILL.md").write_text("pakai {{AFK}} cek", encoding="utf-8")
    monkeypatch.setattr(pasang, "SKILL", skill)
    target = tmp_path / "folder baru" / "afk-editor"
    assert cli.main(["pasang", "--tujuan", str(target)]) == 0
    assert "{{AFK}}" not in (target / "SKILL.md").read_text(encoding="utf-8")
    assert cli.main(["pasang", "--tujuan", str(target)]) == 0
    (target / ".dipasang-afk").unlink()
    assert cli.main(["pasang", "--tujuan", str(target)]) == 1
