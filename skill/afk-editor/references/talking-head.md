# Talking head

Tanyakan di QnA gayanya: `duduk`, `studio`, `tutorial`, `warna`, `podcast`, `mewah` (`adegan.md`), `dinamis` (`dinamis.md`), atau biasa (tenang, subtitle kecil). Rekomendasikan satu dari footage-nya. Selain gaya biasa, bagian Zoom dan Menutupi sambungan di bawah tidak dipakai.

## Dari draf ke rencana
`afk periksa --draf` membuang jeda, "eee", dan pengulangan; take terakhir yang utuh yang dipakai. Sisanya pekerjaanmu:

1. Baca transkripnya sebagai satu naskah. Tandai kalimat yang memuat inti, dan bagian yang melantur.
2. Bagian melantur: hapus potongannya, tambahkan ke `dibuang` dengan `ucapan` dan `alasan`. Kalau hasilnya jadi kurang jelas tanpa bagian itu, simpan.
3. "Kayak", "gitu", "anu" tidak dibuang otomatis. Buang hanya bila kalimatnya tetap sama artinya; "rasanya kayak pulang ke rumah" tetap utuh.
4. Bandingkan pilihan take di `dibuang`. Kalau take yang lebih awal lebih hidup di gambar dan kalimatnya utuh, tukar.
5. Urutan kalimat tidak diubah.

Rekaman yang sudah bersih cukup sedikit potongan. Jangan menambah efek supaya terlihat dikerjakan.

## Pembuka
- Mulai di kalimat yang berisi masalah, klaim, atau hasil. Salam dan perkenalan dibuang kalau tidak dibutuhkan; nama bisa jadi grafis.
- Teks tampil sebelum 0,5 detik. Subtitle bawaan sudah melakukannya bila potongan pertama mulai tepat di ucapan.

## Jeda
- Diam dan helaan napas lebih dari 0,25 detik wajib dipotong; `afk periksa` menolaknya. Jeda yang memang maknanya diberi `"jeda_sengaja": "alasan"` di potongannya.
- Ujung potongan jangan mepet kata. Kalau `afk periksa` menolak, geser ke tengah hening.

## Menutupi sambungan
Potongan yang wajahnya melompat dibereskan dengan salah satu ini, dari yang paling baik:
1. `sisipan` yang menunjukkan benda, angka, atau kejadian yang sedang disebut.
2. Ganti ukuran gambar: `zoom` dengan `dari` dan `ke` sama, misalnya 1.12, bergantian dengan ukuran penuh. Arahkan `fokus` ke mata. Ini tidak dihitung sebagai zoom.
3. Biarkan. Hard cut di akhir kalimat terbaca sebagai gaya.

## Zoom
- Dorongan pelan (`dari` 1.0, `ke` 1.06, `durasi` sepanjang potongan) di kalimat yang menguat.
- Zoom cepat (`ke` 1.15, `durasi` 0.3) hanya di pembuka atau satu kata kunci.
- Jumlahnya dibatasi profil. Dua zoom berurutan hampir selalu terasa berlebihan.

## B-roll dan grafis
- Muncul tepat saat bendanya disebut, 1-2 detik, lalu kembali ke wajah. Cek waktunya di `edit/transkrip`.
- Yang pertama sebaiknya sebelum detik 5.
- Tidak ada B-roll yang cocok: lebih baik wajah daripada gambar umum. Jangan mengulang potongan wajah yang sama sebagai penutup; bibirnya tidak akan cocok dan gerak berulangnya terlihat.
- Angka atau daftar yang penting bisa jadi grafis; lihat `motion.md` hanya kalau memang dibuat.

## Penutup
Berhenti di kalimat terkuat atau ajakan yang benar-benar diucapkan. Sisakan 0,3-0,5 detik wajah setelah kata terakhir.

## Beberapa kamera atau klip
Warna antar-klip disamakan otomatis terhadap klip yang paling banyak dipakai. Kalau di lembar gambar masih beda, tambahkan `warna` di potongannya.
