"""Entry point: one subcommand per module, imported only when used."""

import argparse
import importlib
import sys

from . import edl
from .alat import Gagal


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="afk", description="Editor video lewat Claude Code")
    commands = parser.add_subparsers(dest="command", required=True)
    cek = commands.add_parser("cek", help="cek kebutuhan laptop")
    cek.add_argument("--ukur", action="store_true", help="ukur dan pilih model transkripsi")
    cek.add_argument("--contoh", help="rekaman bicara minimal 60 detik")
    pasang = commands.add_parser("pasang", help="pasang skill ke Claude Code")
    pasang.add_argument("--tujuan", help="folder skill lain")
    baca = commands.add_parser("baca", help="baca footage")
    baca.add_argument("folder")
    baca.add_argument("--bahasa", default="id", help="kode bahasa ucapan")
    baca.add_argument("--istilah", help="nama dan istilah yang sering salah dengar")
    baca.add_argument("--tanpa-transkrip", action="store_true")
    baca.add_argument(
        "--putar",
        nargs="+",
        action="append",
        default=[],
        metavar=("ARAH", "KLIP"),
        help="tegakkan klip yang tersimpan rebah: kanan, kiri, balik, atau tidak, lalu nama klip",
    )
    narasi = commands.add_parser("narasi", help="baca rekaman suara untuk motion graphic")
    narasi.add_argument("folder")
    narasi.add_argument("--berkas", help="nama file suara, bila ada beberapa")
    narasi.add_argument("--bahasa", default="id", help="kode bahasa ucapan")
    narasi.add_argument("--istilah", help="nama dan istilah yang sering salah dengar")
    gaya = commands.add_parser("gaya", help="profil gaya").add_subparsers(
        dest="aksi", required=True
    )
    buat = gaya.add_parser("buat", help="ukur video contoh menjadi profil")
    buat.add_argument("nama")
    buat.add_argument("video", nargs="+")
    gabung = gaya.add_parser("gabung", help="profil ditimpa referensi proyek")
    gabung.add_argument("folder")
    gabung.add_argument("nama", help="nama profil, atau - bila belum ada")
    gabung.add_argument("--referensi", nargs="+", default=[])
    koreksi = gaya.add_parser("koreksi", help="catat koreksi pengguna; yang berulang jadi aturan")
    koreksi.add_argument("folder")
    koreksi.add_argument("topik", help="kata kunci pendek yang sama tiap kali, misalnya jeda")
    koreksi.add_argument("teks", help="aturannya dalam satu kalimat")
    koreksi.add_argument("--profil")
    tampil = gaya.add_parser("tampil", help="bacakan isi profil")
    tampil.add_argument("nama")
    periksa = commands.add_parser("periksa", help="tolak rencana yang melanggar aturan")
    periksa.add_argument("folder")
    periksa.add_argument("--draf", action="store_true", help="susun draf talking head dulu")
    periksa.add_argument("--timpa", action="store_true", help="ganti edl.json yang sudah ada")
    periksa.add_argument("--beat", action="store_true", help="geser potongan montage ke beat")
    momen = commands.add_parser("momen", help="lembar foto bernomor")
    momen.add_argument("folder")
    momen.add_argument("--timpa", action="store_true", help="buat ulang walau sudah ditandai")
    musik = commands.add_parser("musik", help="peta beat dan musik bebas pakai").add_subparsers(
        dest="aksi", required=True
    )
    peta = musik.add_parser("peta", help="cari beat dan frasa sebuah lagu")
    peta.add_argument("folder")
    peta.add_argument("lagu")
    musik.add_parser("cari", help="cari di Openverse").add_argument("kata")
    ambil = musik.add_parser("ambil", help="unduh satu lagu dan catat kreditnya")
    ambil.add_argument("folder")
    ambil.add_argument("id")
    aset = commands.add_parser("aset", help="foto dan tekstur bebas pakai").add_subparsers(
        dest="aksi", required=True
    )
    cari = aset.add_parser("cari", help="cari di Wikimedia Commons, hasilnya jadi lembar gambar")
    cari.add_argument("folder")
    cari.add_argument("kata")
    unduh = aset.add_parser("ambil", help="unduh satu gambar dan catat kreditnya")
    unduh.add_argument("folder")
    unduh.add_argument("id", help="nomor dari hasil cari")
    grafis = commands.add_parser("grafis", help="motion graphic dari HTML").add_subparsers(
        dest="aksi", required=True
    )
    baru = grafis.add_parser("baru", help="buat kerangka grafis")
    baru.add_argument("folder")
    baru.add_argument("nama")
    baru.add_argument("--durasi", type=float, default=4.0)
    baru.add_argument("--utuh", action="store_true", help="layar penuh, bukan di atas footage")
    grafis.add_parser("cek", help="audit tata letak dan fakta").add_argument("folder")
    grafis.add_parser("render", help="render semua grafis").add_argument("folder")
    adegan = commands.add_parser("adegan", help="halaman gaya gambar").add_subparsers(
        dest="aksi", required=True
    )
    halaman = adegan.add_parser("baru", help="buat halaman dari ucapan yang dipakai")
    halaman.add_argument("folder")
    halaman.add_argument("gaya", choices=edl.PAGES)
    halaman.add_argument("--timpa", action="store_true", help="ganti halaman yang sudah ada")
    halaman.add_argument("--bagian", type=int, help="nomor bagian, untuk video gabungan")
    adegan.add_parser("cek", help="audit tata letak, warna, dan ucapan").add_argument("folder")
    versi = commands.add_parser("versi", help="versi yang pernah diserahkan")
    versi.add_argument("folder")
    versi.add_argument("--balik", help="nomor versi yang dipakai lagi")
    render = commands.add_parser("render", help="jadikan rencana sebuah MP4")
    render.add_argument("folder")
    render.add_argument("--draf", action="store_true", help="cepat dan kecil, tanpa efek berat")
    for name, purpose in (
        ("qc", "ukur hasil render"),
        ("serah", "serahkan video yang lolos QC"),
    ):
        commands.add_parser(name, help=purpose).add_argument("folder")
    return parser


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    args = build_parser().parse_args(argv)
    try:
        return importlib.import_module(f".{args.command}", __package__).main(args)
    except Gagal as error:
        print(error, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
