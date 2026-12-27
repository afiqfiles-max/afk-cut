"""`afk render`: turn edl.json into one MP4, reusing every segment that did not change."""

import hashlib
import json
import os
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from . import (
    adegan,
    ambang,
    brief,
    dinamis,
    edl,
    gabung,
    media,
    montase,
    panggung,
    periksa,
    suara,
    subtitle,
    tumpukan,
)
from .alat import Gagal, ffmpeg, read_json, write_json
from .baca import Log

# Raised when a change here would make cached segments look different.
SEGMENT_VERSION = 4


QUICK = ambang.QUICK_ZOOM_SECONDS


def eased(start: float, end: float, seconds: float, fps: float) -> str:
    """Zoom over `on`, zoompan's frame counter: fast first, settling at the end."""
    if seconds <= 0:
        return f"{end}"
    share = f"min(on/{max(1, round(seconds * fps))},1)"
    # A slow push reads as drift when it eases, so only quick moves settle.
    curve = f"(1-pow(1-{share},3))" if seconds <= QUICK else share
    return f"{start}+({end}-{start})*{curve}"


def picture_filters(cut: dict, clip: dict, plan: dict, lut: Path | None, gains) -> str:
    """Everything that happens to one shot's picture, in the order an editor would do it."""
    width, height = plan["ukuran"]
    fps = plan["fps"]
    x, y = cut.get("fokus", [0.5, 0.5])
    chain = ["yadif=deint=interlaced", *media.upright(clip), *media.to_rec709(clip["hdr"])]
    if lut:
        # The filter parser eats the colon of a Windows drive unless it is escaped twice.
        chain.append("lut3d=file='" + lut.as_posix().replace(":", "\\:") + "'")
    slow = edl.speed(cut)
    chain.append(f"setpts=PTS/{slow}")
    # Starting at zero keeps a late first frame late, so lips stay with the voice (EC-02).
    chain.append(f"fps={fps}:start_time=0")
    zoom = edl.effect(cut, "zoom")
    moves = zoom and zoom.get("dari", 1.0) != zoom["ke"] and not plan.get("draf")
    # A quick zoom is drawn several times per frame, and the open shutter averages them (AC-37).
    many = ambang.ZOOM_MOMENTS if moves and 0 < zoom.get("durasi", 0) <= QUICK else 1
    rate = fps * many
    if many > 1:
        chain.append(f"fps={rate}")
    # Zooming inside a larger picture keeps slow moves free of whole-pixel steps.
    scale = 2 if zoom else 1
    chain.append(
        f"scale={width * scale}:{height * scale}:force_original_aspect_ratio=increase:flags=lanczos"
    )
    chain.append(f"crop={width * scale}:{height * scale}:(iw-ow)*{x}:(ih-oh)*{y},setsar=1")
    if zoom:
        level = eased(zoom.get("dari", 1.0), zoom["ke"], zoom.get("durasi", 0), rate)
        chain.append(
            f"zoompan=z='{level}':x='(iw-iw/zoom)*{x}':y='(ih-ih/zoom)*{y}'"
            f":d=1:s={width}x{height}:fps={rate}"
        )
    if many > 1:
        open_for = round(ambang.SHUTTER * rate)
        chain.append(f"tmix=frames={open_for},select='eq(mod(n,{many}),{open_for - 1})'")
        chain.append(f"setpts=N/{fps}/TB")
    if gains:
        red, green, blue = gains
        chain.append(f"colorchannelmixer=rr={red}:gg={green}:bb={blue}")
    if look := cut.get("warna"):
        chain.append(
            f"eq=brightness={look.get('terang', 0)}:contrast={look.get('kontras', 1)}"
            f":saturation={look.get('saturasi', 1)}"
        )
    if edl.effect(cut, "hitam_putih"):
        chain.append("hue=s=0")
    return ",".join(chain)


def steady_spec(cut: dict, clip: dict, plan: dict, lut: Path | None) -> dict | None:
    """How to bring a shot to the film's frame rate; None when its frames already fit.

    Dropping every sixth frame of 30 fps footage makes hands and cameras stutter.
    """
    share = min(clip["fps"], 60) / plan["fps"] / edl.speed(cut)
    if cut["sumber"].startswith(edl.GRAPHICS) or abs(share - round(share)) < 0.004 * share:
        return None
    count = edl.frame_count(cut, plan["fps"])
    return {
        "sumber": cut["sumber"],
        "sha": clip["sha256"],
        "hdr": clip["hdr"],
        "lut": [lut.as_posix(), media.sha256(lut)] if lut else None,
        "ukuran": [v // 2 * 2 for v in clip["ukuran"]],
        "ukuran_sumber": clip["ukuran"],
        "fps_sumber": min(clip["fps"], 60),
        "fps": plan["fps"],
        "masuk": cut["masuk"],
        "laju": edl.speed(cut),
        "lewati": 0,
        "jumlah": count,
        "seluruh": count,
        "melengkung": False,
        "besar": 1.0,
        "fokus": [0.5, 0.5],
        "warna": None,
        "warna_klip": None,
        "draf": bool(plan.get("draf")),
    } | media.standing(clip)


def steady_path(project: Path, spec: dict) -> Path:
    return project / "edit" / "bagian" / f"rata-{dinamis.code([dinamis.VERSION, spec])}.mp4"


def steady(project: Path, plan: dict, clips: dict, lut: Path | None, log) -> None:
    """Draw the shots whose frame rate differs, several at once."""
    jobs = {}
    for cut in plan["potongan"] + plan.get("sisipan", []):
        spec = steady_spec(cut, clips[cut["sumber"]], plan, lut)
        if spec and not steady_path(project, spec).exists():
            jobs[steady_path(project, spec)] = spec
    if not jobs:
        return
    log(f"  menyamakan gerak {len(jobs)} potongan ke {plan['fps']} fps")
    (project / "edit" / "bagian").mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(max(1, (os.cpu_count() or 4) // 2)) as pool:
        for one in [pool.submit(dinamis.draw_steady, project, s, t) for t, s in jobs.items()]:
            one.result()


def segment(project: Path, cut: dict, before: dict | None, plan: dict, clips, looks) -> Path:
    """One shot as an all-keyframe file, named after everything that shapes it (AC-30)."""
    clip = clips[cut["sumber"]]
    fps, count = plan["fps"], cut["jumlah"]
    lut, gains = looks
    melt = edl.effect(cut, "larut") if before else None
    outgoing = None
    if melt:
        outgoing = [before.get(k) for k in ("sumber", "keluar", "efek", "fokus", "warna")]
        outgoing += [clips[before["sumber"]]["sha256"], gains.get(before["sumber"])]
        outgoing += media.upright(clips[before["sumber"]])
    shape = {
        key: cut.get(key) for key in ("masuk", "jumlah", "efek", "fokus", "warna", "sumber")
    } | {
        "versi": SEGMENT_VERSION,
        "sha": clip["sha256"],
        "ukuran": plan["ukuran"],
        "fps": fps,
        "lut": media.sha256(lut) if lut else None,
        "warna_klip": gains.get(cut["sumber"]),
        "sebelum": outgoing,
        "draf": bool(plan.get("draf")),
    }
    shape |= media.standing(clip)
    code = hashlib.sha1(json.dumps(shape, sort_keys=True).encode()).hexdigest()[:16]
    target = project / "edit" / "bagian" / f"{code}.mp4"
    if target.exists():
        return target
    target.parent.mkdir(parents=True, exist_ok=True)
    if spec := steady_spec(cut, clip, plan, lut):
        # Speed, LUT, HDR and the turn are already in the steadied file.
        effects = [e for e in cut.get("efek", []) if e["jenis"] not in ("lambat", "cepat")]
        shown, made = {**cut, "efek": effects}, {"hdr": None}
        inputs = ["-i", steady_path(project, spec)]
        filters = picture_filters(shown, made, plan, None, gains.get(cut["sumber"]))
    else:
        need = count / fps * edl.speed(cut) + 0.5
        inputs = ["-ss", f"{cut['masuk']:.4f}", "-t", f"{need:.4f}", "-i", project / cut["sumber"]]
        filters = picture_filters(cut, clip, plan, lut, gains.get(cut["sumber"]))
    graph = f"[0:v:0]{filters}"
    graph += f",tpad=stop_mode=clone:stop_duration=2,trim=end_frame={count},setpts=N/{fps}/TB"
    if flash := edl.effect(cut, "kilat"):
        graph += f",fade=in:0:{max(2, round(flash.get('durasi', 0.16) * fps))}:color=white"
    if dark := edl.effect(cut, "gelap"):
        size = min(count, max(2, round(dark.get("durasi", 0.8) * fps)))
        graph += f",fade=out:{count - size}:{size}"
    if melt:
        # The outgoing shot runs on under the start of this one, so the length never changes.
        length = max(2, round(melt.get("durasi", 0.4) * fps))
        other = clips[before["sumber"]]
        inputs += ["-ss", f"{min(before['keluar'], other['durasi'] - 0.1):.4f}", "-t", "3"]
        inputs += ["-i", project / before["sumber"]]
        old = {**before, "efek": [e for e in before.get("efek", []) if e["jenis"] != "zoom"]}
        filters = picture_filters(old, other, plan, lut, gains.get(before["sumber"]))
        # A quick zoom loses its frame rate on the way, and xfade wants both alike.
        same = f"fps={fps},settb=AVTB,format=yuv420p"
        graph += f",{same}[baru];[1:v:0]{filters},tpad=stop_mode=clone:stop_duration=3"
        graph += f",trim=end_frame={length},setpts=N/{fps}/TB,{same}[lama]"
        graph += f";[lama][baru]xfade=fade:duration={length / fps:.4f}:offset=0"
    graph += ",format=yuv420p[v]"
    temp = target.with_name("sebagian-" + target.name)
    ffmpeg(
        [*inputs, "-filter_complex", graph, "-map", "[v]", "-frames:v", count, "-r", fps]
        + ["-c:v", "libx264", "-preset", "veryfast", "-crf", 14, "-g", 1]
        + [*dinamis.COLOUR, temp],
        f"Memotong {cut['sumber']} di {media.clock(cut['masuk'])}",
    )
    temp.replace(target)
    return target


def clip_colour(project: Path, plan: dict, clips: dict) -> dict[str, list[float]]:
    """Small per-clip gains so a speaker filmed in several clips keeps one colour.

    Measured once per clip and kept, so revising one cut never recolours another (AC-30).
    """
    # Highlights bring their own colours, so their clips may not set the speaker's.
    talks = [part for part in edl.parts(plan) if part["jenis"] == "talking head"]
    cuts = [c for part in talks for c in part["potongan"]]
    filmed = [c for c in cuts if edl.filmed(c["sumber"], clips[c["sumber"]])]
    if plan["jenis"] != "talking head" or not filmed:
        return {}
    path = project / "edit" / "warna.json"
    saved = read_json(path) if path.exists() else {"acuan": None, "rata": {}}
    used: dict[str, float] = {}
    for cut in filmed:
        used[cut["sumber"]] = used.get(cut["sumber"], 0) + cut["keluar"] - cut["masuk"]
    codes = {clips[name]["sha256"] for name in used}
    # The reference is fixed by the first render, even while there is only one clip.
    present = {clip["sha256"] for clip in clips.values()} | set(saved["rata"])
    if saved["acuan"] not in present:
        saved["acuan"] = clips[max(used, key=used.get)]["sha256"]
    if codes == {saved["acuan"]}:
        write_json(path, saved)
        return {}
    for clip in clips.values():
        code = clip["sha256"]
        if code in codes | {saved["acuan"]} and code not in saved["rata"]:
            proxy = project / "edit" / "proxy" / f"{clip['id']}.mp4"
            size = media.fit(clip["ukuran"], 160, 160)
            times = media.seconds_grid(clip["durasi"], clip["durasi"] / ambang.COLOUR_SAMPLES)
            looks = [media.frame_at(proxy, t, *size).reshape(-1, 3).mean(axis=0) for t in times]
            saved["rata"][code] = np.mean(looks, axis=0).round(3).tolist()
    write_json(path, saved)
    goal, (low, high) = np.array(saved["rata"][saved["acuan"]]), ambang.COLOUR_GAIN
    gains = {}
    for name in used:
        mean = np.maximum(saved["rata"][clips[name]["sha256"]], 1)
        found = [round(float(g), 3) for g in np.clip(goal / mean, low, high)]
        if max(abs(v - 1) for v in found) > 0.01:
            gains[name] = found
    return gains


def picture_pieces(project: Path, plan: dict, clips: dict, looks, log) -> list[tuple]:
    """(file, first frame, frame count) in playing order, with inserts laid over the cuts."""
    fps, placed = plan["fps"], edl.timeline(plan)
    base = []
    steady(project, plan, clips, looks[0], log)
    for number, cut in enumerate(placed):
        log(f"  potongan {number + 1}/{len(placed)}")
        before = placed[number - 1] if number else None
        base.append(segment(project, cut, before, plan, clips, looks))
    covers = [
        segment(project, {**i, "jumlah": edl.frame_count(i, fps)}, None, plan, clips, looks)
        for i in sorted(plan.get("sisipan", []), key=lambda i: i["mulai"])
    ]
    return [
        (base[p.cut] if p.insert is None else covers[p.insert], p.skip, p.count)
        for p in edl.seen(plan)
    ]


def concat_list(pieces: list[tuple], fps: float, target: Path) -> None:
    """Edges sit between frames, so rounding can never drop or double a frame."""
    lines = ["ffconcat version 1.0"]
    for made, first, count in pieces:
        # An inpoint before a frame also shows the frame before it, so it sits just after.
        begin = (first + 0.1) / fps if first else 0
        lines += [f"file '{made.name}'", f"inpoint {begin:.6f}"]
        lines += [f"outpoint {(first + count - 0.5) / fps:.6f}", f"duration {count / fps:.6f}"]
    target.write_text("\n".join(lines) + "\n", encoding="utf-8")


def overlays(project: Path, plan: dict) -> tuple[list, str]:
    """Inputs and filter graph that lay the transparent graphics over the film."""
    # Joined segments run a fraction of a frame early, which shows a graphic one frame late.
    inputs, graph, base = [], f"[0:v]setpts=N/{plan['fps']}/TB[film];", "[film]"
    for n, item in enumerate(plan.get("grafis", [])):
        inputs += ["-i", project / edl.GRAPHICS / f"{item['nama']}.mov"]
        at = round(item["mulai"] * plan["fps"]) / plan["fps"]
        small = f",scale={plan['ukuran'][0]}:{plan['ukuran'][1]}" if plan.get("draf") else ""
        graph += f"[{n + 2}:v]setpts=PTS-STARTPTS+{at}/TB{small}[g{n}];"
        graph += f"{base}[g{n}]overlay=eof_action=pass:format=auto[l{n}];"
        base = f"[l{n}]"
    return inputs, graph + base


def plan_code(project: Path) -> str:
    """Fingerprint of everything the user or the agent can change between two renders."""
    files = [edl.edl_path(project), project / "edit" / "FAKTA.md"]
    files += sorted((project / "edit" / "transkrip").glob("*.json"))
    files += sorted((project / edl.GRAPHICS).glob("*.json"))
    plan, names = edl.load(project), []
    for scene in [adegan.folder(project, part) for part in edl.parts(plan)]:
        files += [scene / "index.html", scene / "gerak.js"]
        assets = [p for p in (scene / "assets").rglob("*") if p.is_file() and p.name != "data.js"]
        files += sorted(assets)
        names += [p.relative_to(scene).as_posix().encode() for p in sorted(assets)]
    files += montase.pictures(project, plan)
    parts = [file.read_bytes() for file in files if file.exists()] + names
    # A reason written for the quality check changes nothing in the picture.
    parts += [
        f"{key}:{value}".encode()
        for key, value in brief.load(project).items()
        if not key.startswith(("Alasan", "Kata sudah dicek"))
    ]
    return hashlib.sha1(b"|".join(parts)).hexdigest()


def looks_of(project: Path, plan: dict, clips: dict, answers: dict) -> tuple:
    """The LUT and the per-clip colour gains."""
    lut = Path(answers["LUT"]) if answers.get("LUT") else None
    if lut and not lut.is_file():
        raise Gagal(f"LUT {lut} tidak ada. Betulkan baris LUT di BRIEF.md.")
    return lut, clip_colour(project, plan, clips)


def as_draft(plan: dict) -> dict:
    """The same film at half size, without the effects that only the final render needs."""
    half = [v // 4 * 2 for v in plan["ukuran"]]
    return plan | {"ukuran": half, "ukuran_penuh": plan["ukuran"], "draf": True}


def draw(project: Path, plan: dict, clips: dict, looks, spelling: str, log) -> tuple:
    """The pictures of one film, or of one part of it, and the sounds its look asks for."""
    pieces, effects = None, []
    words = edl.spoken(project, plan, clips)
    if dinamis.wanted(plan):
        groups, _ = tumpukan.match(plan, words, spelling)
        pieces = dinamis.pieces(project, plan, clips, looks, groups, log)
    if adegan.wanted(plan):
        pieces, notes = adegan.pieces(project, plan, clips, looks, pieces, log)
        effects = notes["bunyi"]
    if montase.wanted(plan):
        pieces = montase.pieces(project, plan, clips, looks, words, log)
        effects = montase.notes(plan)
    if pieces is None:
        pieces = picture_pieces(project, plan, clips, looks, log)
    return pieces, effects


def writes_words(plan: dict) -> bool:
    """These looks have drawn the spoken words themselves."""
    drawn = dinamis.wanted(plan) or adegan.wanted(plan)
    return drawn or plan.get("montase") == montase.SPEAKS


def draw_all(project: Path, plan: dict, clips: dict, looks, spelling: str, log) -> tuple:
    """Every part by its own look, joined into one row of pictures and one list of sounds."""
    drawn, effects = [], []
    for part in edl.parts(plan):
        if "bagian_ke" in part:
            log(gabung.name_of(part))
        pieces, sounds = draw(project, part, clips, looks, spelling, log)
        shift = edl.start(part) / plan["fps"]
        drawn.append(pieces)
        effects += [s | {"mulai": s["mulai"] + shift} for s in sounds]
        if part.get("sambung"):
            air = {"jenis": "angin", "mulai": shift, "keras": 1.0}
            effects.append(air)
    if "bagian" in plan:
        return gabung.connect(project, plan, drawn, log), effects
    return drawn[0], effects


def main(args) -> int:
    project = Path(args.folder).resolve()
    answers = brief.require(project)
    draft = getattr(args, "draf", False)
    wrong = periksa.problems(project, draft=draft)
    if wrong:
        raise Gagal("Rencana ditolak:\n- " + "\n- ".join(wrong))
    plan = edl.load(project)
    clips = edl.inventory(project, plan)
    if any(panggung.voice_only(p, clips) and not adegan.wanted(p) for p in edl.parts(plan)):
        raise Gagal(
            f'Rekaman ini tidak punya gambar. Pilih gaya: afk adegan baru "{project}" <gaya>, '
            f"dengan gaya {', '.join(edl.MOTION)}."
        )
    edit = project / "edit"
    log = Log(edit / "log.txt")
    if draft:
        plan = as_draft(plan)
    fps, total = plan["fps"], edl.length(plan)
    log(f"{'Draf' if draft else 'Render'} {len(plan['potongan'])} potongan, {total:.1f} detik")
    words = edl.spoken(project, plan, clips)
    spelling = answers.get("Ejaan nama", "")
    looks = looks_of(project, plan, clips, answers)
    pieces, effects = draw_all(project, plan, clips, looks, spelling, log)
    folder = edit / "bagian"
    concat_list(pieces, fps, folder / "urutan.ffconcat")
    log("Mencampur suara")
    sound = suara.master(suara.build(project, plan, clips, words, effects), edit / "suara")
    captions = ""
    owners = [part for part in edl.parts(plan) for _ in part["potongan"]]
    bare = [w for w in words if not writes_words(owners[w["potongan"]])]
    if bare and plan.get("teks") is not False:
        look = plan.get("teks") or {}
        # A page that starts writes its own words, so the last caption makes room for it.
        ends = [a for a, _ in gabung.spans(plan, writes_words)] + [total]
        text = subtitle.ass(bare, look, spelling, plan["ukuran"], ends)
        subtitle.write(folder / "teks.ass", text)
        captions = "ass=teks.ass,"
    # A little grain keeps the wide gradients of these looks free of bands.
    pages = "+".join(f"between(t,{a},{b})" for a, b in gabung.spans(plan, panggung.wanted))
    grain = f"noise=alls=3:allf=t:enable='{pages}'," if pages and not draft else ""
    log("Menyatukan hasil")
    inputs, graph = overlays(project, plan)
    # A draft never touches the finished file, so QC and delivery cannot pick it up (AC-41).
    result = edit / ("draf.mp4" if draft else "hasil.mp4")
    ffmpeg(
        ["-f", "concat", "-safe", 0, "-i", "urutan.ffconcat", "-i", sound, *inputs]
        # Captions go on last, so no graphic can cover them.
        + ["-filter_complex", f"{graph}{captions}{grain}format=yuv420p[v]"]
        + ["-map", "[v]", "-map", "1:a", "-r", fps, *dinamis.COLOUR]
        + ["-frames:v", round(total * fps), "-c:v", "libx264", "-preset"]
        + (["ultrafast", "-crf", 24] if draft else ["medium", "-crf", 18])
        + ["-c:a", "aac", "-b:a", "256k", "-ar", ambang.MIX_RATE, "-movflags", "+faststart"]
        + [result],
        "Menyatukan hasil",
        # Working in the folder keeps drive letters out of the subtitle filter.
        cwd=folder,
    )
    if draft:
        log(f"Draf jadi: {result} ({total:.1f} detik). Lihat dulu, lalu render tanpa --draf.")
        return 0
    subtitle.write(edit / "hasil.srt", subtitle.srt(words, spelling, total))
    write_json(
        edit / "render.json",
        {
            "rencana": plan_code(project),
            "sha256": media.sha256(result),
            "durasi": total,
            "sambungan": [c["awal"] / fps for c in edl.timeline(plan)[1:]],
            "sambungan_gambar": gabung.joins(plan),
            "potongan": [p[0].stem for p in pieces],
            "kata": words,
        },
    )
    log(f'Selesai: {result} ({total:.1f} detik). Lanjutkan dengan: afk qc "{project}"')
    return 0
