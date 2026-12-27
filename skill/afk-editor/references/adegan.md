# Enam gaya talking head

Satu halaman HTML memuat seluruh video: orangnya, teks, kamera, dan grafis. Karena semuanya satu halaman, teks bisa berdiri di belakang kepala dan tiap gerakan mendapat motion blur.

## Memilih gaya
Usulkan satu ke pengguna dengan alasan dari footage-nya. Semua gaya bisa dipakai untuk semua rekaman; kolom "asalnya" hanya titik awal.

| Gaya | Asalnya | Ciri | Kalau dipakai di rekaman lain |
|---|---|---|---|
| `duduk` | duduk, tangan di depan dada | kata panas berhuruf besar di dada, ruangan digelapkan, benda 3D | baju terang: tambah bayangan, atau pakai `cls: "ink"` |
| `studio` | latar polos | huruf kecil renggang lawan kata sangat besar, satu halaman terang untuk angka | ruangan ramai: `dim` lebih gelap |
| `tutorial` | dinding kosong di atas kepala | teks dan kartu di atas kepala, langkah bernomor | kepala dekat tepi atas: `lower(200)`, atau pindah ke dada |
| `warna` | berjalan ke kamera | kata gemuk warna-warni yang ikut orangnya (`ikut: true`) | orang diam: tetap jalan, teksnya ikut diam |
| `podcast` | dua orang, mikrofon | huruf miring di sepertiga bawah, garis berpendar di belakang kepala, `leak` saat topik ganti | satu orang: buang bagian foto lawan bicara |
| `mewah` | properti, barang mahal | garis emas di atas gaya `dinamis` | bisa juga tanpa `dinamis`; teksnya lalu ditulis dengan `talk` |

Gaya bukan warna. Palet diambil dari isi video: warna merek, barang yang dibahas, atau baju dan ruangannya. Ubah di `:root` dalam `edit/adegan/index.html`; di `gerak.js` hanya `var(--...)`.

## Langkah
1. Potongan sudah beres dan `afk periksa` lolos. Memotong lagi sesudah ini berarti mengecek halamannya lagi.
2. `afk adegan baru "<folder>" <gaya>`. `gerak.js` langsung berisi semua ucapan. Untuk `mewah`, isi dulu `gaya_gambar: "dinamis"` dan `teks_besar` (lihat `dinamis.md`). Bagian yang nanti ditutup halaman penuh jangan ditulis di `teks_besar`, dan pakai `"teks": false`; kalau tidak, bekasnya terlihat saat halaman pergi. Halaman awalnya tanpa teks, karena `teks_besar` sudah menuliskannya.
3. Buka contoh yang disebut di baris pertama `gerak.js`. Itu video jadi yang sudah disetujui pengguna; tiru kepadatannya, bukan isinya.
4. Ubah palet, lalu tulis ulang `gerak.js`: pilih kata inti, ganti 2-4 bagian dengan halaman atau benda yang menjelaskan kalimatnya.
5. `afk adegan cek`, `afk render --draf`, buka `edit/draf.mp4` tiap 0,5 detik, betulkan semua yang terlihat, ulangi. Draf tanpa motion blur dan efek berat, jadi cepat.
6. `afk render` sekali di akhir, lalu `afk qc`.

## Aturan yang dicek mesin
- 25 fps, dan jeda lebih dari 0,25 detik dipotong.
- Tidak ada bidang atau huruf besar yang satu warna; pakai kelas `isi-aksen`, `isi-dua`, `isi-tiga`, `kartu`, `kaca`, atau `fill="url(#g-aksen)"`.
- Paling sedikit satu benda 3D (`box3d`, kelas `timbul`) atau berpendar (kelas `pendar`).
- Teks sama persis dengan ucapan dan muncul paling lambat 0,1 detik sesudahnya. Yang tidak diucapkan memakai opsi `tulis`, atau `data-fakta="bukan: alasan"` kalau dibuat dengan `el`; angka dan nama di dalamnya butuh sumber di `edit/FAKTA.md`.
- Warna hanya dari palet, juga warna bernama seperti `gold`.

## Rekaman mendatar untuk video tegak
Wajah yang diperbesar terlalu jauh tampak blur. Isi `"mundur": 0.85` (0,7 sampai 1) di tiap potongan pembicara: orangnya lebih jauh, tembok di atas menyambung, dan bagian bawah melebur ke gelap. Cocok kalau latarnya polos. Penajaman gambar sudah otomatis, jadi jangan ditambah.

## Fungsi di gerak.js
Waktu dalam detik video jadi. Pakai `said("kata")` dan `done("kata")`, bukan angka, supaya tetap pas kalau potongan berubah. Kata yang diucapkan berulang: `said("kata", 5.2)` mencari sejak detik 5,2; tanpa itu yang diambil adalah yang terdekat sesudah teks terakhir. Ukuran di opsi ditulis untuk sisi pendek 1080 dan menyesuaikan sendiri; piksel di dalam CSS `el` tidak, jadi hitung ulang untuk rasio selain 9:16.

| Fungsi | Guna |
|---|---|
| `camera({ dekat, jauh, dorong, potong: [...], kata: [...] })` | kamera; mendorong di `kata`, pindah lebar-dekat di sambungan dan di `potong` (untuk rekaman panjang tanpa potongan) |
| `talk(tempat, [blok, ...], { y, b })` | blok teks bergantian; tiap blok berisi baris `["h", "kata"]` |
| `text(tempat, baris, { y, a, b, potong, sisi, ikut, cls })` | satu blok dari `a` sampai `b` |
| `page(a, b, "terang", { tembus })` | halaman penuh; juga `gelap`, `aksen`, `dua`, `tiga`. Mengembalikan tempat isinya |
| `box3d(tempat, x, y, w, h, d, { depan })` | balok padat; animasikan `rotationY` |
| `photo(tempat, detik, css, { fokus, besar })` | gambar dari video itu sendiri |
| `inFront(a, b)` | orang menutupi `#back` selama itu; panggil hanya saat perlu, karena tiap frame harus dipotong |
| `dim(0.45, 0.75)` | ruangan lebih gelap dan pucat, orangnya tetap |
| `lower(200, 440)` | gambar turun 200; hanya bagian di atas 440 yang diregangkan, jadi batasnya harus di atas kepala |
| `el`, `show(benda, a, b)`, `move(benda, dari, ke, t, lama)`, `then(benda, ke, t, lama)`, `pop(benda, t)`, `draw(benda, t, lama)` | benda bebas; `draw` menggambar garis bertanda `data-gambar` |
| `leak(t)`, `sound(jenis, t)` | cahaya bocor; bunyi `angin`, `dentum`, `letup`, `ketuk`, `denting` |

Tempat: `#back` di belakang orang, `#near` di depannya dan ikut kamera, `#front` diam di layar, hasil `page` untuk halaman penuh.
Baris: `c` kecil, `m` sedang, `h` kata inti, `q` kuas. Opsi: `size`, `mt`, `dx`, `warna` 1-3, `tulis`, `dari` (mulai mencari sejak detik itu), `lebar` (batas lebar baris), `fakta` (alasan teks itu bukan klaim).
Lainnya: `icon(garisSVG, ukuran)`, dan `tl` untuk gerak GSAP bebas.

## Yang membuatnya bagus
- Tiap halaman menjelaskan kalimatnya: harga digambar di dalam jamnya, daftar tumbuh saat disebut. Ikon umum bukan penjelasan.
- Detik 0 sudah menunjukkan umpan: kata pertama, orang, dan gerakan.
- Pindah gambar tiap 1-3 detik, dengan panjang yang berbeda-beda.
- Kamera cepat lalu mengendap. `kata` paling banyak satu tiap 2-3 detik.
- Benda datang tepat saat namanya terdengar dan pergi sebelum kalimat berikutnya.

## Melihat hasil
Teks menutupi mata atau mulut; huruf tenggelam di baju; tepi rambut kotor; kata keluar layar saat kamera mendorong; benda masih tinggal di gambar berikutnya. Kalau rekamannya sendiri berganti kamera di tengah potongan, pecah potongannya di sana.
