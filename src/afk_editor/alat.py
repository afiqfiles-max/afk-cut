"""Shared process, path and message helpers."""

import json
import os
import subprocess
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from pathlib import Path


class Gagal(Exception):
    """A failure the user can act on; the CLI prints it and exits 1."""


def home() -> Path:
    return Path(os.environ.get("AFK_HOME") or Path.home() / ".afk-editor")


def kolam(workers: int) -> ProcessPoolExecutor:
    """Workers start clean: a forked copy of a parent that already has threads can freeze."""
    return ProcessPoolExecutor(workers, mp_context=get_context("spawn"))


def run(args: list, timeout: float | None = None, cwd: Path | None = None, env=None):
    return subprocess.run(
        [str(a) for a in args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        cwd=cwd,
        env=env,
        stdin=subprocess.DEVNULL,
    )


def ffmpeg(args: list, what: str, cwd: Path | None = None) -> str:
    """Run FFmpeg and return its log; raise with the last lines when it fails."""
    done = run(["ffmpeg", "-hide_banner", "-nostdin", "-y", *args], cwd=cwd)
    if done.returncode != 0:
        tail = "\n".join(done.stderr.strip().splitlines()[-6:])
        raise Gagal(f"{what} gagal di FFmpeg:\n{tail}")
    return done.stderr


def read_json(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise Gagal(f"{path} belum ada.") from None
    except json.JSONDecodeError as error:
        raise Gagal(f"{path} bukan JSON yang sah: {error}") from error


def write_json(path: Path, data) -> None:
    """Write through a temp file so a killed process never leaves half a JSON (EC-09)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + ".tmp")
    temp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(temp, path)
