<div align="center">

<img src="docs/sampul.svg" alt="The word afk-cut sliced by a cut line. Below it a timeline: silence, ums and retakes are crossed out in red and removed, the rest closes up and gets captions" width="100%">

# afk-cut

**You go AFK. Claude cuts the video.**

A skill for [Claude Code](https://code.claude.com) that turns one folder of footage into an MP4 ready to post.
Name the folder, answer 3-5 questions, then watch the result. Revise by chat: "0:14 drags".

[![license MIT](https://img.shields.io/badge/license-MIT-ff4433?style=flat-square&labelColor=222427)](LICENSE)
[![Windows 11](https://img.shields.io/badge/Windows-11-93a9ff?style=flat-square&labelColor=222427)](#install-on-windows)
[![render cost free](https://img.shields.io/badge/render%20cost-free-57c795?style=flat-square&labelColor=222427)](#requirements)
[![output 25 fps MP4](https://img.shields.io/badge/output-25%20fps%20MP4-ffd84d?style=flat-square&labelColor=222427)](#gallery)

[How it works](#how-it-works) · [Gallery](#gallery) · [Checks](#checked-before-delivery) · [Install](#install-on-windows) · [Use](#use) · [Limits](#limits)

</div>

---

## How it works

<img src="docs/alur.svg" alt="You name a folder, answer 3-5 questions, then watch the result. In between, Claude reviews the footage, plans the cuts, renders, measures and critiques at most twice" width="100%">

Claude reads image sheets and a transcript of your footage instead of guessing from file names. Each chosen cut goes into a plan with its reason. Each discarded part is listed in `dibuang.md`, so you can ask for one back.

## Gallery

Three kinds of video, six styles each. All tiles are short, silent pieces of finished renders. The talking head footage belongs to its original creators and is shown only to demonstrate the editing styles ([credits](KREDIT-KODE.md)). One video can combine up to three styles.

### Talking head

<table>
<tr><td align="center" valign="top" width="33%"><img src="docs/gaya/duduk.webp" alt="Talking head, duduk style: seated: hot key words on the chest" width="100%"><br><b>duduk</b><br><sub>seated: hot key words on the chest</sub></td><td align="center" valign="top" width="33%"><img src="docs/gaya/studio.webp" alt="Talking head, studio style: tiny capitals against very large words" width="100%"><br><b>studio</b><br><sub>tiny capitals against very large words</sub></td><td align="center" valign="top" width="33%"><img src="docs/gaya/tutorial.webp" alt="Talking head, tutorial style: words and cards above the head" width="100%"><br><b>tutorial</b><br><sub>words and cards above the head</sub></td></tr>
<tr><td align="center" valign="top" width="33%"><img src="docs/gaya/warna.webp" alt="Talking head, warna style: fat coloured words that follow the speaker" width="100%"><br><b>warna</b><br><sub>fat coloured words that follow the speaker</sub></td><td align="center" valign="top" width="33%"><img src="docs/gaya/podcast.webp" alt="Talking head, podcast style: leaning type, glowing lines behind the head" width="100%"><br><b>podcast</b><br><sub>leaning type, glowing lines behind the head</sub></td><td align="center" valign="top" width="33%"><img src="docs/gaya/mewah.webp" alt="Talking head, mewah style: gold details for homes and products" width="100%"><br><b>mewah</b><br><sub>gold details for homes and products</sub></td></tr>
</table>

### Event highlight

<table>
<tr><td align="center" valign="top" width="33%"><img src="docs/gaya/recap.webp" alt="Highlight, recap style: black-and-white hits, titles standing on the floor" width="100%"><br><b>recap</b><br><sub>black-and-white hits, titles standing on the floor</sub></td><td align="center" valign="top" width="33%"><img src="docs/gaya/konser.webp" alt="Highlight, konser style: neon behind the performer, light beams" width="100%"><br><b>konser</b><br><sub>neon behind the performer, light beams</sub></td><td align="center" valign="top" width="33%"><img src="docs/gaya/kinetik.webp" alt="Highlight, kinetik style: frozen poses, measuring lines, camera grids" width="100%"><br><b>kinetik</b><br><sub>frozen poses, measuring lines, camera grids</sub></td></tr>
<tr><td align="center" valign="top" width="33%"><img src="docs/gaya/perjalanan.webp" alt="Highlight, perjalanan style: long shots, titles behind the scenery" width="100%"><br><b>perjalanan</b><br><sub>long shots, titles behind the scenery</sub></td><td align="center" valign="top" width="33%"><img src="docs/gaya/majalah.webp" alt="Highlight, majalah style: paper cutouts, film strips, printed photos" width="100%"><br><b>majalah</b><br><sub>paper cutouts, film strips, printed photos</sub></td><td align="center" valign="top" width="33%"><img src="docs/gaya/editorial.webp" alt="Highlight, editorial style: brush strokes on paper, quiet captions" width="100%"><br><b>editorial</b><br><sub>brush strokes on paper, quiet captions</sub></td></tr>
</table>

### Motion graphic from a voice recording

<table>
<tr><td align="center" valign="top" width="33%"><img src="docs/gaya/kolase.webp" alt="Motion graphic, kolase style: cut paper and prints on a table" width="100%"><br><b>kolase</b><br><sub>cut paper and prints on a table</sub></td><td align="center" valign="top" width="33%"><img src="docs/gaya/gelap.webp" alt="Motion graphic, gelap style: one glowing object in a dark room" width="100%"><br><b>gelap</b><br><sub>one glowing object in a dark room</sub></td><td align="center" valign="top" width="33%"><img src="docs/gaya/aplikasi.webp" alt="Motion graphic, aplikasi style: phone screens, typing, buttons" width="100%"><br><b>aplikasi</b><br><sub>phone screens, typing, buttons</sub></td></tr>
<tr><td align="center" valign="top" width="33%"><img src="docs/gaya/huruf.webp" alt="Motion graphic, huruf style: giant words between real objects" width="100%"><br><b>huruf</b><br><sub>giant words between real objects</sub></td><td align="center" valign="top" width="33%"><img src="docs/gaya/brand.webp" alt="Motion graphic, brand style: clean pages in brand colours" width="100%"><br><b>brand</b><br><sub>clean pages in brand colours</sub></td><td align="center" valign="top" width="33%"><img src="docs/gaya/infografis.webp" alt="Motion graphic, infografis style: numbers, icons and paths" width="100%"><br><b>infografis</b><br><sub>numbers, icons and paths</sub></td></tr>
</table>

There are also plain cuts for talking heads and events (`polos`), and `dinamis`, a fast talking head style. Highlight and motion graphic styles are 9:16 only.

## Checked before delivery

`afk qc` measures the finished MP4. If something fails, `afk serah` (hand over) refuses to deliver it.

| Checked | Rejected, for example |
|---|---|
| Speech | a word clipped at a cut |
| Captions | text that is out of step with the voice |
| Sound | average loudness more than 1 LUFS (loudness unit) away from −14, or a click at a cut |
| Music | music that covers the speaker |
| Picture | black frames, wrong length |

After that, a separate agent watches the result as a critic, for two rounds at most.

## Requirements

- [Claude Code](https://code.claude.com)
- Python 3.10 to 3.13
- FFmpeg 6 or newer
- Node 22.19 or newer
- Chrome or Edge
- The Inter and Kaushan Script fonts, free on [Google Fonts](https://fonts.google.com)

Built and used on Windows 11. The code prepares for macOS and Linux, but it has not been tested there.

## Install on Windows

On the GitHub page, click **Code**, then **Download ZIP**, and extract it. Keep the folder in a permanent place, because the skill calls the program inside it. Open PowerShell in that folder and run these one by one:

```powershell
winget install --id Python.Python.3.12 -e
winget install --id Gyan.FFmpeg -e
winget install --id OpenJS.NodeJS.LTS -e
```

Close PowerShell and open it again in the same folder:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -e .
npm ci
.venv\Scripts\afk cek --ukur
.venv\Scripts\afk pasang
```

- `afk cek --ukur` (check and measure) names what is missing, then downloads and picks a transcription model your laptop can run. This step is required.
- `afk pasang` (install) copies the skill to `~/.claude/skills/afk-editor`. Run it again if you move the folder.
- The model that cuts people out of the background (176 MB) downloads itself the first time it is needed.

On macOS and Linux, use `python3` instead of `py -3.12`, and `.venv/bin/` instead of `.venv\Scripts\`.

## Use

Open Claude Code and write:

```text
Edit the video in D:\Footage\interview into a 60-second reel
```

- Your original footage is only read. Results go into an `edit` folder inside the footage folder.
- Claude reads sample images and the transcript. The full video file is not sent.
- Speech is assumed to be Indonesian. Say so if your footage is in another language.
- Distant microphones in echoing rooms are often transcribed wrongly.

You can also have the cutting and caption style copied from a video you like: ask Claude to make a style profile from it.

## Limits

- Unclear speech can be transcribed wrongly. Read the on-screen text and names before posting.
- Claude sees pictures and measures sound, but does not hear like a person. Listen once before you upload.
- Rendering takes time and disk space. A two-minute video can leave several GB of working files in `edit`.
- Claude Code usage follows your plan. The tools and the rendering on your laptop are free.
- The skill's instructions, messages and command names are in Indonesian.

## For developers

```powershell
.venv\Scripts\python -m pip install -e ".[dev]"
.venv\Scripts\python -m pytest
.venv\Scripts\python -m ruff check .
.venv\Scripts\python scripts\scan_slop.py
```

Codes such as `AC-12` and `EC-05` in comments and test names refer to a planning document that is not included.

## License

The afk-cut code is under the [MIT license](LICENSE) © Afiq K. Inside Claude Code the skill is called `afk-editor`. Fonts, models and gallery footage from other people keep their own licenses, listed in [`KREDIT-KODE.md`](KREDIT-KODE.md).

Its sibling for motion graphics from scratch: [afk-motion-studio](https://github.com/afiqfiles-max/afk-motion-studio).
