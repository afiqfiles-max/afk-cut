# Enam gaya motion graphic dari voice over

Pengguna mengirim rekaman suara, kamu membuat semua gambarnya. Satu halaman HTML memuat seluruh video 9:16, dan kata muncul tepat saat diucapkan. Belum ada rekamannya, baru naskah: minta ia merekamnya dulu, karena semua waktu diambil dari suaranya. Video tanpa suara: `motion.md`.

## Memilih gaya
Usulkan satu dengan alasan dari isi naskahnya. Semua gaya bisa untuk semua topik.

| Gaya | Cocok untuk | Tata letak | Cara pindah adegan |
|---|---|---|---|
| `kolase` | cerita, kenangan, budaya | foto cetak dan guntingan di atas kertas, banyak ruang kosong | lembar baru ditarik menutup yang lama, tepinya sobek |
| `gelap` | misteri, sejarah, fakta aneh | satu benda tersorot di gelap, kata kecil berjauhan | lampunya padam, lalu menyala di benda lain |
| `aplikasi` | aplikasi, layanan, cara pakai | satu bentuk hidup sepanjang video, teks di tengah atas | bentuk itu memanjang, melipat, jadi layar berikutnya |
| `huruf` | opini, adu angka, cerita keras | kata memenuhi layar, benda nyata menghantamnya | layar diperas seperti kain, atau benda dilempar ke lensa |
| `brand` | produk, profil usaha | lembar putih bergaris, foto di dalam jendela | potong tegas; jendela foto membesar jadi poster |
| `infografis` | data, penjelasan, edukasi | satu papan tetap: judul, panel, keterangan | hanya isi papan yang dilempar ke atas |

**Gaya bukan warna.** Kalau semua warna dibuang, tiap gaya harus tetap dikenali dari tata letak, bentuk teks, dan cara pindahnya. Warna, huruf, dan isi boleh diganti; kolom ketiga dan keempat tidak. Jangan meminjam cara pindah gaya lain.

## Langkah
1. `afk narasi "<folder>"`; beberapa file suara: `--berkas <nama>`; nama dan istilah: `--istilah`. Baca transkripnya. Kata yang salah dengar ditulis `salah=benar` di `Ejaan nama` pada BRIEF.md.
2. Isi BRIEF.md, lalu `afk periksa "<folder>" --draf`. Jeda dan napas terpotong sendiri. Durasi di BRIEF ditulis sebagai rentang yang memuat hasilnya.
3. `afk adegan baru "<folder>" <gaya>`. `gerak.js` langsung berisi semua ucapan dalam bentuk paling sederhana. Itu titik awal, bukan hasil: `cek` masih menolaknya karena belum ada benda 3D atau berpendar, dan angka detiknya harus diganti `said(...)`.
4. Baca contoh di baris pertama `gerak.js` dan `edit/adegan/assets/gaya.js`. Tiru kepadatan dan geraknya, bukan isi atau urutan adegannya.
5. Tulis daftar adegan: tiap kalimat digambarkan benda apa, dan benda itu berbuat apa. Siapkan gambarnya (lihat Aset).
6. Ubah palet di `:root` dalam `index.html`, lalu tulis ulang `gerak.js`.
7. `afk adegan cek`, `afk render --draf`, buka `edit/draf.mp4` tiap 0,5 detik, betulkan semua yang terlihat, ulangi.
8. `afk render` sekali di akhir, lalu `afk qc`. Pengkritik paling banyak dua putaran.

## Fungsi di gerak.js
Waktu dalam detik video jadi. Pakai `said("dua kata")` dan `done("kata")`. Kata yang berulang: tulis frasanya, atau `said("kata", said("frasa sebelumnya"))`. Jangan menulis detik sebagai angka: begitu potongan berubah, semuanya meleset.

| Fungsi | Guna |
|---|---|
| `tx(tempat, "kata\|baris dua", { x, y, w, size, rata, cls, a, b })` | teks yang diucapkan, satu per satu tepat waktunya |
| `tx(..., { tulis: detik })` | teks yang tidak diucapkan; nama dan angkanya butuh sumber di FAKTA.md |
| `kotak(tempat, kelas, x, y, w, h, html, { css })` | benda, dari titik tengahnya |
| `gbr(tempat, "file.png", x, y, lebar)` | gambar dari `assets/foto/` |
| `layar(kelas, a, b)` | satu lapis penuh; `.k` adalah kameranya |
| `benda.g.dari(t, dari, lama, ease)` | datang dari keadaan itu |
| `benda.g.ke(t, ke, lama, ease)` | bergerak ke keadaan itu; boleh tumpang tindih dengan gerakan lain |
| `hitung(elemen, dari, ke, t, lama)` | angka berjalan |
| `show`, `draw`, `sound` | sama dengan di `adegan.md` |

- Yang bisa digerakkan: `x y r s sx sy kx rx ry o` (opasitas), `b` (buram), `cl cr ct cb` (terpotong dari sisi, persen), `w h br kiri atas`, dan variabel `--nama`.
- Ease: `HALUS`, `TUKAR`, `LARI`, `RATA`, `LENTING`, `kurva(x1, y1, x2, y2)`.
- Tempat: `#pentas` untuk adegan, `#front` untuk teks yang diam di depan semuanya, atau hasil `layar`.

| Gaya | Fungsinya sendiri, dari `assets/gaya.js` |
|---|---|
| `kolase` | `lembar`, `cetak`, `selotip`, `taruh`, `coret` |
| `gelap` | `malam`, `kt`, `inti`, `debu`, kelas `sinar` |
| `aplikasi` | `latar`, `bentuk(...).jadi().isi()`, `tulis`, `ketik`, `jari` |
| `huruf` | `dunia4`, `H`, `banting`, `hantam`, `goncang`, `peras`, `mekar`, `lempar`, `runtuh`, `alas` |
| `brand` | `KOP`, `hal`, `jen`, `penuh`, `kataBelah` |
| `infografis` | `papan`, `isi`, `ikon`, `kepala`, `kaki`, gambar di `IK` |

## Aset
- `afk aset cari "<folder>" "kata bahasa Inggris"`, lihat lembarnya, lalu `afk aset ambil "<folder>" <nomor>`. Boleh tanpa bertanya, untuk semua jenis video.
- Dilarang walau gratis: orang terkenal, tokoh film, dan logo merek. Mesin hanya menolak yang ditandai pengunggahnya, jadi lihat sendiri gambarnya. Foto suatu tempat harus benar dari tempat itu.
- Potong latar atau pangkas seperlunya, lalu taruh di `edit/adegan/assets/foto/`. File yang namanya berubah, dan foto dari pengguna, dicatat di `edit/KREDIT.md`: `- botol.png: dari Old-bottle-123.jpg`. `afk serah` menolak foto tanpa catatan.
- Tanpa foto yang cocok, gambar bendanya dengan CSS atau SVG. Kotak kosong dan ikon umum bukan penjelasan.

## Yang dicek mesin
- Teks diam keluar layar atau menimpa teks lain. Yang disengaja: `data-boleh-tumpang="alasan"`, atau opsi `boleh` di `H`.
- Kata yang terlambat atau tidak diucapkan, dan nama atau angka tanpa sumber. Contoh isi (daftar nama di layar aplikasi, skala penggaris): `data-fakta="bukan: contoh data"`.
- Bidang satu warna; warna yang ditulis langsung di `gerak.js`; tidak ada satu pun benda 3D atau berpendar (di `kolase` pendarnya dimatikan, jadi pakai bayangan). Foto benda padat: `data-timbul="alasan"`.
- `afk qc`: benda yang muncul satu frame saja. Yang tidak terlihat mesin, jadi cari sendiri: kedipan di tengah gerakan cepat, yang lebih kecil dari 1,5 persen gambar, dan yang dua frame.
- `afk qc`: gambar yang diam total 0,5 detik, terutama adegan terakhir. Beri satu gerakan pelan sampai `END`.

## Cacat yang pernah terjadi
- Kotak berkedip satu frame: `mask`, `filter`, dan latar besar dipasang di elemen yang sama. Olah gambarnya dulu jadi file, lalu masking di pembungkusnya.
- Tepi hitam saat layar diperas atau dilempar: kertas adegan berikutnya harus sudah ada di bawahnya (`alas`).
- Benda terlihat sebelum waktunya: beri `show(benda, a, b)`, bukan hanya opasitas 0.
- Tombol aplikasi menutup bagian bawah layar. Kata terpenting jangan di bawah y 1500.

## Yang membuatnya bagus
- Detik 0 sudah menunjukkan umpan: kata pertama, benda, dan gerakan.
- Satu gagasan per adegan. Bendanya berbuat sesuatu yang diceritakan kalimatnya: buku kas ketumpahan kopi, kata "bangkrut" runtuh.
- Gerakan cepat lalu mengendap; saat diam, tetap ada yang bergeser pelan.
- Panjang adegan berbeda-beda. Bunyi hanya untuk peristiwa yang terlihat.
