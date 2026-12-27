# Event

## Memilih momen
- Cari hal yang hanya terjadi di acara ini: wajah yang bereaksi, orang yang saling melihat, kesalahan kecil yang lucu, detail nama acara di benda.
- Wajah lebih berharga daripada panggung. Tangan dan benda dipakai sebagai jeda di antara wajah.
- Lonjakan suara di skor sering berarti tawa atau sorak. Buka gambarnya sebelum memakainya.
- Momen wajib pengguna harus memuat detik di fotonya. Yang buram atau goyang tetap masuk, paling lama 1,5 detik, dan disebut saat menyerahkan.
- `afk momen` menyebut klip yang tidak masuk lembar. Sampaikan ke pengguna bersama lembarnya.

## Susunan
1. Kilasan 1-2 detik: tiga sampai enam shot terbaik, 0,2-0,4 detik per shot.
2. Nama acara atau tempat sebelum detik 4: spanduk asli lebih baik daripada teks tempelan.
3. Suasana dan persiapan, lalu orang mulai berinteraksi.
4. Satu bagian tenang di tengah: shot 2-3 detik, atau cuplikan ucapan.
5. Puncak: shot terpendek, wajah paling hidup.
6. Penutup: foto bersama, pelukan, atau shot lebar yang ditahan 2-4 detik, lalu `gelap`.

Ikuti waktu acara: siang ke malam, datang ke pulang. Jangan memakai footage yang sama dua kali, dan jangan tiga shot berurutan dari satu klip.

## Musik dan beat
1. `afk musik peta "<folder>" "<lagu>"` (nama file di folder itu, atau path lengkap) memberi BPM, akhir frasa, dan energi tiap 4 beat.
2. Susun dulu menurut cerita. Taruh puncak di energi tertinggi dan bagian tenang di energi rendah.
3. `afk periksa "<folder>" --beat` menggeser sambungan montage ke beat terdekat; sisipan dan grafis ikut. Shot yang lebih pendek dari satu beat boleh jatuh di setengah beat. Panjang video bisa berubah sedikit, jadi buka lagi `edl.json`: cek durasi, dan pastikan tidak ada gerakan yang terpotong atau shot lain yang ikut masuk.
4. Shot bervariasi: 1, 2, 3, dan 4 beat. Rencana dengan panjang seragam ditolak.
5. Lagu lebih pendek dari video: akhiri di akhir frasa. Lagu tidak diulang.

Belum ada lagu: `afk musik cari "<suasana dalam bahasa Inggris>"`, lalu `afk musik ambil "<folder>" <id>`. Pilih yang cocok dengan isi acara, bukan yang paling ceria. Kalau pencarian gagal, pakai suara asli dan katakan saat menyerahkan.

## Ucapan
- Cuplikan ucapan paling banyak seperempat durasi, kecuali acaranya memang pidato.
- Pilih satu kalimat utuh yang bisa berdiri sendiri. `suara` di potongan itu `asli`, sisanya `latar`.
- Gambar orang bicara boleh ditutup `sisipan` setelah wajahnya terlihat minimal satu detik.
- Klip berangin atau tanpa suara hanya dipakai gambarnya.

Cuplikan di bawah tiga kata dianggap bagian montage dan tetap harus di beat.

## Transisi dan gerak
- Di dalam satu bagian: hard cut, sambung gerakan yang searah.
- Di pergantian bagian: `kilat` atau `hitam_putih` satu shot. Jumlahnya dibatasi profil.
- `lambat` paling banyak dua, di puncak emosi, dari klip 50 fps ke atas supaya tidak patah-patah.

## Rasio
Footage mendatar untuk video tegak: atur `fokus` tiap shot ke wajah. Kalau subjeknya terpotong, ganti shot.

Garis hitam tipis di tepi gambar tidak ditangkap QC. Kalau terlihat di lembar, perbesar shot itu sedikit (`dari` dan `ke` 1.03).

Klip pendek bisa berisi dua shot atau ujung yang buram. Lihat tiap klip yang dipakai di `masuk`, tengah, dan `keluar`-nya sebelum render.
