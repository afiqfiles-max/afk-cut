"""Siapkan aset turunan: stiker berbingkai, serat kertas, dan logo biru.

Jalankan dari folder ini setelah foto dan logo ditaruh di aset/.
"""

import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

D = "aset/"

for nama in ("m2", "duo"):
    foto = Image.open(D + nama + ".webp").convert("RGBA")
    alas = Image.new("RGBA", (foto.width + 60, foto.height + 60), (0, 0, 0, 0))
    alas.paste(foto, (30, 30), foto)
    topeng = alas.getchannel("A").point(lambda v: 255 if v > 90 else 0)
    tepi = topeng.filter(ImageFilter.MaxFilter(29)).filter(ImageFilter.GaussianBlur(1.2))
    stiker = Image.new("RGBA", alas.size, (255, 253, 247, 0))
    stiker.putalpha(tepi)
    stiker.alpha_composite(alas)
    stiker.save(D + nama + "_stiker.png")

acak = np.random.default_rng(3)
halus = acak.normal(128, 30, (900, 900))
kasar = acak.normal(128, 60, (90, 90)).clip(0, 255).astype(np.uint8)
kasar = np.array(Image.fromarray(kasar).resize((900, 900), Image.BICUBIC), float)
serat = Image.fromarray((halus * 0.55 + kasar * 0.45).clip(0, 255).astype(np.uint8))
gambar = ImageDraw.Draw(serat)
random.seed(5)
for _ in range(1400):
    x, y = random.random() * 900, random.random() * 900
    ujung = (x + random.uniform(-14, 14), y + random.uniform(-5, 5))
    gambar.line([(x, y), ujung], fill=random.choice([86, 170]), width=1)
# alpha rendah: serat yang terlalu pekat terlihat berbintik
alpha = serat.point(lambda v: int(min(255, abs(v - 128) * 1.5) * 0.45))
Image.merge("RGBA", (serat, serat, serat, alpha)).save(D + "kertas.png")

logo = Image.open(D + "logo.png").convert("RGBA")
biru = Image.new("RGBA", logo.size, (10, 63, 160, 255))
biru.putalpha(logo.getchannel("A"))
biru.save(D + "logo_biru.png")
