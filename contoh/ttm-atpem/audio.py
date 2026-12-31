"""Bed musik + SFX buatan sendiri (tanpa lisensi), di-mix dengan VO."""

import subprocess

import numpy as np
import soundfile as sf

SR, DUR = 48000, 44.0
N = int(SR * DUR)
rng = np.random.default_rng(7)
t = np.arange(N) / SR
music = np.zeros(N)


def add(dst, sig, at):
    i = int(at * SR)
    j = min(N, i + len(sig))
    if j > i >= 0:
        dst[i:j] += sig[: j - i]


def hz(m):
    return 440 * 2 ** ((m - 69) / 12)


def note(m, dur, decay, harm=(1, 0.3, 0.12)):
    x = np.arange(int(dur * SR)) / SR
    s = sum(a * np.sin(2 * np.pi * hz(m) * (k + 1) * x) for k, a in enumerate(harm))
    return s * np.exp(-x / decay) * np.minimum(1, x / 0.008)


BEAT = 60 / 96
CHORDS = [(48, 60, 64, 67), (45, 57, 60, 64), (41, 57, 60, 65), (43, 55, 59, 62)]
for bar in range(int(DUR / (4 * BEAT)) + 1):
    c, start = CHORDS[bar % 4], bar * 4 * BEAT
    for m in c[1:]:
        x = np.arange(int(4 * BEAT * SR)) / SR
        env = np.minimum(1, x / 0.4) * np.minimum(1, (x[-1] - x) / 0.4)
        add(
            music,
            0.05 * env * (np.sin(2 * np.pi * hz(m) * x) + np.sin(2 * np.pi * hz(m) * 1.004 * x)),
            start,
        )
    for b in range(8):
        add(
            music,
            0.09 * note(c[1 + [0, 1, 2, 1, 0, 2, 1, 2][b]] + 12, 0.5, 0.14),
            start + b * BEAT / 2,
        )
    if start >= 4.4:  # ritme masuk setelah hook
        for b in range(4):
            x = np.arange(int(0.22 * SR)) / SR
            kick = np.sin(2 * np.pi * (48 * x + 2.2 * (1 - np.exp(-x * 40)))) * np.exp(-x / 0.07)
            add(music, 0.22 * kick, start + b * BEAT)
            hat = np.diff(rng.standard_normal(int(0.05 * SR)), prepend=0) * np.exp(
                -np.arange(int(0.05 * SR)) / SR / 0.012
            )
            add(music, 0.02 * hat, start + b * BEAT + BEAT / 2)
        add(music, 0.14 * note(c[0], 2 * BEAT, 0.6, (1, 0.2)), start)
        add(music, 0.14 * note(c[0], 2 * BEAT, 0.6, (1, 0.2)), start + 2 * BEAT)
music *= np.minimum(1, t / 0.5) * np.minimum(1, (DUR - t) / 1.6)

sfx = np.zeros(N)


def noise_hit(dur, smooth, shape):
    n = int(dur * SR)
    w = np.convolve(rng.standard_normal(n), np.ones(smooth) / smooth, "same")
    return w * shape(np.arange(n) / n)


for b in [2.1, 4.74, 25.2, 35.58, 39.38]:  # whoosh
    add(sfx, 0.5 * noise_hit(0.5, 24, lambda x: np.sin(np.pi * x) ** 3), b - 0.25)
for b in [7.6, 15.74, 22.78, 28.56]:  # kertas disobek/ditarik
    add(
        sfx,
        0.22
        * noise_hit(
            0.55, 3, lambda x: np.sin(np.pi * x) ** 2 * (0.6 + 0.4 * np.sign(np.sin(90 * x)))
        ),
        b - 0.27,
    )
for at in [1.72, 3.5, 3.95, 37.0, 37.3, 40.1]:  # dentum
    x = np.arange(int(0.4 * SR)) / SR
    add(sfx, 0.5 * np.sin(2 * np.pi * (40 * x + 3 * (1 - np.exp(-x * 30)))) * np.exp(-x / 0.1), at)
for at in [
    4.8,
    8.98,
    9.5,
    10.94,
    11.42,
    12.4,
    16.5,
    17.56,
    18.94,
    21.88,
    30.42,
    31.22,
    32.34,
]:  # ketuk kertas
    add(sfx, 0.3 * noise_hit(0.07, 6, lambda x: np.exp(-x * 7)), at)
for at in [23.1 + i * 0.09 for i in range(8)] + [24.45, 38.1, 40.45]:  # pop
    add(sfx, 0.09 * note(84, 0.16, 0.04, (1,)), at)
for at, m in [(26.14, 79), (27.14, 86), (34.02, 84), (36.86, 81)]:
    add(sfx, 0.12 * note(m, 0.9, 0.3), at)

vo = np.frombuffer(
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-i",
            "aset/vo.wav",
            "-ac",
            "1",
            "-ar",
            str(SR),
            "-f",
            "f32le",
            "-",
        ],
        capture_output=True,
        check=True,
    ).stdout,
    np.float32,
)
voice = np.zeros(N)
add(voice, vo, 0)

# ducking: musik turun saat ada suara
win = int(0.25 * SR)
level = np.sqrt(np.convolve(voice**2, np.ones(win) / win, "same").clip(0))
duck = 1 - 0.55 * np.clip(level / 0.04, 0, 1)
duck = np.convolve(duck, np.ones(win) / win, "same")
bed = music * duck


def rms(x, m):
    return 20 * np.log10(np.sqrt(np.mean(x[m] ** 2)) + 1e-12)


talk = level > 0.03
bed *= 10 ** ((rms(voice, talk) - 19 - rms(bed, talk)) / 20)  # musik 19 dB di bawah suara
mix = voice + bed + sfx * 0.6
print(f"suara-musik saat bicara: {rms(voice, talk) - rms(bed, talk):.1f} dB")
sf.write("keluar/mix.wav", mix, SR, subtype="FLOAT")
