"""Scan afk-editor for generic wording, oversized skill files and banned services.

Usage: python scripts/scan_slop.py [root]   Exit code 1 when anything is found.
"""

import re
import sys
from pathlib import Path

HYPE = re.compile(
    r"\b(inovatif|revolusioner|terdepan|canggih|seamless(ly)?|next level|supercharge|"
    r"game.?changer|stunning|effortless(ly)?|memberdayakan|tak terlupakan)\b",
    re.IGNORECASE,
)
SERVICES = re.compile(
    r"\b(elevenlabs|runwayml|higgsfield|kling|heygen_api_key|mcp__\w+|mcpservers|"
    r"import mcp|from mcp)\b",
    re.IGNORECASE,
)
ALWAYS = re.compile(
    r"references/\S+.*(\balways\b|wajib dibaca|selalu (di)?baca|semua proyek)",
    re.IGNORECASE,
)
EMOJI = re.compile("[\U0001f300-\U0001faff\u2600-\u27bf]")
SUFFIXES = {".py", ".md", ".js", ".mjs", ".html", ".css", ".toml"}
SKIP_DIRS = {".git", ".venv", "venv", "node_modules", "edit", "__pycache__"}
# These files define the bans, so they have to name them.
SKIP_FILES = {"scan_slop.py", "KREDIT-KODE.md"}
MAX_SKILL, MAX_REFERENCE = 150, 120


def scan(root: Path) -> list[str]:
    found = []
    for path in sorted(root.rglob("*")):
        rel = path.relative_to(root)
        if not path.is_file() or path.suffix not in SUFFIXES:
            continue
        if SKIP_DIRS & set(rel.parts) or path.name in SKIP_FILES:
            continue
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        limit = None
        if path.name == "SKILL.md":
            limit = MAX_SKILL
        elif "references" in rel.parts:
            limit = MAX_REFERENCE
        if limit and len(lines) > limit:
            found.append(f"{rel.as_posix()}: {len(lines)} baris, batasnya {limit}")
        for number, line in enumerate(lines, 1):
            if "slop-ok" in line:
                continue
            where = f"{rel.as_posix()}:{number}"
            if match := HYPE.search(line):
                found.append(f"{where}: kata hype '{match[0]}'")
            if match := SERVICES.search(line):
                found.append(f"{where}: layanan terlarang '{match[0]}'")
            if path.name == "SKILL.md" and ALWAYS.search(line):
                found.append(f"{where}: referensi diwajibkan di semua proyek")
            if path.suffix == ".md" and line.startswith("#") and EMOJI.search(line):
                found.append(f"{where}: emoji di judul")
    return found


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    if not root.is_dir():
        sys.exit(f"Folder {root} tidak ada. Jalankan dari root repo.")
    findings = scan(root)
    print("\n".join(findings))
    print(f"{len(findings)} temuan")
    sys.exit(1 if findings else 0)
