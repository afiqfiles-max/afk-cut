"""`afk pasang`: copy the skill into Claude Code and make `afk` callable from any session."""

import shutil
import sys
from pathlib import Path

from .alat import Gagal

SKILL = Path(__file__).resolve().parents[2] / "skill" / "afk-editor"
PLACEHOLDER = "{{AFK}}"


def afk_command() -> str:
    """Absolute path to this environment's `afk`, so no activation is needed."""
    name = "afk.exe" if sys.platform == "win32" else "afk"
    path = Path(sys.executable).with_name(name)
    if not path.exists():
        raise Gagal(f'{path} belum ada. Jalankan: python -m pip install -e ".[dev]"')
    return f'"{path.as_posix()}"'


def main(args) -> int:
    target = Path(args.tujuan) if args.tujuan else Path.home() / ".claude/skills/afk-editor"
    if not (SKILL / "SKILL.md").exists():
        raise Gagal(f"{SKILL / 'SKILL.md'} tidak ada. Jalankan dari repo yang lengkap.")
    if target.exists():
        # Only a folder this command made is replaced.
        if not (target / ".dipasang-afk").exists():
            raise Gagal(f"{target} sudah ada dan bukan buatan `afk pasang`. Pindahkan dulu.")
        shutil.rmtree(target)
    shutil.copytree(SKILL, target)
    (target / ".dipasang-afk").write_text("", encoding="utf-8")
    command = afk_command()
    for path in target.rglob("*.md"):
        text = path.read_text(encoding="utf-8")
        path.write_text(text.replace(PLACEHOLDER, command), encoding="utf-8")
    print(f"Skill terpasang di {target}.")
    print("Gambar dan transkrip dari footage dibaca model agent. Video utuh tidak dikirim.")
    return 0
