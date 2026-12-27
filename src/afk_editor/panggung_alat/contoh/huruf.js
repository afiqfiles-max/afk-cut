const t2 = said("tahun 70-an") - 0.1, tB = said("air botolannya") - 0.02, t4 = said("orang") - 0.1, tR = said("tinggal"), t5 = said("lima") - 0.1, tBk = said("hampir") - 0.08, t6 = said("tirto") + 0.04, t7 = said("sekarang") - 0.1, tN = said("nyebutnya") - 0.08, tAq = said("aqua"), t8 = said("kadang") + 0.08, tC = said("cuma") - 0.08;

alas("merahb", tB); alas("krem", t4); alas("krem", t6); alas("krem", t8);

// 1. AIR PUTIH: the whole frame, a bottle dropped on it
const a = dunia4("merahb", 0, t2), A1 = H(a, "AIR", 40, 250, 1000, 610, 0), A2 = H(a, "PUTIH", 40, 890, 1000, 610, 0);
tx(a, "Dia jual", { x: 60, y: 130, size: 92 });
hantam([A1, A2], 0.36, 1.2);
const btl = banting(a, "botol.png", 600, 860, 420, 0.36, { r: 14, tinggi: 1.15 }); goncang(a, 0.36);
hantam([A1, A2], said("lebih"), 0.8);
btl.g.ke(said("lebih") - 0.1, { r: 17, x: 280, y: -10 }, 0.5, LENTING); btl.bayang.g.ke(said("lebih") - 0.1, { x: 280 }, 0.5, LENTING);
tx(a, "lebih mahal|dari bensin.", { x: 330, y: 1580, w: 700, size: 104, rata: "right", css: "z-index:4" });
lempar(btl, t2);

// 2. 46 against 75
const b = dunia4("krem", t2, tB); b.g.dari(t2, { s: 1.5, b: 8 }, 0.32);
const N46 = H(b, "46", 40, 420, 1000, 1080, said("46"));
const th = H(b, "TAHUN", 40, 300, 1000, 480, t2 + 0.1, { jeda: 0.03 }), th7 = H(b, "70-AN", 40, 800, 1000, 860, said("70-an"), { jeda: 0.04 }); hantam([th, th7], said("bensin", t2) + 0.02, 1); runtuh([th, th7], said("46") - 0.22);
tx(b, "bensin", { x: 60, y: 160, size: 130 });
const jrk = banting(b, "jeriken.png", 560, 1010, 620, said("bensin", t2) + 0.02, { r: -10, tinggi: 0.6 }); goncang(b, said("bensin", t2) + 0.02);
jrk.g.ke(said("46") - 0.06, { x: 0, y: 330, r: -4 }, 0.36, LENTING); hantam([N46], said("rupiah"), 0.6);
tx(b, "rupiah seliter.", { x: 300, y: 1690, w: 730, size: 104, rata: "right" });
b.g.ke(tB - 0.22, { y: -2000, sy: 1.12 }, 0.26, LARI); sound("angin", tB - 0.1, 1);
const c = dunia4("merahb", tB - 0.02, t4); c.g.dari(tB - 0.02, { y: 1900, sy: 1.1 }, 0.3);
const N75 = H(c, "75", 40, 380, 1000, 880, said("75")); tx(c, "Air botolannya", { x: 60, y: 200, size: 116, dari: tB, cls: "dulu" });
const btl2 = banting(c, "botol.png", 540, 1010, 600, said("botolannya") + 0.1, { css: "transform-origin:50% 0", r: -13, tinggi: 1.15 }); goncang(c, said("botolannya") + 0.1, 22); btl2.g.ke(said("75") - 0.1, { r: -84, y: 555, s: 0.64 }, 0.42, LENTING); btl2.bayang.g.ke(said("75") - 0.1, { o: 0 }, 0.12);
peras(c, t4);

// 3. HERAN: question of a whole country, answered by a kettle
const d = dunia4("krem", t4, t5); mekar(d, t4);
const HE = H(d, "HERAN", 40, 320, 1000, 590, said("heran"), { jeda: 0.05 }); const RE = H(d, "REBUS", 40, 1160, 1000, 620, said("rebus") - 0.02);
tx(d, "Orang", { x: 60, y: 190, size: 116 });
tx(d, "ngapain beli air,", { x: 60, y: 1060, size: 106, b: tR - 0.08 });
const kt4 = banting(d, "ketel.png", 770, 940, 560, tR + 0.06, { r: 6, tinggi: 0.5 }); hantam([HE], tR + 0.06, 1); goncang(d, tR + 0.06);
tx(d, "tinggal", { x: 60, y: 1005, size: 112, cls: "" });
lempar(kt4, t5);

// 4. LIMA TAHUN, then the wall of letters falls over
const e = dunia4("merahb", t5, t6); e.g.dari(t5, { s: 1.5, b: 8 }, 0.32);
const L1 = H(e, "LIMA", 40, 230, 1000, 660, said("lima"), { jeda: 0.04, boleh: "tergencet kata di atasnya" }), L2 = H(e, "TAHUN", 40, 920, 1000, 660, said("tahun pertama"), { jeda: 0.03, boleh: "tergencet kata di atasnya" });
const krd = banting(e, "peti.png", 540, 900, 640, said("pertama") + 0.05, { r: -7, tinggi: 0.27 }); hantam([L1, L2], said("pertama") + 0.05, 1); goncang(e, said("pertama") + 0.05);
tx(e, "pertama,|belum balik modal.", { x: 60, y: 1650, size: 90, b: tBk - 0.05 });
[...L1.huruf, ...L2.huruf].forEach((g, i) => g.ke(tBk - 0.1 + acak(i) * 0.14, { y: 2100, r: (acak(i + 4) - 0.5) * 160, x: g.di.x + (acak(i + 8) - 0.5) * 300 }, 0.6, LARI)); krd.g.ke(tBk - 0.05, { y: 2200, r: 50 }, 0.6, LARI); sound("letup", tBk, 1); sound("angin", tBk + 0.1, 1);
krd.bayang.g.ke(tBk, { o: 0 }, 0.15); tx(e, "hampir", { x: 60, y: 90, size: 128 });
const BK = H(e, "BANGKRUT", 40, 420, 1000, 1150, said("bangkrut") - 0.1, { jatuh: 1, jeda: 0.018, boleh: "huruf jatuh berantakan" }); BK.huruf.forEach((g, i) => g.ke(said("bangkrut") + 0.16 + i * 0.02, { r: (acak(i + 2) - 0.5) * 20, y: acak(i + 6) * 50 }, 0.3, LENTING)); goncang(e, said("bangkrut") + 0.2, 24); sound("dentum", said("bangkrut") + 0.22, 1);
peras(e, t6, -1);

// 5. TIRTO UTOMO keeps walking: the bottle rolls across the name
const f = dunia4("krem", t6, t7 + 0.36); mekar(f, t6, -1);
const T1 = H(f, "TIRTO", 40, 260, 1000, 660, said("tirto"), { jeda: 0.03 }), T2 = H(f, "UTOMO", 40, 950, 1000, 660, said("utomo"), { jeda: 0.03 });
const gl = gbr(f, "botol.png", 540, 940, 520, { x: -1100, r: -330 }); gl.g.ke(said("jalan terus") - 0.15, { x: 1150, r: 372 }, t7 - said("jalan terus") + 0.1, kurva(0.35, 0, 0.6, 1)); sound("angin", said("jalan terus"), 0.9);
[...T1.huruf, ...T2.huruf].forEach((g, i) => { const t = said("jalan terus") + 0.1 + (i % 5) * 0.075; g.ke(t, { y: i < 5 ? -26 : 26, sy: 0.93 }, 0.1).ke(t + 0.12, { y: 0, sy: 1 }, 0.4, LENTING); });
tx(f, "jalan terus.", { x: 60, y: 1690, size: 112 });

// 6. Any brand, one name
const h = dunia4("merahb", t7, t8); h.g.dari(t7, { x: 1080 }, 0.34); f.g.ke(t7, { x: -400 }, 0.34);
const M1 = H(h, "MEREK", 40, 260, 1000, 450, said("merek"), { jeda: 0.03 }), M2 = H(h, "APAPUN", 40, 740, 1000, 450, said("apapun"), { jeda: 0.03 });
const SK = H(h, "SEKARANG", 40, 260, 1000, 1310, t7 + 0.12, { jeda: 0.025 });
const sb = banting(h, "botol.png", 540, 1000, 560, said("air botol merek") + 0.08, { r: 10, tinggi: 1.15 }); hantam([SK], said("air botol merek") + 0.08, 1); goncang(h, said("air botol merek") + 0.08); runtuh([SK], said("merek") - 0.24); lempar(sb, said("merek") + 0.02); sb.g.ke(said("merek") + 0.02, { o: 0 }, 0.05); sb.bayang.g.ke(said("merek") - 0.2, { o: 0 }, 0.1);
tx(h, "air botol", { x: 60, y: 140, size: 98, b: tN });
const jajar = ["botol-merah.png", "botol-hijau.png", "botol-kuning.png", "botol-ungu.png"].map((n, i) => { const q = gbr(h, n, 170 + i * 247, 1540, 270, { r: (i % 2 ? 1 : -1) * 5 }); q.g.dari(said("apapun") + i * 0.09, { y: -2500, r: 40 }, 0.3, LARI); sound("letup", said("apapun") + 0.3 + i * 0.09, 0.8); q.g.ke(tN + i * 0.03, { y: 1900, r: 60 }, 0.4, LARI); return q; });
hantam([M1, M2], said("apapun") + 0.34, 0.8);
[...M1.huruf, ...M2.huruf].forEach((g, i) => g.ke(tN - 0.16 + (i % 6) * 0.02, { sy: 0, o: 0 }, 0.26, LARI));
const SR = H(h, "SERING", 40, 420, 1000, 560, said("sering"), { jeda: 0.025 }), TT = H(h, "TETAP", 40, 1000, 1000, 560, said("tetap"), { jeda: 0.025 }); runtuh([SR, TT], tAq - 0.28);
tx(h, "nyebutnya", { x: 60, y: 210, size: 130 });
const AQ = H(h, "AQUA", 40, 480, 1000, 1160, tAq - 0.06, { jeda: 0.014, d: 0.26 }); goncang(h, tAq, 20);
peras(h, t8);

// 7. Too early
const k = dunia4("krem", t8, END); mekar(k, t8);
const G1 = H(k, "GAK", 40, 330, 1000, 640, said("gak aneh"), { jeda: 0.04 }), G2 = H(k, "ANEH", 40, 1000, 1000, 640, said("aneh"), { jeda: 0.03 });
const ID = H(k, "IDEMU", 40, 330, 1000, 1310, said("idemu"), { jeda: 0.012, d: 0.24 }); words("idemu"); runtuh([ID], said("gak aneh") - 0.26);
tx(k, "Kadang", { x: 60, y: 180, size: 120, dari: said("kadang"), b: tC });
[...G1.huruf, ...G2.huruf].forEach((g, i) => g.ke(tC - 0.05 + (i % 4) * 0.02, { sy: 0, o: 0 }, 0.2, LARI));
tx(k, "Cuma", { x: 60, y: 180, size: 150 });
const KC = H(k, "KECEPETAN", 40, 390, 1000, 960, said("kecepetan") - 0.02, { jeda: 0.016 });
const jam = banting(k, "jam.png", 540, 1090, 640, said("kecepetan") + 0.34, { r: 9, tinggi: 0.55 }); hantam([KC], said("kecepetan") + 0.34, 1.1); goncang(k, said("kecepetan") + 0.34, 22); jam.g.ke(said("kecepetan") + 0.46, { y: 390, s: 0.84, r: -7 }, 0.4, LENTING); jam.bayang.g.ke(said("kecepetan") + 0.46, { y: 370 }, 0.4, LENTING);
