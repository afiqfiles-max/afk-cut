"""`afk cek`: what this laptop has, what is missing, and which speech model fits it."""

import ctypes
import os
import platform
import re
import shutil
import sys
import time
from dataclasses import dataclass
from functools import partial
from pathlib import Path

from . import ambang
from .alat import Gagal, ffmpeg, home, run, write_json

MODELS = ["large-v3-turbo", "medium", "small", "base"]
INSTALL = {
    "FFmpeg": {
        "Windows": "winget install --id Gyan.FFmpeg -e",
        "Darwin": "brew install ffmpeg",
        "Linux": "sudo apt-get install -y ffmpeg",
    },
    "Python": {
        "Windows": "winget install --id Python.Python.3.12 -e",
        "Darwin": "brew install python@3.12",
        "Linux": "sudo apt-get install -y python3 python3-venv",
    },
    "Node": {
        "Windows": "winget install --id OpenJS.NodeJS.LTS -e",
        "Darwin": "brew install node",
        "Linux": "sudo snap install node --classic",
    },
    "Browser": {
        "Windows": "winget install --id Google.Chrome -e",
        "Darwin": "brew install --cask google-chrome",
        "Linux": "sudo snap install chromium",
    },
}
# Only a person can add memory or empty a disk, so these open the right tool instead.
INSPECT = {
    "RAM": {"Windows": "taskmgr", "Darwin": "open -a 'Activity Monitor'", "Linux": "free -h"},
    "Disk": {"Windows": "cleanmgr", "Darwin": "open -a 'Disk Utility'", "Linux": "df -h"},
}


@dataclass
class Item:
    name: str
    ready: bool
    detail: str
    command: str = ""


def _version(tool: str, flag: str) -> tuple[int, ...] | None:
    if not shutil.which(tool):
        return None
    match = re.search(r"(\d+)\.(\d+)", run([tool, flag], timeout=30).stdout)
    return tuple(int(part) for part in match.groups()) if match else (0, 0)


def find_browser() -> str | None:
    for name in ("chrome", "google-chrome", "chromium", "chromium-browser", "msedge"):
        if found := shutil.which(name):
            return found
    candidates = ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"]
    for base in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
        if root := os.environ.get(base):
            candidates.append(f"{root}/Google/Chrome/Application/chrome.exe")
            candidates.append(f"{root}/Microsoft/Edge/Application/msedge.exe")
    return next((path for path in candidates if Path(path).exists()), None)


def ram_gb() -> float:
    if platform.system() == "Windows":

        class Status(ctypes.Structure):
            _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [
                (name, ctypes.c_ulonglong) for name in "total avail tp ap tv av ex".split()
            ]

        status = Status(length=ctypes.sizeof(Status))
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status))
        return status.total / 1024**3
    return os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 1024**3


def gpu_name() -> str | None:
    if not shutil.which("nvidia-smi"):
        return None
    done = run(["nvidia-smi", "--query-gpu=name", "--format=csv,noheader"], timeout=30)
    return done.stdout.strip().splitlines()[0] if done.returncode == 0 and done.stdout else None


def inspect() -> list[Item]:
    system = platform.system()
    os_name = system if system in ("Windows", "Darwin") else "Linux"

    def item(name: str, ready: bool, detail: str) -> Item:
        commands = INSTALL.get(name) or INSPECT.get(name) or {}
        return Item(name, ready, detail, "" if ready else commands.get(os_name, ""))

    def show(version):
        return "tidak ditemukan" if version is None else ".".join(map(str, version))

    ff, node = _version("ffmpeg", "-version"), _version("node", "--version")
    python, browser = tuple(sys.version_info[:2]), find_browser()
    ram, free = ram_gb(), shutil.disk_usage(Path.home()).free / 1024**3
    gpu = gpu_name()
    # A git build of FFmpeg has no x.y number; its presence is enough.
    ff_ok = ff is not None and (ff == (0, 0) or ff[0] >= ambang.MIN_FFMPEG)
    return [
        item("FFmpeg", ff_ok and bool(shutil.which("ffprobe")), show(ff)),
        item("Python", ambang.MIN_PYTHON <= python <= ambang.MAX_PYTHON, show(python)),
        item("Node", node is not None and node >= ambang.MIN_NODE, show(node)),
        item("Browser", browser is not None, browser or "tidak ditemukan"),
        item("RAM", ram >= ambang.MIN_RAM_GB, f"{ram:.0f} GB"),
        # A missing GPU only slows transcription, so it never blocks.
        item("GPU", True, gpu or "tidak ada, transkripsi memakai CPU"),
        item("Disk", free >= ambang.MIN_DISK_GB, f"sisa {free:.0f} GB"),
    ]


def pick_device() -> tuple[str, str]:
    """CUDA counts only when its runtime libraries load, not when a card is merely present."""
    import ctranslate2

    if ctranslate2.get_cuda_device_count() == 0:
        return "cpu", "int8"
    library = "cublas64_12.dll" if platform.system() == "Windows" else "libcublas.so.12"
    try:
        ctypes.CDLL(library)
    except OSError:
        return "cpu", "int8"
    return "cuda", "int8_float16"


def make_sample(target: Path) -> None:
    text = " ".join(
        f"This is sentence number {n}, recorded to time the speech model on this laptop."
        for n in range(1, 30)
    )
    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        ffmpeg(
            ["-f", "lavfi", "-i", f"flite=text='{text}'", "-t", ambang.SAMPLE_SECONDS]
            + ["-ar", 16000, "-ac", 1, target],
            "Membuat contoh suara",
        )
    except Gagal as error:
        raise Gagal(
            "FFmpeg di laptop ini tidak punya suara contoh (flite). "
            "Pakai rekaman bicara minimal 60 detik: afk cek --ukur --contoh <file>."
        ) from error


def time_model(name: str, sample: Path, device: str, compute: str) -> float:
    """Seconds the real reading path takes, without the one-off download and load."""
    from . import media, transkrip

    transkrip.load_model(name, device, compute)
    setup = {"model": name, "perangkat": device, "presisi": compute}
    samples = media.audio(sample)
    start = time.perf_counter()
    transkrip.transcribe(samples, "en", recognise=partial(transkrip.whisper_words, setup=setup))
    return time.perf_counter() - start


def measure(sample: Path | None, timer=time_model) -> dict:
    if sample is None:
        sample = home() / "contoh-60-detik.wav"
        if not sample.exists():
            make_sample(sample)
    clip = home() / "contoh-ukur.wav"
    clip.parent.mkdir(parents=True, exist_ok=True)
    ffmpeg(
        ["-i", sample, "-vn", "-t", ambang.SAMPLE_SECONDS, "-ar", 16000, "-ac", 1, clip],
        "Membaca contoh suara",
    )
    duration = (clip.stat().st_size - 44) / 32000
    if duration < ambang.SAMPLE_SECONDS - 1:
        raise Gagal(f"Contoh suara hanya {duration:.0f} detik. Pakai yang minimal 60 detik.")
    device, compute = pick_device()
    tried = {}
    for name in MODELS:
        print(f"Mengukur model {name} di {device}...", flush=True)
        tried[name] = round(timer(name, clip, device, compute), 1)
        if tried[name] <= ambang.MAX_TRANSCRIBE_RATIO * duration:
            result = {
                "model": name,
                "perangkat": device,
                "presisi": compute,
                "detik_audio": round(duration, 1),
                "detik_proses": tried[name],
                "dicoba": tried,
            }
            write_json(home() / "laptop.json", result)
            return result
    raise Gagal(f"Semua model lebih lambat dari 2 kali durasi audio: {tried}.")


def main(args) -> int:
    items = inspect()
    for entry in items:
        print(f"{'siap  ' if entry.ready else 'kurang'}  {entry.name:<8} {entry.detail}")
        if entry.command:
            print(f"        jalankan: {entry.command}")
    if any(not entry.ready for entry in items):
        return 1
    if args.ukur:
        result = measure(Path(args.contoh) if args.contoh else None)
        print(
            f"Model terpilih: {result['model']} ({result['perangkat']}), "
            f"{result['detik_proses']} detik untuk {result['detik_audio']} detik audio."
        )
    return 0
