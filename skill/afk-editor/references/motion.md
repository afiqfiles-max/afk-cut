# Motion graphic

Untuk grafis di atas footage dan video tanpa suara. Video dari voice over: `panggung.md`.

Grafis dibuat sebagai halaman HTML dengan satu timeline GSAP, lalu dirender HyperFrames.

## Langkah
1. `afk grafis baru "<folder>" <nama> --durasi 4` untuk grafis tembus pandang di atas footage. Tambah `--utuh` untuk layar penuh.
2. Ubah `edit/grafis/<nama>/index.html`. Semua adegan di file itu. Gambar dan font di `assets/`.
3. Buat `edit/FAKTA.md` dan tulis tiap nama, jabatan, angka, dan tanggal di sana: `- Budi Santoso: slide pembuka A001 0:03`. Tanpa sumber, render berhenti.
4. `afk grafis cek "<folder>"`, lalu `afk grafis render "<folder>"`.
5. Pakai di `edl.json`. Tembus pandang: `grafis`. Layar penuh: `potongan` atau `sisipan` dengan `sumber` `edit/grafis/<nama>.mp4`.

Video tanpa footage: lewati `afk baca`. `afk grafis baru --utuh` membuat `edit/BRIEF.md` kosong dan meminta diisi; sesudah itu satu grafis sepanjang video dan satu `potongan` cukup. Kalau memang senyap, tulis `- Musik: tanpa musik`.

## Aturan halaman
- Elemen berwaktu punya `class="clip"`, `data-start`, `data-duration`. Yang dianimasikan anaknya, bukan `.clip`-nya.
- Animasikan `x`, `y`, `scale`, `rotation`, `opacity`, `filter`. Posisi awal ditulis di `fromTo`, bukan di CSS `transform`.
- `data-motion-blur="on"` di elemen akar tidak boleh dihapus: tiap gerakan harus punya motion blur.
- Tidak ada bidang atau huruf besar yang satu warna; beri gradasi atau tekstur. Paling sedikit satu benda 3D atau berpendar per video.
- Tanpa `Date.now()`, `Math.random()`, timer, atau unduhan. Gambar pada satu detik harus selalu sama.
- Satu `#aman` membungkus semua adegan `.clip`; latar yang boleh sampai tepi di luarnya. Tumpang yang disengaja: `data-boleh-tumpang="alasan"`.
- Nama dan jabatan diberi `data-fakta`. Tandai hanya bagian faktanya, di elemen sendiri. Teks berhuruf besar yang bukan fakta: `data-fakta="bukan: judul"`.
- Jangan menulis teks lewat `::before` atau canvas; auditnya tidak bisa membacanya. Semua gambar, font, dan CSS terpisah ada di `assets/`.

## Komposisi
- Satu gagasan per adegan, paling banyak 6 kata, satu objek utama, ruang kosong lebar.
- Dua ukuran huruf yang jauh beda: kata sambung kecil, kata inti besar. Paling banyak dua keluarga huruf.
- Satu warna aksen dan netral, dari brand, profil, atau footage-nya.
- Objek menjelaskan kalimatnya. Kalau objeknya bisa ditukar dengan ikon apa pun, cari yang lain.

## Gerak
- Masuk 0,3-0,5 detik, `power4.out`: cepat di awal, mengendap di akhir. Kata muncul satu per satu, jarak 0,08-0,12 detik.
- Setelah mendarat, elemen tetap hidup: geser 20-30 px sepanjang adegan dengan `ease: "none"`.
- Pindah adegan lewat benda yang diteruskan: lingkaran jadi matahari, kartu jadi layar. Hard cut hanya di pergantian gagasan.
- Keluar lebih cepat dari masuk, sekitar 0,2-0,3 detik.
- Teks ditahan minimal 1 detik ditambah 0,3 detik per kata.

## Nama pembicara
Muncul saat ia mulai bicara, bertahan 3-4 detik, di sepertiga bawah dalam zona aman, tidak menimpa subtitle atau wajah. Wajah tidak dicek mesin: kalau posisinya rendah, pindahkan nama ke atas atau ke sisi kosong. Garis atau warna aksen cukup satu.

## Cek dengan mata
Setelah render, buka frame di awal, di tiap pergantian adegan, dan di akhir. Audit mesin tidak menilai apakah bentuknya bagus atau menyentuh teks.
