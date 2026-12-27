"""`afk narasi`: a voice recording becomes the clip that a motion graphic is cut and timed by."""

from pathlib import Path

from . import ambang, baca, brief, media, panggung, transkrip
from .alat import Gagal, read_json, write_json

SUFFIXES = {".wav", ".mp3", ".m4a", ".aac", ".flac", ".ogg", ".opus"}


def recording(folder: Path, name: str | None) -> Path:
    if not folder.is_dir():
        raise Gagal(f"Folder {folder} tidak ada.")
    if name:
        found = folder / name
        if not found.is_file() or not found.resolve().is_relative_to(folder):
            raise Gagal(f"File suara {name} tidak ada di {folder}.")
        return found.resolve()
    files = sorted(p for p in folder.iterdir() if p.suffix.lower() in SUFFIXES)
    if not files:
        formats = ", ".join(sorted(s[1:].upper() for s in SUFFIXES))
        raise Gagal(f"Tidak ada rekaman suara di {folder}. Format yang didukung: {formats}.")
    if len(files) > 1:
        names = ", ".join(p.name for p in files)
        raise Gagal(f"Ada beberapa file suara: {names}. Pilih satu dengan --berkas.")
    return files[0]


def main(args) -> int:
    folder = Path(args.folder).resolve()
    source = recording(folder, args.berkas)
    edit = folder / "edit"
    log = baca.Log(edit / "log.txt")
    transkrip.laptop()
    name = source.relative_to(folder).as_posix()
    ident, code = baca.clip_id(name), media.sha256(source)
    target = edit / "transkrip" / f"{ident}.json"
    key = {"bahasa": args.bahasa, "istilah": args.istilah, "versi": transkrip.VERSION, "sha": code}
    samples = media.audio(source)
    if not target.exists() or read_json(target).get("kunci") != key:
        log(f"  transkrip {name}")
        found = transkrip.transcribe(samples, args.bahasa, args.istilah, whole_words=True)
        write_json(target, {"kunci": key, "klip": name, **found})
        text = transkrip.as_text(name, found)
        target.with_suffix(".txt").write_text(text, encoding="utf-8")
    count = sum(len(part["kata"]) for part in read_json(target)["bagian"])
    if not count:
        raise Gagal(f"Tidak ada ucapan yang terdengar di {name}. Kirim rekaman yang lebih jelas.")
    index_file = edit / "inventaris.json"
    index = read_json(index_file) if index_file.exists() else {"klip": {}, "gagal": {}}
    clips = {k: v for k, v in index["klip"].items() if not v.get("narasi")}
    clips[name] = {
        "id": ident,
        "sha256": code,
        "narasi": True,
        # Silence after the recording is free, so the last picture has time to land.
        "durasi": round(len(samples) / media.AUDIO_RATE + ambang.LAST_HOLD, 3),
        "fps": ambang.OUTPUT_FPS,
        "ukuran": panggung.SIZE,
        "hdr": None,
        "ada_suara": True,
        "masalah": [],
        "kata": count,
    }
    write_json(index_file, index | {"klip": clips})
    brief.write_template(folder)
    log(f"{name}: {count} kata, {len(samples) / media.AUDIO_RATE:.1f} detik.")
    print(f"Baca {target.with_suffix('.txt')}, isi edit/BRIEF.md, lalu afk periksa --draf.")
    return 0
