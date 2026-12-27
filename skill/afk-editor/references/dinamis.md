# Gaya dinamis (talking head)

Kata kunci besar di belakang kepala, tiap kata muncul saat diucapkan, kamera cepat yang menyambung antarpotongan. Dipakai untuk properti, tur tempat, produk, dan promosi berenergi. Cerita yang tenang atau berat memakai gaya biasa di `talking-head.md`.

## Menyalakan
```json
{"gaya_gambar": "dinamis", "fps": 25,
 "teks_besar": [
   [["Rumah ini", "biasa"], ["nggak bakal", "kuas"], ["lama", "kunci"]],
   [["empat", "kuas"], ["kamar", "kunci"]]]}
```
Kamera, sambungan, warna dasar, dan subtitle kecil dibuat mesin. Jangan menulis efek `zoom` bergerak, `larut`, atau `kilat`; `afk periksa` menolaknya. `zoom` dengan `dari` sama dengan `ke` tetap boleh untuk mengatur ukuran gambar.

## Menulis `teks_besar`
- Satu tumpukan adalah satu frasa, 2-4 baris. Kata harus persis yang diucapkan, dalam ejaan `Ejaan nama`, dan berurutan.
- Gaya: `kunci` untuk satu kata terpenting di tumpukan, biasanya di baris terakhir; `tegas` untuk kata penting kedua; `biasa` untuk kata sambung; `kuas` untuk kata yang membawa rasa.
- Kata `kunci` juga menentukan saat kamera mendorong. Pilih angka, nama, atau hasil, bukan kata sifat umum.
- Dua kata kunci beruntun ("LAST", lalu "LONG") ditulis sebagai dua tumpukan; yang kedua menggantikan yang pertama.
- Baris dalam satu tumpukan adalah ucapan yang bersambung, tanpa kata yang dilompati di tengahnya.
- Ucapan yang tidak masuk tumpukan tampil sebagai teks kecil, kecuali 1-2 kata yang menempel ke tumpukan. `"teks": false` mematikannya.
- Satu tumpukan tidak boleh melewati sambungan gambar.
- Kalau ruang di atas kepala sempit, teks pindah sendiri ke depan dada. Pilih shot yang kepalanya di bawah sepertiga atas gambar.

## Pembuka
Kalimat terkuat dari bagian belakang boleh dipasang sebagai potongan pertama dengan `"cuplikan": true`. Hanya satu, dan bagian itu tidak dipakai lagi di urutan aslinya.

## B-roll
- Angka dan benda yang disebut: `sisipan` 0,7-1,3 detik, tepat saat katanya terdengar, dengan `hitam_putih` supaya teks merahnya menonjol.
- Montase: potongan `bisu`, satu shot per ketukan lagu, beberapa di antaranya dua ketukan. Panjangnya diatur `{"jenis": "cepat", "kecepatan": 1.6}`; kecepatan = panjang di sumber dibagi panjang di layar, paling besar 3.
- Pilih shot yang kameranya bergerak maju, searah dengan dorongan kamera.

## Warna
Warna kata `kunci` mengikuti isi video: `"warna_kunci": "C2953F"` (tanpa #).
Potongan yang lebih gelap dari tetangganya diberi `warna`, misalnya `{"terang": 0.08, "kontras": 1.16}`. Mesin menambahkan kontras dan vinyet sendiri, jadi jangan menaikkan kontras untuk gaya.

## Memeriksa hasil
Buka lembar hasil, lalu cek: kepala menutup kata, bukan sebaliknya; tepi rambut bersih; teks tidak menutupi mulut; tidak ada kata yang tertinggal di gambar berikutnya. Render pertama mengunduh model pemotong orang (176 MB, sekali saja).
