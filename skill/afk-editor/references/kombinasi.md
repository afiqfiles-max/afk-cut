# Menggabungkan gaya dalam satu video

Dua atau tiga gaya, bebas lintas talking head, motion graphic, dan highlight. Video dibagi jadi bagian; tiap bagian memakai satu gaya penuh. Gaya tidak ditumpuk di gambar yang sama. Baca juga panduan tiap gaya yang dipakai.

## Kapan digabung
Bawaannya satu gaya. Usulkan gabungan hanya kalau isinya berubah fungsi, dan sebutkan alasannya ke pengguna:

| Isinya | Susunan yang masuk akal |
|---|---|
| acara dengan angka atau aturan yang perlu dijelaskan | `recap` lalu `infografis` lalu `recap` |
| orang menjelaskan barang yang ada rekamannya | `duduk` atau `studio`, disela `kinetik` atau `majalah` |
| suasana dulu, lalu aksi | `konser` lalu `kinetik` |
| cerita perjalanan dengan penutur | `perjalanan` lalu `podcast` |

Bukan alasan: supaya ramai, atau karena bahannya kurang.

## edl.json
```json
{"jenis": "event", "fps": 25, "ukuran": [1080, 1920], "warna_kunci": "FFC22E",
 "musik": {"berkas": "lagu.mp3", "masuk": 36.9}, "dibuang": [],
 "bagian": [
  {"montase": "recap", "judul": "BOLA\nSEMBILAN", "alasan": "pembuka cepat", "potongan": [...]},
  {"adegan": "infografis", "sambung": "atas", "alasan": "aturannya butuh gambar",
   "potongan": [{"id": 9, "sumber": "kosong", "masuk": 0, "keluar": 7.6, "alasan": "halaman aturan", "suara": "bisu"}]},
  {"montase": "kinetik", "judul": "BOLA\nSEMBILAN", "sambung": "zoom", "alasan": "arah bola diukur", "potongan": [...]}]}
```
- `mulai` di `sisipan` dihitung dari awal bagiannya, bukan dari awal video.
- Di luar `bagian`: `fps`, `ukuran`, `warna_kunci`, `musik`, `teks`, `dibuang`. Di dalamnya: `montase` atau `adegan` atau `gaya_gambar`, `alasan`, `potongan`, `sisipan`, `sambung`, dan isian gaya itu (`judul`, `info`, `bukan_fakta`, `teks_besar`). `jenis` di luar mengikuti BRIEF.md.
- Paling banyak lima bagian. Gaya yang sama boleh kembali di bagian lain. `id` potongan tidak boleh kembar di seluruh video.
- `sumber: "kosong"`: waktu tanpa rekaman dan tanpa suara, hanya untuk gaya motion graphic. Kalau ada voice over, pakai file suaranya seperti biasa.
- Gaya highlight hanya 9:16, jadi gabungannya juga. `grafis` tidak bisa bersama `bagian`.
- Teks di layar motion graphic tanpa suara memakai `tulis: detik`. Hitung detiknya dari ketukan lagu: `const KET = 60 / 126`.

## Yang menyatukan
1. **Satu warna.** Isi `warna_kunci` dari benda yang terlihat di rekaman. Aksen gaya highlight ikut bergeser sendiri, kecuali warnanya putih atau abu-abu; palet halaman diubah sendiri di `index.html` supaya latarnya serumpun dengan rekaman.
2. **Satu lagu** dari awal sampai akhir. Pindah bagian tepat di beat, kecuali ada ucapan di sana. `afk periksa --beat` menggeser potongannya; halaman yang sudah dicek tidak ikut digeser, jadi ubah `keluar`-nya sendiri, samakan `data-duration`, lalu cek lagi.
3. **`sambung`**: `kiri`, `kanan`, `atas`, `bawah`, `zoom`, atau `putar`. Kedua sisinya kabur searah gerak. Tanpa `sambung`: potongan tegas.
4. **Benda yang diteruskan** lebih kuat daripada sapuan saja: akhiri bagian pertama dengan benda di letak, bentuk, dan warna yang sama dengan gambar pertama bagian berikutnya. Contoh: susunan bola di grafis lalu `zoom` ke bola sungguhan yang pecah.

## Langkah
1. Bagi video dulu: tiap bagian 5-12 detik, gaya dan alasannya. Hitung bahannya: rekaman yang sama tidak boleh tampil dua kali di seluruh video, dan slow motion paling banyak dua untuk semuanya.
2. Tulis `edl.json`. Halaman: `afk adegan baru "<folder>" <gaya> --bagian <nomor>`, hasilnya di folder yang dicatat sebagai `halaman` di bagian itu. Memindah urutan bagian: pindahkan objeknya utuh, `halaman` ikut. Menyalin bagian: hapus `halaman` di salinannya. Mengubah panjang potongan: `afk adegan cek` lagi.
3. `afk periksa`, `afk render --draf`, buka drafnya tiap 0,4 detik, lalu 5 frame sebelum dan sesudah tiap pindah bagian.
4. `afk render`, lalu `afk qc`. Merevisi satu bagian tidak menggambar ulang bagian lain, kecuali panjangnya berubah: penghitung waktu di `kinetik`, `perjalanan`, dan `majalah` ikut bergeser.
