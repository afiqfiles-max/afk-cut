<div align="center">

<img src="docs/sampul.svg" alt="Tulisan afk-cut terbelah garis potong. Di bawahnya timeline: bagian yang diam, eee, dan diulang dicoret merah lalu dibuang, sisanya dirapatkan dan diberi teks" width="100%">

# afk-cut

**Kamu AFK. Claude yang memotong videonya.**

Skill untuk [Claude Code](https://code.claude.com) yang mengubah satu folder rekaman menjadi MP4 siap tayang.
Sebut foldernya, jawab 3-5 pertanyaan, lalu tonton hasilnya. Revisi lewat chat: "0:14 kelamaan".

[![lisensi MIT](https://img.shields.io/badge/lisensi-MIT-ff4433?style=flat-square&labelColor=222427)](LICENSE)
[![Windows 11](https://img.shields.io/badge/Windows-11-93a9ff?style=flat-square&labelColor=222427)](#pasang-di-windows)
[![biaya render gratis](https://img.shields.io/badge/biaya%20render-gratis-57c795?style=flat-square&labelColor=222427)](#kebutuhan)
[![keluaran MP4 25 fps](https://img.shields.io/badge/keluaran-MP4%2025%20fps-ffd84d?style=flat-square&labelColor=222427)](#yang-bisa-dibuat)

[Cara kerja](#cara-kerja) · [Yang bisa dibuat](#yang-bisa-dibuat) · [Pemeriksaan](#yang-diperiksa-sebelum-diserahkan) · [Pasang](#pasang-di-windows) · [Pakai](#pakai) · [Batasan](#batasan)

</div>

---

## Cara kerja

<img src="docs/alur.svg" alt="Kamu menyebut folder, menjawab 3-5 pertanyaan, lalu menonton hasil. Di antaranya Claude menonton rekaman, menyusun potongan, merender, mengukur, dan mengkritik paling banyak dua kali" width="100%">

Claude membaca lembar gambar dan transkrip rekamanmu, bukan menebak dari nama file. Potongan yang dipilih ditulis di rencana, lengkap dengan alasannya. Yang dibuang juga dicatat di `dibuang.md`, jadi kamu bisa minta satu bagian dikembalikan.

## Yang bisa dibuat

Ada 21 gaya, dan satu video boleh menggabungkan sampai tiga. Gaya highlight dan motion graphic hanya untuk 9:16.

### Motion graphic dari rekaman suara

Kirim suaranya, gambarnya dibuat mengikuti kata. Keenam contoh ini potongan hasil render skill ini, tanpa suara:

<table>
<tr><td align="center" valign="top" width="33%"><img src="docs/gaya/kolase.webp" alt="Contoh bergerak gaya kolase: potongan foto dan kertas di atas meja" width="100%"><br><b>kolase</b><br><sub>potongan foto dan kertas di atas meja</sub></td><td align="center" valign="top" width="33%"><img src="docs/gaya/gelap.webp" alt="Contoh bergerak gaya gelap: satu benda bercahaya di ruang gelap" width="100%"><br><b>gelap</b><br><sub>satu benda bercahaya di ruang gelap</sub></td><td align="center" valign="top" width="33%"><img src="docs/gaya/aplikasi.webp" alt="Contoh bergerak gaya aplikasi: layar HP, ketikan, dan tombol" width="100%"><br><b>aplikasi</b><br><sub>layar HP, ketikan, dan tombol</sub></td></tr>
<tr><td align="center" valign="top" width="33%"><img src="docs/gaya/huruf.webp" alt="Contoh bergerak gaya huruf: kata raksasa di antara benda" width="100%"><br><b>huruf</b><br><sub>kata raksasa di antara benda</sub></td><td align="center" valign="top" width="33%"><img src="docs/gaya/brand.webp" alt="Contoh bergerak gaya brand: halaman rapi dengan warna merek" width="100%"><br><b>brand</b><br><sub>halaman rapi dengan warna merek</sub></td><td align="center" valign="top" width="33%"><img src="docs/gaya/infografis.webp" alt="Contoh bergerak gaya infografis: angka, ikon, dan jalur" width="100%"><br><b>infografis</b><br><sub>angka, ikon, dan jalur</sub></td></tr>
</table>

### Orang bicara ke kamera

<img src="docs/gaya-orang.svg" alt="Sketsa delapan gaya orang bicara: polos, dinamis, duduk, studio, tutorial, warna, podcast, mewah" width="100%">

### Highlight acara

<img src="docs/gaya-acara.svg" alt="Sketsa tujuh gaya highlight: polos, recap, konser, kinetik, perjalanan, majalah, editorial" width="100%">

Dua baris di atas adalah sketsa susunan, bukan hasil render. Video uji untuk gaya itu berisi orang sungguhan, jadi tidak ditampilkan di sini.

## Yang diperiksa sebelum diserahkan

`afk qc` mengukur file MP4 yang sudah jadi. Kalau ada yang gagal, `afk serah` menolak menyerahkannya.

| Diperiksa | Contoh yang ditolak |
|---|---|
| Ucapan | kata terpotong di sambungan |
| Teks layar | muncul tidak pas dengan ucapannya |
| Suara | keras rata-rata lebih dari 1 LUFS (satuan keras suara) di luar −14, atau bunyi klik di sambungan |
| Musik | menutupi orang bicara |
| Gambar | frame hitam, durasi yang meleset |

Setelah itu satu agen terpisah menonton hasilnya sebagai pengkritik, paling banyak dua putaran.

## Kebutuhan

- [Claude Code](https://code.claude.com)
- Python 3.10 sampai 3.13
- FFmpeg 6 atau lebih baru
- Node 22.19 atau lebih baru
- Chrome atau Edge
- Huruf Inter dan Kaushan Script, gratis di [Google Fonts](https://fonts.google.com)

Skill ini dibuat dan dipakai di Windows 11. Kodenya menyiapkan macOS dan Linux, tetapi belum diuji di sana.

## Pasang di Windows

Di halaman GitHub, klik **Code**, lalu **Download ZIP**, dan ekstrak. Taruh foldernya di tempat tetap, karena skill memanggil program di dalamnya. Buka PowerShell di folder itu, lalu jalankan satu per satu:

```powershell
winget install --id Python.Python.3.12 -e
winget install --id Gyan.FFmpeg -e
winget install --id OpenJS.NodeJS.LTS -e
```

Tutup PowerShell dan buka lagi di folder yang sama:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -e .
npm ci
.venv\Scripts\afk cek --ukur
.venv\Scripts\afk pasang
```

- `afk cek --ukur` menyebut yang masih kurang, lalu mengunduh dan memilih model transkripsi (pengubah ucapan menjadi teks) yang sanggup dijalankan laptopmu. Langkah ini wajib.
- `afk pasang` menyalin skill ke `~/.claude/skills/afk-editor`. Ulangi kalau foldernya dipindah.
- Model pemotong orang (176 MB) diunduh sendiri saat pertama kali dibutuhkan.

Di macOS dan Linux, ganti `py -3.12` dengan `python3` dan `.venv\Scripts\` dengan `.venv/bin/`.

## Pakai

Buka Claude Code, lalu tulis:

```text
Edit video di folder D:\Rekaman\wawancara jadi reels 60 detik
```

- Rekaman asli hanya dibaca. Semua hasil masuk ke folder `edit` di dalam folder rekaman itu.
- Gambar contoh dan transkrip dibaca oleh Claude. File video utuh tidak dikirim.
- Sediakan ruang kosong di drive tempat rekaman, karena file kerja dan hasil render disimpan di sana.
- Bahasa ucapan bawaannya Indonesia. Sebutkan kalau rekamannya berbahasa lain.
- Suara dari mikrofon jauh di ruangan bergema sering salah ditranskrip. Periksa teks di layar sebelum tayang.

Gaya potongan dan teksnya bisa ditiru dari video contohmu: minta Claude membuat profil gaya dari video itu.

## Batasan

- Ucapan yang tidak jelas bisa salah ditranskrip. Baca teks layar dan nama orang sebelum tayang.
- Claude melihat gambar dan mengukur suara, tetapi tidak mendengar seperti manusia. Dengarkan sekali sebelum diunggah.
- Render memakan waktu dan ruang disk. Satu video dua menit meninggalkan file kerja beberapa GB di folder `edit`.
- Pemakaian Claude Code mengikuti paketmu. Yang gratis adalah alat dan render di laptop.
- Petunjuk, pesan, dan teks bawaannya berbahasa Indonesia.

## Untuk yang mengubah kodenya

```powershell
.venv\Scripts\python -m pip install -e ".[dev]"
.venv\Scripts\python -m pytest
.venv\Scripts\python -m ruff check .
.venv\Scripts\python scripts\scan_slop.py
```

Kode seperti `AC-12` dan `EC-05` di komentar dan nama test adalah nomor syarat dari dokumen perencanaan yang tidak disertakan.

## Lisensi

Kode afk-cut memakai lisensi [MIT](LICENSE) © Afiq K. Di dalam Claude Code skill ini bernama `afk-editor`. Huruf, model, dan gambar contoh dari pihak lain punya lisensinya sendiri, tercatat di [`KREDIT-KODE.md`](KREDIT-KODE.md).

Skill saudaranya untuk motion graphic dari nol: [afk-motion-studio](https://github.com/afiqfiles-max/afk-motion-studio).
