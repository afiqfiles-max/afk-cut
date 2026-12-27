"""Word-level transcription: heard in stretches, stored per speech piece."""

import re
from functools import lru_cache

import numpy as np

from . import ambang, media
from .alat import Gagal, home, read_json

STEP = 0.02
# Raised when words are timed differently, so old transcripts are made again
VERSION = 4


def laptop() -> dict:
    path = home() / "laptop.json"
    if not path.exists():
        raise Gagal("Model transkripsi belum dipilih. Jalankan dulu: afk cek --ukur")
    return read_json(path)


@lru_cache(maxsize=2)
def load_model(name: str, device: str, compute: str):
    from faster_whisper import WhisperModel

    return WhisperModel(name, device=device, compute_type=compute)


def speech_pieces(samples: np.ndarray) -> list[tuple[float, float]]:
    from faster_whisper.vad import VadOptions, get_speech_timestamps

    options = VadOptions(
        min_silence_duration_ms=ambang.SPEECH_GAP_MS,
        speech_pad_ms=ambang.SPEECH_PAD_MS,
        max_speech_duration_s=ambang.SPEECH_MAX_SECONDS,
    )
    found = get_speech_timestamps(samples, options)
    return [(s["start"] / media.AUDIO_RATE, s["end"] / media.AUDIO_RATE) for s in found]


def whisper_words(
    samples: np.ndarray, language: str, names: str | None = None, setup: dict | None = None
) -> list[dict]:
    """Words of one piece, timed from the piece's own start."""
    setup = setup or laptop()
    model = load_model(setup["model"], setup["perangkat"], setup["presisi"])
    segments, _ = model.transcribe(
        samples,
        language=language,
        word_timestamps=True,
        condition_on_previous_text=False,
        hotwords=names,
    )
    return [
        {
            "kata": word.word.strip(),
            "mulai": float(word.start),
            "selesai": float(word.end),
            # Whisper puts a space before every new word, so none means the last one goes on.
            "lekat": number > 0 and not word.word.startswith(" "),
        }
        for segment in segments
        for number, word in enumerate(segment.words)
    ]


def noise_floor(levels: np.ndarray) -> float:
    return float(np.percentile(levels, 10))


def split_by_energy(words: list[dict], levels: np.ndarray, floor: float):
    """Separate words with sound behind them from text invented over silence (EC-05)."""
    kept, invented = [], []
    for word in words:
        window = levels[int(word["mulai"] / STEP) : int(word["selesai"] / STEP) + 1]
        loud = len(window) and window.max() > max(
            floor + ambang.WORD_ABOVE_FLOOR_DB, ambang.SILENT_DB
        )
        (kept if loud else invented).append(word)
    return kept, invented


def snap_to_sound(words: list[dict], levels: np.ndarray, floor: float) -> list[dict]:
    """Word edges moved to where the sound really starts and stops.

    Whisper places edges up to a tenth of a second off, which would clip words at a cut.
    """
    loud = levels > max(floor + ambang.WORD_ABOVE_FLOOR_DB, ambang.SILENT_DB)
    reach = round(ambang.WORD_SNAP_SECONDS / STEP)
    snapped = []
    for i, word in enumerate(words):
        earliest = round(snapped[-1]["selesai"] / STEP) if snapped else 0
        latest = round(words[i + 1]["mulai"] / STEP) if i + 1 < len(words) else len(levels)
        a, b = round(word["mulai"] / STEP), min(round(word["selesai"] / STEP), len(levels))
        first, last = max(a, earliest), b
        while first < b - 1 and first - a < reach and not loud[first]:
            first += 1
        while first > max(earliest, a - reach) and loud[first - 1]:
            first -= 1
        while last > first + 1 and b - last < reach and not loud[last - 1]:
            last -= 1
        while last < min(latest, b + reach, len(levels)) and loud[last]:
            last += 1
        start, end = round(first * STEP, 3), round(max(last, first + 1) * STEP, 3)
        snapped.append({**word, "mulai": start, "selesai": end})
    return snapped


def leave_pauses_out(words: list[dict], levels: np.ndarray, floor: float) -> list[dict]:
    """Words that do not reach across a pause: only the part with the most sound is the word.

    Whisper likes to start a word right after the last one, also when half a second of silence
    lies between them; that pause would then never be cut (AC-40).
    """
    loud = levels > max(floor + ambang.WORD_ABOVE_FLOOR_DB, ambang.SILENT_DB)
    result = [dict(word) for word in words]
    for n, word in enumerate(result):
        begin, end = round(word["mulai"] / STEP), round(word["selesai"] / STEP)
        at = begin + np.flatnonzero(loud[begin:end])
        breaks = np.flatnonzero(np.diff(at) > ambang.WORD_GAP_SECONDS / STEP)
        if not len(breaks):
            continue
        parts = np.split(at, breaks + 1)
        best = max(range(len(parts)), key=lambda k: (10 ** (levels[parts[k]] / 10)).sum())
        # What sounds before the pause is the end of the word before.
        if best and n and result[n - 1]["selesai"] >= word["mulai"] - STEP and parts[0][0] == begin:
            result[n - 1]["selesai"] = round(float(parts[0][-1] + 1) * STEP, 3)
        word["mulai"] = round(float(parts[best][0]) * STEP, 3)
        word["selesai"] = round(float(parts[best][-1] + 1) * STEP, 3)
    return result


def voiced(samples: np.ndarray, centre: float) -> float:
    """How strongly a moment repeats itself the way a voice does, 0 to 1."""
    size = round(0.04 * media.AUDIO_RATE)
    begin = max(0, round(centre * media.AUDIO_RATE) - size // 2)
    part = samples[begin : begin + size].astype(np.float64)
    if len(part) < size:
        return 0.0
    part = part - part.mean()
    power = np.fft.irfft(np.abs(np.fft.rfft(part, 2 * size)) ** 2)
    # Pitches from 70 to 400 Hz
    near, far = round(media.AUDIO_RATE / 400), round(media.AUDIO_RATE / 70)
    return float(power[near:far].max() / max(power[0], 1e-12))


def trim_breaths(words: list[dict], samples: np.ndarray, levels: np.ndarray) -> list[dict]:
    """Words without the breath that recognition glued to them (AC-40).

    A breath is quiet, has no pitch and lasts; a final "s" is as breathy but short.
    """
    inside = [levels[round(w["mulai"] / STEP) : round(w["selesai"] / STEP)] for w in words]
    inside = [part for part in inside if len(part)]
    if not inside:
        return words
    speech = float(np.median([part.max() for part in inside]))
    least = round(ambang.BREATH_SECONDS / STEP)

    def breathy(i: int) -> bool:
        quiet = i < len(levels) and levels[i] < speech - ambang.BREATH_BELOW_DB
        return quiet and voiced(samples, (i + 0.5) * STEP) < ambang.BREATH_PITCH

    trimmed = []
    for word in words:
        first, last = round(word["mulai"] / STEP), round(word["selesai"] / STEP)
        head, tail = 0, 0
        while first + head < last and breathy(first + head):
            head += 1
        while last - tail > first + head and breathy(last - tail - 1):
            tail += 1
        # A word that is breath all through was whispered, and stays whole.
        if first + head >= last - tail:
            head = tail = 0
        begin, end = word["mulai"], word["selesai"]
        if head >= least:
            begin = round((first + head) * STEP - ambang.BREATH_LEFT, 3)
        if tail >= least:
            end = round((last - tail) * STEP + ambang.BREATH_LEFT, 3)
        trimmed.append({**word, "mulai": begin, "selesai": end})
    return trimmed


def stretches(pieces) -> list[list[tuple[float, float]]]:
    """Neighbouring pieces heard together.

    Whisper makes up a sentence for a piece of a second or two, and gets it right in context.
    Longer stretches would make it skip a sentence that is said again.
    """
    groups: list[list[tuple[float, float]]] = []
    for piece in pieces:
        last = groups[-1] if groups else None
        short = last and last[-1][1] - last[0][0] < ambang.HEARD_TOGETHER_SECONDS
        if short and piece[1] - last[0][0] <= ambang.SPEECH_MAX_SECONDS:
            last.append(piece)
        else:
            groups.append([piece])
    if len(groups) > 1:
        before, last = groups[-2:]
        short = last[-1][1] - last[0][0] < ambang.HEARD_TOGETHER_SECONDS
        if short and last[-1][1] - before[0][0] <= ambang.SPEECH_MAX_SECONDS:
            groups[-2:] = [before + last]
    return groups


def share_out(words: list[dict], pieces) -> list[list[dict]]:
    """Each word given to the piece it was said in, and kept inside that piece."""
    shares: list[list[dict]] = [[] for _ in pieces]
    at = 0
    for word in words:
        middle = (word["mulai"] + word["selesai"]) / 2
        if not word.get("lekat"):
            away = [max(a - middle, middle - b, 0) for a, b in pieces]
            at = max(at, away.index(min(away)))
        start, end = pieces[at]
        begin, stop = max(word["mulai"], start), min(word["selesai"], end)
        if begin < stop:
            word = {**word, "mulai": begin, "selesai": stop}
        shares[at].append(word)
    return shares


def stock_phrase(words: list[dict]) -> bool:
    """Whether this is only a line Whisper learned from video endings."""
    text = re.sub(r"[^a-z ]", "", " ".join(w["kata"] for w in words).lower()).strip()
    return any(text.startswith(line) for line in ambang.STOCK_PHRASES)


def wordless_sounds(pieces, words, levels: np.ndarray, floor: float) -> list[dict]:
    """Speech-like sound no word covers: usually "eee" or "emm" that Whisper dropped."""
    covered = np.zeros(len(levels), bool)
    for word in words:
        covered[int(word["mulai"] / STEP) : int(word["selesai"] / STEP) + 1] = True
    loud = levels > max(floor + ambang.WORD_ABOVE_FLOOR_DB, ambang.SILENT_DB)
    found = []
    for start, end in pieces:
        first, last = int(start / STEP), min(int(end / STEP), len(levels))
        begin = None
        for i in range(first, last + 1):
            open_sound = i < last and loud[i] and not covered[i]
            if open_sound and begin is None:
                begin = i
            elif not open_sound and begin is not None:
                if (i - begin) * STEP >= ambang.SOUND_GAP_SECONDS:
                    found.append({"mulai": round(begin * STEP, 2), "selesai": round(i * STEP, 2)})
                begin = None
    return found


def join_endings(words: list[dict]) -> list[dict]:
    """ "70" and "-an", or "1" and ",5", are heard as two words but written and shown as one."""
    result: list[dict] = []
    for word in words:
        glued = word.get("lekat")
        word = {key: value for key, value in word.items() if key != "lekat"}
        if result and glued:
            last = result[-1]
            result[-1] = last | {
                "kata": last["kata"] + word["kata"],
                "selesai": word["selesai"],
            }
        else:
            result.append(word)
    return result


def transcribe(
    samples: np.ndarray,
    language: str,
    names=None,
    pieces=None,
    recognise=whisper_words,
    *,
    whole_words=False,
) -> dict:
    levels = media.decibels(samples, step=STEP)
    floor = noise_floor(levels)
    pieces = speech_pieces(samples) if pieces is None else pieces
    result, every_word, invented = [], [], []

    def heard(start: float, end: float) -> list[dict]:
        part = samples[int(start * media.AUDIO_RATE) : int(end * media.AUDIO_RATE)]
        return [
            {
                "kata": w["kata"],
                "mulai": round(w["mulai"] + start, 3),
                "selesai": round(min(w["selesai"] + start, end), 3),
                **({"lekat": True} if whole_words and w.get("lekat") else {}),
            }
            for w in recognise(part, language, names)
        ]

    shared = []
    for group in stretches(pieces):
        shares = share_out(heard(group[0][0], group[-1][1]), group)
        for piece, words in zip(group, shares, strict=True):
            # A sentence said again is sometimes skipped, so its piece is heard once more alone.
            if not words and len(group) > 1 and piece[1] - piece[0] >= ambang.HEARD_ALONE_SECONDS:
                words = heard(*piece)
                if stock_phrase(words):
                    words = []
            shared.append((piece, words))
    for (start, end), words in shared:
        kept, ghost = split_by_energy(words, levels, floor)
        kept = leave_pauses_out(snap_to_sound(kept, levels, floor), levels, floor)
        kept = trim_breaths(kept, samples, levels)
        if whole_words:
            kept = join_endings(kept)
        invented += ghost
        every_word += kept
        if kept:
            result.append(
                {
                    "mulai": round(start, 3),
                    "selesai": round(end, 3),
                    "teks": " ".join(w["kata"] for w in kept),
                    "kata": kept,
                }
            )
    return {
        "bahasa": language,
        "bagian": result,
        "bunyi_tanpa_kata": wordless_sounds(pieces, every_word, levels, floor),
        "teks_tanpa_bunyi": invented,
    }


def as_text(name: str, transcript: dict) -> str:
    """The version an agent reads: one line per speech piece."""
    lines = [f"# {name}"]
    lines += [f"[{media.clock(p['mulai'])}] {p['teks']}" for p in transcript["bagian"]]
    lines += [
        f"[{media.clock(s['mulai'])}] (bunyi tanpa kata, {s['selesai'] - s['mulai']:.1f} detik)"
        for s in transcript["bunyi_tanpa_kata"]
    ]
    return "\n".join(lines) + "\n"
