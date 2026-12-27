# Enam gaya highlight

Pengguna memberi folder rekaman dan lagu, kamu memilih gaya dan menyusun shot. Tiap gaya punya jenis shot sendiri, digambar oleh `afk render`; kamu tidak menulis kode. Aturan memilih momen, beat, dan ucapan tetap di `event.md`: baca itu dulu. Hanya 9:16.

## Memilih gaya
Pengguna tidak menyebut gaya: usulkan satu dengan alasan dari rekamannya.

| Gaya | Cocok untuk | Yang membuatnya khas |
|---|---|---|
| `recap` | upacara, festival, pernikahan ramai | aksen hitam putih, judul 3D menapak di lantai, gambar mengecil saat tenang, foto cetak di akhir |
| `konser` | panggung, malam, lampu | berkas cahaya, neon di belakang orang, gerakan membekas, tiga panel tegak |
| `kinetik` | olahraga, tari, aksi | gambar beku dengan garis ukur, lintasan yang dilacak, kisi kamera, deret pose |
| `perjalanan` | alam, jalan, tempat | shot panjang yang larut, judul di belakang puncak, kalimat kecil miring |
| `majalah` | teman, busana, produk | potongan kertas, lensa cembung, pita film, foto cetak |
| `editorial` | orang bicara, isu, profil | sapuan kuas di atas kertas, terjemahan kecil, kata besar di belakang pembicara |

**Gaya bukan warna.** Pakai paling sedikit empat jenis shot khas gayanya. Video yang isinya hampir semua `biasa`, `jalan`, atau `zum` akan terlihat sama dengan gaya lain.

## edl.json
```json
{"jenis": "event", "fps": 25, "ukuran": [1080, 1920], "montase": "recap",
 "judul": "INE AHO", "info": ["ISSELE UKU 2026"], "bukan_fakta": {"CUCI MALAM": "judul karangan"},
 "potongan": [{"id": 1, "sumber": "A.mp4", "masuk": 4.7, "keluar": 5.7, "alasan": "topeng menoleh", "suara": "bisu",
   "shot": {"jenis": "biasa", "dari": [0.5, 0.3, 1.3, -2], "ke": [0.5, 0.3, 1.05, 1], "keluar": "kanan"}}]}
```
- `judul`: pindah baris dengan `\n`, paling banyak 2 baris. Tiga baris hanya kalau semua shot judulnya `gelap`, `papan`, `bulat`, atau `sampul`. `info`: baris kecil; jumlahnya mengikuti shot yang dipakai. Nama, angka, dan tanggal butuh sumber di `FAKTA.md`. Tulisan karangan dicatat di `bukan_fakta` beserta alasannya.
- `warna_kunci`: warna aksen video, enam angka tanpa #. Aksen gayanya bergeser ke warna itu; tanpa ini warna bawaan gaya.
- Tidak bisa bersama `sisipan`, `adegan`, atau `gaya_gambar`. Menggabungkan gaya: `kombinasi.md`. `efek` hanya `lambat` dan `cepat`.

## Isian kamera
Berlaku untuk semua shot, kecuali yang memakai `isi` dan yang tanpa rekaman (`gelap`, `ukiran`, `tutup`).

| Isian | Guna |
|---|---|
| `dari`, `ke` | kamera: [kiri-kanan, atas-bawah, zoom 1-2.5, putar -15 sampai 15]. Tanpa ini: maju pelan ke `fokus` |
| `laju` | [cepat, pelan, detik]: mulai cepat lalu melambat. Rata-ratanya mengikuti `efek`. Tidak untuk ucapan `asli` |
| `masuk`, `keluar` | sapuan `kiri`, `kanan`, `atas`, `bawah`, `zoom`, `putar`. `keluar` harus sama dengan `masuk` shot berikutnya. Hanya untuk `biasa`, `lantai`, `intim`, `sinar`, `jalan`, `garisluar`, `zum` |
| `lama` | detik sapuan 0.1-0.6, bawaannya 0.24 |
| `terang` | di bawah 1 mencerahkan, di atas 1 menggelapkan |
| `hentak` | dorongan zoom di awal, 0.15-0.45 |
| `lengkung` | kamera melewati titik tengah dengan mulus |
| `bareng` | penyanyi di klip mengikuti lagu: klipnya rekaman lagu itu sendiri |

`bidang` [kiri, atas, kanan, bawah] memilih orang yang dipotong kalau ada beberapa. `isi` daftar gambar: `{"sumber", "masuk", "fokus", "zoom", "terang", "negatif"}`.

## Jenis shot

| Gaya | Shot |
|---|---|
| `recap` | `biasa` (`kilau`: benda terang berpendar) · `aksen` hitam putih, `isi` 2-6 bergantian, tiap gambar paling sedikit 3 frame · `lantai` judul di lantai, `letak` [x, y] · `intim` layar lebar (`mengecil`, `membuka`) · `foto` jadi foto cetak · `gelap` judul penutup |
| `konser` | `biasa` (`kilau`) · `nama` neon di belakang orang · `mekar` hitam putih jadi warna di detik `saat` · `sinar` · `ekor` gerakan membekas · `tiga` panel · `papan` judul besar · `akhir` (`saat` detik cahaya padam) |
| `kinetik` | `jalan` (`negatif`) · `beku` di `detik` (`judul`, `balik`) · `lacak` mengikuti orang · `strip` `isi` 3 · `kisi` `isi` 6 · `gema` deret pose (`rentang` detik, `jumlah_pose`, `teks`) · `akhir` (`langit`: judul di langit) |
| `perjalanan` | `biasa` (`teks`, `tinggi`) · `awan` judul di belakang puncak · `garisluar` (`kata`) · `penutup`. Hanya gaya ini punya `keluar: "larut"`: klipnya butuh 0,6 detik lebih sesudah `keluar` |
| `majalah` | `zum` · `bulat` lensa cembung (`judul`) · `tumpuk` guntingan orang di `detik` (`kata`, `merah`) · `pita` `isi` 3-5 · `pinggiran` (`kata` di belakang, `kertas` di depan) · `jepret` · `cetak` `isi` 2-4 · `sampul` penutup |
| `editorial` | `dekat` · `kuas` · `bingkai` · `tinta` orang di atas sapuan merah · `serif` (`kata`, `nama`) · `ukiran` (`gambar` di `edit/aset`) · `tutup` |

- Pemotong orang butuh satu orang yang jelas dan tidak terpotong tepi: `nama`, `beku`, `lacak`, `gema`, `tumpuk`, `pinggiran`, `sampul`, `tinta`, `serif`, `garisluar`, dan `akhir` di `konser` dan `kinetik`.
- `gema`: kamera nyaris diam, orangnya berpindah jauh. `lantai`: lantai kosong di sepertiga bawah.
- `awan` dan `langit`: langit lebih terang daripada benda di depannya.
- `editorial`: ucapan memakai `suara: "asli"`. Bahasa asing: `terjemahan` [[detik mulai, selesai, "teks"]] memakai detik klip asli. Tanpa itu, kata dari transkrip yang tampil. Kata besar harus kata yang sedang diucapkan.

## Susunan
1. Shot pertama langsung wajah atau aksi terkuat. Gaya `recap`: judul terbaca sebelum detik 4.
2. Shot pendek 1 beat di bagian ramai, satu bagian tenang 3-4 beat, shot terpanjang di akhir untuk judul penutup.
3. Sapuan hanya di beberapa sambungan, searah gerakan di gambar. Sisanya potongan tegas di beat.
4. Gerak lambat di bawah 0.7 paling banyak dua. Rekaman yang sama tidak boleh tampil dua kali, termasuk di `isi`.

## Langkah
1. Buka klip yang akan dipakai di awal, tengah, dan akhir rentangnya. Catat letak orang untuk `fokus` dan `dari`.
2. `afk periksa` sampai lolos, lalu `afk render --draf` (setengah ukuran, sekitar satu menit).
3. Buka `edit/draf.mp4` tiap 0,4 detik. Yang dicari: orang terpotong aneh, judul tertutup atau menempel di wajah, shot terlalu gelap, tulisan bertabrakan, orang yang sama tampil berurutan. Betulkan di rencana.
4. `afk render` sekali di akhir, 3-6 menit. `afk qc` menolak kedipan lebih dari 3 kali per detik: kurangi `aksen` atau `negatif` yang berdekatan.
