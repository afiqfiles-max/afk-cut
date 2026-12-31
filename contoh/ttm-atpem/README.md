# Contoh: video layanan 9:16, tiga gaya digabung

Video 44 detik dari voice over, lima bagian: `huruf`, `kolase`, `infografis`, `kolase`, `huruf`.
Ditambah layer depan/tengah/belakang, kamera yang mengikuti ucapan, dan transisi antarbagian.

Contoh ini berdiri sendiri. Ia memakai renderer di folder ini, bukan `afk adegan`.
Bahasa visual ketiga gayanya meniru `src/afk_editor/panggung_alat/`.

## Yang tidak ada di repo
Foto orang, logo, suara, dan hasil video tidak disertakan. Alamat daftar di layar adalah contoh.
Taruh bahanmu sendiri di `aset/`:

| Berkas | Isi |
|---|---|
| `vo.wav` | voice over |
| `gedung.jpg` | foto gedung, mendatar, minimal 2560 px |
| `kelas.webp`, `grup.webp` | foto kegiatan |
| `m2.webp`, `duo.webp` | orang tanpa latar (transparan) |
| `logo.png` | logo putih transparan |
| `Anton.ttf`, `Archivo.ttf`, `BebasNeue.ttf`, `Cormorant.ttf` | dari `panggung_alat/huruf/` |
| `plus-jakarta-sans-latin-{500,700,800}-normal.woff2`, `kuas.woff2` | Plus Jakarta Sans dan Kaushan Script |

## Menjalankan
Butuh Node, Playwright, FFmpeg, serta Python dengan `numpy`, `pillow`, `soundfile`.

```text
python siapkan.py
node render.js still 1 12 30     cek beberapa detik dulu
node render.js                   semua frame
python audio.py                  musik dan efek buatan sendiri, dicampur dengan VO
python mux.py                    hasil: keluar/video.mp4
```

Semua waktu di `film.js` dan `audio.py` mengikuti VO aslinya. VO lain berarti detiknya diganti.

## Aturan dan pelajaran
Aturan umumnya ada di `skill/afk-editor/references/gerak-kedalaman.md`, tidak disalin ke sini.
Pelajaran khusus contoh ini:

- Layar `huruf` pertama pindah setelah kata terakhirnya sempat terbaca, bukan tepat saat kata berikut.
- Di `kolase`, bingkai kamera dulu ke potongan yang sudah ada. Kertas catatan di bawah baru datang belakangan.
- Panel `infografis` kedua harus sudah berisi judul dan angka sebelum hitungannya mulai.
- Klaim "hingga 50%" di layar selalu ditemani syaratnya.
