// 1. A contact sheet with thousands of frames
const nol = said("nol"), t2 = said("padahal") - 0.22;
const a1 = lembar("kertas", 0, nol - 0.2);
tx(a1, "Foto di HP-ku ada", { x: 84, y: 230, size: 112 });
const kontak = kotak(a1, "kontak", 640, 1830, 860, 2300, "", { r: 5 });
const F = ["balita.jpg", "teh1.jpg", "angklung.jpg", "g_food_apple_01.png", "kartini.jpg", "id.jpg", "g_croissant.png", "dapur.jpg", "teh2.jpg", "g_potted_plant_01.png", "potret.jpg", "g_lemon.png"];
for (let i = 0; i < 60; i++) { const f = F[(i * 7 + (i >> 2)) % F.length]; const im = document.createElement("img"); im.src = `assets/foto/${f}`; im.style.cssText = `left:${34 + (i % 4) * 202}px;top:${44 + (i >> 2) * 150}px;width:186px;height:116px;${f.endsWith("png") ? "object-fit:contain;background:linear-gradient(160deg,var(--w2),var(--w3))" : ""}`; kontak.append(im); }
kontak.g.dari(0, { y: 230, r: 9 }, 2.3, HALUS);
const ribu = tx(a1, "11.000", { x: 60, y: 372, size: 250, cls: "tebal m", w: 1000 });
const kartu11 = ribu.firstElementChild; hitung(kartu11, 1200, 11000, 0.15, 1.35);
kartu11.g.jalan.length = 0; Object.assign(kartu11.g.awal, DASAR); kartu11.g.ke(0, { o: 1 }, 0.1);
Object.assign(coret(a1, 591, 1225, 330, 230, "M40 120C30 30 290 0 300 100C310 210 60 230 50 130C46 80 120 40 200 44", 1.55, 0.45, 15).g.awal, { s: 0.86 });
tx(a1, "yang aku cetak.", { x: 90, y: 1590, size: 118, css: "z-index:3" });
const slip = kotak(a1, "", 440, 1660, 840, 200, svg(840, 200, '<path d="M8 22L810 4L832 178L20 196Z" fill="url(#g-terang)"/>'), { r: -1 }); slip.style.zIndex = 2; slip.g.dari(said("yang aku") - 0.25, { x: -1000, r: -8 }, 0.45);
kontak.style.zIndex = 0;

// "nol": an empty page with nothing but four photo corners
const a2 = lembar("kertas", nol - 0.2, t2);
[[300, 640, 0], [780, 640, 90], [780, 1240, 180], [300, 1240, 270]].forEach(([x, y, r]) => kotak(a2, "pojok", x, y, 92, 92, "", { r }));
tx(a2, "nol,", { x: 250, y: 770, w: 580, size: 330, rata: "center", dari: said("nol"), masuk: (g, t) => g.dari(t + 0.1, { o: 0, s: 0.86 }, 0.3) });

// 2. Mother's house, one old album
const t3 = said("fotonya") - 0.3, tBuka = said("dibuka"), tAlbum = said("satu album");
const b1 = lembar("kertas", t2, tAlbum - 0.25, "kiri");
const mth = kotak(b1, "", 700, 1090, 700, 880, svg(720, 900, `<path d="M40 90Q180 10 360 40T690 120Q720 400 660 640T560 880Q330 850 120 870T20 600Q70 330 40 90Z" fill="url(#g-aksen)"/>`), { r: -4 });
taruh(mth, t2 + 0.28, { x: 1200, r: 30 }, 0.55);
taruh(gbr(b1, "ibu.png", 640, 1180, 900), t2 + 0.36, { y: 1500 }, 0.6);
tx(b1, "padahal", { x: 84, y: 250, size: 120 });
tx(b1, "di rumah|ibu,", { x: 84, y: 350, size: 190, cls: "" });
const b2 = lembar("kertas", tAlbum - 0.25, t3, "bawah");
tx(b2, "satu album tua", { x: 84, y: 250, size: 132 });
const album = kotak(b2, "", 560, 1010, 800, 880, "", { css: "perspective:2600px" });
const halaman = (q, isi) => isi.forEach(([f, x, y, w, h, r]) => cetak(q, f, x, y, w, h, { r }));
const kanan = kotak(album, "", 600, 440, 400, 780, "", { css: "background:linear-gradient(90deg,var(--w4),var(--w5) 12%,var(--w6));box-shadow:0 30px 50px var(--w7);border-radius:6px 14px 14px 6px;" });
halaman(kanan, [["teh.jpg", 200, 210, 320, 270, -3], ["masak-foto.jpg", 205, 560, 300, 330, 4]]);
const sampul = kotak(album, "", 600, 440, 412, 800, "", { css: "transform-origin:0 50%;transform-style:preserve-3d;" });
el(sampul, "", "position:absolute;inset:0;backface-visibility:hidden;border-radius:6px 14px 14px 6px;background:linear-gradient(120deg,rgb(255 255 255 / .16),transparent 40%),url(assets/foto/kulit.jpg) 50%/600px;box-shadow:0 30px 50px var(--w7)", '<div style="position:absolute;left:76px;top:210px;width:260px;height:180px;border:5px solid;border-image:linear-gradient(140deg,var(--w8),var(--w9)) 1"></div>');
const dalam = el(sampul, "", "position:absolute;inset:0;backface-visibility:hidden;transform:rotateY(180deg);background:linear-gradient(270deg,var(--w4),var(--w5) 12%,var(--w6));border-radius:14px 6px 6px 14px");
halaman(dalam, [["kartini.jpg", 200, 260, 300, 380, 3], ["id.jpg", 206, 620, 310, 240, -4]]);
Object.assign(album.g.awal, { x: -200, y: 300, r: -9 }); Object.assign(album.g.di, { x: -200, y: 300, r: -9 }); album.g.ke(tAlbum - 0.1, { y: 0, r: 2 }, 0.8);
sampul.g.ke(tBuka - 0.22, { ry: -178 }, 0.85, TUKAR); album.g.ke(tBuka - 0.22, { x: 0, r: -2 }, 0.85, TUKAR); sound("angin", tBuka, 0.7);
tx(b2, "masih dibuka", { x: 84, y: 380, size: 132 });
tx(b2, "tiap lebaran.", { x: 84, y: 1540, w: 912, size: 170, cls: "m", rata: "right" });
coret(b2, 720, 1750, 520, 60, "M10 34Q140 8 260 30T510 22", said("lebaran") + 0.25, 0.35, 11);

// 3. Three bad photographs, each spoiled in its own way
const tM = said("miring"), tK = said("kepotong"), tJ = said("ada jempol"), t4 = said("eh") - 0.26;
const c1 = lembar("kertas", t3, tK - 0.28);
tx(c1, "Fotonya", { x: 84, y: 250, size: 150 });
const p1 = kotak(c1, "", 540, 1010, 720, 860); taruh(p1, t3 + 0.25, { y: -1600, r: -30 }, 0.55);
cetak(p1, "angklung.jpg", 360, 430, 720, 800); const s1 = selotip(p1, 360, 34, -4);
p1.style.transformOrigin = "10% 4%"; p1.g.ke(tM - 0.1, { r: 15 }, 0.55, LENTING); s1.g.ke(tM - 0.1, { r: -40 }, 0.4); sound("dentum", tM, 0.8);
tx(c1, "miring,", { x: 440, y: 1540, w: 540, size: 190, cls: "m", rata: "right", awal: { r: 8 } });
const c2 = lembar("kertas", tK - 0.28, tJ - 0.26, "bawah");
tx(c2, "kepotong,", { x: 84, y: 1480, size: 230, cls: "m" });
const garis = 700;
[0, 1].forEach((i) => { const q = kotak(c2, "", 540, 830, 760, 1000, "", { css: `clip-path:${i ? "polygon(0 33%,100% 27%,100% 110%,0 110%)" : "polygon(0 -10%,100% -10%,100% 27%,0 33%)"};` }); cetak(q, "potret.jpg", 380, 500, 720, 940, { fokus: "50% 20%" }); if (!i) { q.g.ke(tK + 0.2, { x: 150, y: -90, r: 13 }, 0.7, HALUS); } else q.g.ke(tK + 0.2, { y: 40, r: -2 }, 0.7); });
const jalur = kotak(c2, "", 540, 632, 900, 90, svg(900, 90, '<path data-gambar d="M0 70L900 16" fill="none" stroke="url(#g-aksen)" stroke-width="7"/>')); draw(jalur, tK - 0.05, 0.26); jalur.g.ke(tK + 0.3, { o: 0 }, 0.2); sound("letup", tK + 0.18, 1);
const c3 = lembar("kertas", tJ - 0.26, t4, "kiri");
taruh(cetak(c3, "balita.jpg", 540, 1090, 800, 920, { r: -3 }), tJ - 0.02, { y: 1500, r: 16 }, 0.5);
tx(c3, "ada jempol", { x: 84, y: 220, size: 130 });
const jempol = kotak(c3, "", 880, 1560, 760, 1300, svg(620, 1060, `<defs><radialGradient id="jp" cx=".42" cy=".3" r=".8"><stop offset="0" stop-color="var(--w10)"/><stop offset=".5" stop-color="var(--w11)"/><stop offset="1" stop-color="var(--w12)"/></radialGradient></defs><path d="M120 900Q60 420 150 200Q220 40 330 50Q470 70 500 300Q520 600 600 1060H90Z" fill="url(#jp)"/><ellipse cx="318" cy="230" rx="120" ry="150" fill="var(--w13)"/><path d="M190 470Q320 520 460 460M180 520Q320 575 470 510" fill="none" stroke="var(--w14)" stroke-width="16"/>`), { r: -27, b: 24 });
show(jempol, said("nutup") - 0.22, END); jempol.g.dari(said("nutup") - 0.2, { x: 900, y: 800, r: 10 }, 0.6); sound("dentum", said("nutup") + 0.1, 0.7);
tx(c3, "nutup lensa.", { x: 84, y: 350, size: 190, cls: "m" });

// 4. Everyone stops eating and starts talking
const tB = said("berhenti"), tC = said("terus cerita"), t5 = said("kalau") - 0.28;
const d1 = lembar("merah", t4, t5);
tx(d1, "Eh,", { x: 84, y: 210, size: 270, cls: "p" });
tx(d1, "justru itu yang bikin|semua orang", { x: 84, y: 470, size: 112, cls: "p" });
const pj = kotak(d1, "", 540, 1110, 1240, 580, "", { r: -3, css: "filter:drop-shadow(0 26px 30px var(--w15));" });
const gb = el(pj, "", `position:absolute;inset:0;clip-path:polygon(${[...Array(24)].map((_, i) => `${(i / 23) * 100}% ${acak(i) * 5}%`).join()},${[...Array(24)].map((_, i) => `${100 - (i / 23) * 100}% ${95 + acak(i + 40) * 5}%`).join()});background:linear-gradient(var(--w16),var(--w17))`);
el(gb, "", "position:absolute;left:0;right:0;top:26px;bottom:26px;background:url(assets/foto/teh.jpg) 50% 40%/cover");
pj.g.dari(t4 + 0.24, { x: 1300, r: 6 }, 0.6);
const alat = [["sendok.png", 300, 1500, 180, -80], ["mangkuk.png", 830, 1450, 400, 6]].map(([f, x, y, w, r], i) => taruh(gbr(d1, f, x, y, w, { r, css: "transform-origin:50% 0" }), said("semua orang") + i * 0.08, { y: 900 * (i === 2 ? -1 : 1), r: 60 }, 0.5));
alat.forEach((q, i) => q.g.ke(said("semua orang") + 0.3, { r: q.g.di.r + (i % 2 ? 14 : -14), y: -26 }, tB - said("semua orang") - 0.25, (p) => Math.sin(p * Math.PI * 1.5) * 0.5 + p * 0.5));
tx(d1, "berhenti makan,", { x: 84, y: 1610, size: 146, cls: "p", b: tC - 0.05 });
sound("dentum", tB, 1);
tx(d1, "terus cerita.", { x: 84, y: 1600, size: 180, cls: "p" });
[[210, 850, 280, 1], [850, 830, 320, -1], [530, 800, 230, 1]].forEach(([x, y, w, k], i) => { const q = kotak(d1, "", x, y, w, w * 0.56, svg(300, 168, `<path d="M20 8L286 0L296 118L${k > 0 ? "90 126L52 166L56 128" : "236 122L252 164L200 124"}L8 128Z" fill="url(#g-terang)"/><path data-gambar d="M44 46Q90 34 140 46T250 42M44 82Q100 70 190 82" fill="none" stroke="url(#g-gelap)" stroke-width="9" stroke-linecap="round"/>`, "width:100%;height:100%"), { r: k * -4 }); taruh(q, tC + i * 0.13 - 0.08, { s: 0, r: 40 * k }, 0.4); draw(q, tC + i * 0.13 + 0.08, 0.35); });

// 5. One empty print
const e1 = lembar("kertas", t5, END, "bawah");
tx(e1, "Kalau cuma boleh", { x: 84, y: 220, size: 122 });
tx(e1, "cetak satu,", { x: 84, y: 336, size: 214, cls: "m" });
const ks = kotak(e1, "cetak", 540, 1010, 560, 690, '<div style="width:100%;height:100%;background:linear-gradient(150deg,var(--w18),var(--w19))"></div>', { r: -3 }); taruh(ks, t5 + 0.35, { y: 1400, r: 20 }, 0.6);
const tP = said("kamu pilih"), P = ["balita.jpg", "teh2.jpg", "kartini.jpg", "angklung.jpg", "potret.jpg", "id.jpg"];
// Candidates are tried in the empty print one after another.
P.forEach((f, i) => { const q = kotak(ks, "", 280, 323, 520, 606, `<div style="width:100%;height:100%;background:url(assets/foto/${f}) 50% 35%/cover"></div>`); show(q, tP + i * 0.17, i < 5 ? tP + (i + 1) * 0.17 : tP + 6 * 0.17); sound("ketuk", tP + i * 0.17, 0.7); });
// The candidates stay fanned out behind the empty print.
[["balita.jpg", 190, 860, -13], ["kartini.jpg", 890, 850, 11], ["angklung.jpg", 180, 1230, 9], ["potret.jpg", 900, 1220, -10]].forEach(([f, x, y, r], i) => { const q = cetak(e1, f, x, y, 380, 450, { r }); ks.before(q); q.g.dari(tP + 0.95 + i * 0.05, { x: 540 - x, y: 1010 - y, r: 0, o: 0 }, 0.5); sound("ketuk", tP + 1 + i * 0.05, 0.6); });
tx(e1, "kamu pilih foto", { x: 84, y: 1440, w: 912, size: 112, rata: "right" });
tx(e1, "yang mana?", { x: 84, y: 1560, w: 912, size: 185, cls: "m", rata: "right" });
