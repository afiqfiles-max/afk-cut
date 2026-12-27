# Teks di layar

## Subtitle
Bawaan: Montserrat SemiBold putih, 2-4 kata, muncul kata demi kata, di sekitar 60% tinggi layar. Ubah lewat `teks` di `edl.json`:

```json
"teks": {"font": "Poppins SemiBold", "warna": "FFFFFF", "posisi": 0.55, "ukuran": 0.045,
  "sorotan": ["jendela", "gratis"], "warna_sorotan": "FFD24A", "font_sorotan": null, "huruf_kecil": false}
```

- Bawaan `posisi` 0.6 dan `ukuran` 0.042 (bagian dari tinggi layar).
- `false` mematikan subtitle. SRT tetap dibuat.
- `sorotan` paling banyak satu kata per beberapa kalimat, hanya kata yang membawa maksud. Satu cara pembeda saja: warna atau font.
- Jangan menutupi wajah. Kalau pembicara dekat, turunkan `posisi` ke 0.65-0.7.

## Ejaan
Ditulis di BRIEF.md, dipisah titik koma:

```
- Ejaan nama: Siginjai; Padel Merdeka; Rahma; rama=Rahma
```

- Nama dua kata atau yang terpecah dibetulkan sendiri.
- Nama satu kata yang mirip kata biasa harus ditulis `salahnya=benarnya`, supaya "ramah" tidak berubah jadi "Rahma".
- Istilah yang sering salah dengar lebih baik diberikan sejak awal: `afk baca "<folder>" --istilah "Siginjai, Huru Hara Fest"`.
- Setelah render, baca `edit/hasil.srt` dari awal sampai akhir. Salah ketik di subtitle adalah cacat yang paling cepat dilihat penonton.

## Menulis teks layar
- Bahasa lisan yang dipakai pembicaranya. Jangan membakukan "nggak" menjadi "tidak".
- Satu gagasan, paling banyak 6 kata.
- Sebut benda, orang, tempat, atau angka. "Sewa turun jadi 2 juta" mengalahkan "Solusi hemat untuk kamu".
- Hindari terjemahan kaku: "mari kita selami", "tahukah kamu", "lebih dari sekadar".
- Hindari kalimat yang bisa dipakai acara mana pun: "momen berharga", "kebersamaan yang indah".
- Angka memakai cara Indonesia: 2,5 juta, 14.30, 17 Agustus.
- Nama, jabatan, angka, dan tanggal harus ada di `edit/FAKTA.md`.
