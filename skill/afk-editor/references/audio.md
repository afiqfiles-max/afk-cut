# Audio

Kamu tidak bisa mendengar. Semua keputusan suara dibuat dari angka, transkrip, dan gelombang. Katakan itu kalau pengguna bertanya soal rasa.

## Yang dikerjakan otomatis
- Ucapan disamakan per klip, fade 30 ms di tiap sambungan, suara rendah di bawah 70 Hz dibuang.
- Musik turun saat ada ucapan, naik lagi sesudahnya, dan memudar di akhir.
- Hasil akhir -14 LUFS dengan puncak di bawah -1 dBTP.

## Kalau QC menolak

| Temuan | Yang dilakukan |
|---|---|
| musik terlalu keras | `"musik": {"selisih_db": -3}`, turunkan bertahap |
| musik tidak terasa | naikkan `selisih_db` paling banyak 3, cek `selisih_musik_db` tetap di atas 10 |
| bunyi klik di sambungan | geser ujung potongan 20-40 ms ke bagian hening |
| kata terpotong | longgarkan `masuk` atau `keluar`; cek kata itu di `edit/transkrip` |
| subtitle meleset | betulkan `mulai` kata itu di `edit/transkrip/<klip>.json` |
| kalimat ganda | dua take ikut masuk; buang yang pertama |
| loudness meleset | lihat apakah ada klip yang hampir hening ditandai `asli`; ubah ke `latar` |

QC bisa salah dengar, terutama nama dan logat. Bandingkan dengan transkrip sumber di menit yang sama. Kalau sama utuhnya, tulis di BRIEF.md: `- Kata sudah dicek: kata=cocok dengan sumber`.

## Memilih musik
- Lagu dari pengguna didahulukan. `masuk` memilih bagian lagu yang dipakai; mulai di awal frasa.
- Lisensi unduhan yang diterima hanya CC0, domain publik, dan CC BY. Isi `edit/KREDIT.md` disertakan saat menyerahkan, karena CC BY wajib dicantumkan.
- Cocokkan dengan isi: BPM 80-100 untuk cerita, 120-130 untuk montage padat. Hindari lagu yang energinya datar dari awal sampai akhir.
- Talking head boleh tanpa musik. Tambahkan hanya kalau pengguna meminta atau profilnya memang begitu.

## Suasana asli
Tawa, sorak, dan bunyi alat membuat event terasa nyata. Pakai `latar` untuk shot yang suaranya mendukung gambar, `bisu` untuk angin, obrolan kru, atau dengung.
