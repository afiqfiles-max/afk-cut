"""Gabungkan frame dan suara jadi MP4, loudness -14 LUFS (dua lintasan)."""

import json
import subprocess

DASAR = "I=-14:TP=-1.5:LRA=11"
SUARA = "keluar/mix.wav"

ukur = ["ffmpeg", "-i", SUARA, "-af", f"loudnorm={DASAR}:print_format=json", "-f", "null", "-"]
log = subprocess.run(ukur, capture_output=True, text=True, check=True).stderr
d = json.loads(log[log.rindex("{") : log.rindex("}") + 1])
saring = ":".join(
    [
        f"loudnorm={DASAR}:linear=true",
        f"measured_I={d['input_i']}",
        f"measured_TP={d['input_tp']}",
        f"measured_LRA={d['input_lra']}",
        f"measured_thresh={d['input_thresh']}",
        f"offset={d['target_offset']}",
    ]
)
perintah = [
    "ffmpeg -v error -y -framerate 30 -i keluar/frame/%05d.jpg",
    f"-i {SUARA} -af {saring} -ar 48000",
    "-c:v libx264 -crf 18 -preset slow -pix_fmt yuv420p",
    "-c:a aac -b:a 192k -movflags +faststart -shortest keluar/video.mp4",
]
subprocess.run(" ".join(perintah).split(), check=True)
