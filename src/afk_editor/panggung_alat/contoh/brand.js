KOP = ["Parit Tujuh", "Kopi Liberika Tungkal"];
const tT = said("di tanah") - 0.32, tR = said("rawa") - 0.08, tN = said("namanya") - 0.08, tDari = said("dari tanjung"), tB = said("buahnya") - 0.08, tA = said("aromanya") - 0.08, tNk = said("ada nangkanya") - 0.02, tP = said("parit") - 0.08, tBi = said("biji utuh") - 0.06, tBu = said("bubuk") - 0.06, tKa = said("sama kantong") - 0.06, tBr = said("baru mau") - 0.08, tM = said("mulai") - 0.08, tS = said("tinggal") - 0.06, tL = said("lihat") - 0.08;

// 1. KO|PI opens on the ground it grows in
const a = hal("hal", 0, tN, "Asal");
const g1 = jen(a, "biji-lebar.jpg", 540, 960, 150, 230), k1 = kataBelah(a, "Kopi", 0, { size: 230, y: 845 });
k1.forEach((g, i) => { g.awal.x = g.di.x = i ? 760 : -760; });
Object.assign(g1.g.awal, { kiri: 0, atas: 0, w: 1080, h: 1920 }); Object.assign(g1.g.di, g1.g.awal);
const sampulT = kataBelah(a, "Kopi", 0, { size: 420, y: 730 }); sampulT.forEach((g) => { g.q.style.cssText += "--t1:var(--w1);--t2:var(--w2)"; g.ke(0.14, { o: 0 }, 0.14, RATA); });
g1.jadi(0.1, 540, 960, 300, 230, 0.55); k1[0].ke(0.1, { x: -165 }, 0.55, TEGAS); k1[1].ke(0.1, { x: 165 }, 0.55, TEGAS); sound("letup", 0.3, 0.8);
tx(a, "ini tumbuh", { x: 60, w: 960, y: 1130, size: 92, rata: "center", b: tT });
const g2 = jen(a, "gambut.jpg", 540, 960, 300, 230); show(g2, tT - 0.02, tN); penuh(g2, tT - 0.02, 0.46);
const g2k = el(a, "layar", "position:absolute;background:linear-gradient(var(--w3),var(--w4))"); G(g2k, { o: 0 }).ke(tT + 0.2, { o: 1 }, 0.3);
tx(a, "di tanah|yang basah|terus,", { x: 60, y: 210, size: 176, css: "--t1:var(--w1);--t2:var(--w5);line-height:.98", b: tR - 0.06 });
g2.jadi(tR - 0.1, 540, 960, 960, 420, 0.36); g2k.g.ke(tR, { o: 0 }, 0.3); sound("angin", tR + 0.1, 0.7);
k1.forEach((g) => g.ke(tT - 0.02, { o: 0 }, 0.1));
tx(a, "rawa", { x: 60, y: 490, size: 230, tulis: said("rawa") + 0.17, fakta: "bukan: terdengar di ucapan" }); words("rawa"); tx(a, "gambut.", { x: 60, y: 1190, w: 960, size: 230, rata: "right" });

// 2. The name, with the leaf standing in it
const b = hal("hal", tN, tB, "Nama");
tx(b, "Namanya", { x: 60, w: 960, y: 480, size: 92, rata: "center" });
const L1 = tx(b, "Liberika", { x: 60, w: 960, y: 640, size: 236, rata: "center" }), L2 = tx(b, "Tungkal,", { x: 60, w: 960, y: 900, size: 236, rata: "center" });
const lembarD = (r, sk) => `<g transform="translate(300 470) rotate(${r}) scale(${sk})" clip-path="url(#dc)"><path d="M0 0C-120 -90 -150 -270 0 -440C150 -270 120 -90 0 0Z" fill="url(#dn)"/><path d="M0 0C-120 -90 -150 -270 0 -440Z" fill="rgb(255 255 255 / .13)"/><path d="M0 10V-410${[70, 140, 210, 280, 340].map((v) => `M0 ${-v}Q-50 ${-v - 20} ${-(108 - Math.abs(v - 200) * 0.32)} ${-v - 66}M0 ${-v}Q50 ${-v - 20} ${108 - Math.abs(v - 200) * 0.32} ${-v - 66}`).join("")}" fill="none" stroke="var(--w6)" stroke-opacity=".6" stroke-width="5" stroke-linecap="round"/></g>`;
const daun = kotak(b, "", 540, 975, 600, 600, svg(600, 600, `<defs><clipPath id="dc"><path d="M0 14C-120 -90 -150 -270 0 -440C150 -270 120 -90 0 14Z"/></clipPath><linearGradient id="dn" x1="0" y1="0" x2="1" y2="1"><stop stop-color="var(--w7)"/><stop offset=".55" stop-color="var(--w8)"/><stop offset="1" stop-color="var(--w9)"/></linearGradient><radialGradient id="cr" cx=".34" cy=".28" r=".8"><stop stop-color="var(--w10)"/><stop offset=".45" stop-color="var(--w11)"/><stop offset="1" stop-color="var(--w12)"/></radialGradient></defs>${lembarD(-62, 0.82)}${lembarD(62, 0.82)}${lembarD(0, 1)}${[[232, 500, 50], [368, 500, 50], [300, 535, 58]].map(([x, y, r]) => `<circle cx="${x}" cy="${y}" r="${r}" fill="url(#cr)"/>`).join("")}`, "filter:drop-shadow(0 24px 24px var(--w13))"), { s: 0 });
L1.g.ke(tDari - 0.22, { y: -390 }, 0.6, TEGAS); L2.g.ke(tDari - 0.22, { y: 400 }, 0.6, TEGAS); daun.g.ke(tDari - 0.16, { s: 1 }, 0.6, TEGAS); sound("angin", tDari - 0.1, 0.8);
b.querySelectorAll(".tx")[0].g.ke(tDari - 0.3, { o: 0 }, 0.15, RATA);
tx(b, "dari Tanjung Jabung Barat,|Jambi.", { x: 60, w: 960, y: 1570, size: 70, rata: "center" });

// 3. Size chart
const c = hal("gel", tB, tA, "Ukuran");
tx(c, "Buahnya|lebih besar", { x: 60, y: 210, size: 160, css: "line-height:1" });
const buah = (x, r) => { const q = kotak(c, "", x, 1500 - r, r * 2, r * 2, "", { css: "border-radius:50% 50% 50% 50%/47% 47% 53% 53%;background:radial-gradient(ellipse 13% 7% at 50% 5%,var(--w14) 40%,var(--w15) 60%,transparent 75%),radial-gradient(ellipse 12% 20% at 28% 30%,rgb(255 255 255 / .75),transparent),radial-gradient(circle at 36% 28%,var(--w16),var(--w17) 38%,var(--w18) 74%,var(--w19));box-shadow:inset -18px -24px 50px var(--w20),0 26px 40px rgb(0 0 0 / .35)" }); q.dataset.timbul = "buah bulat"; return q; };
const b1 = buah(360, 260), b2 = buah(840, 150); b1.g.dari(tB, { s: 0.35 }, 0.01).ke(tB + 0.02, { s: 0.58 }, 0.4).ke(said("besar dari") - 0.1, { s: 1 }, 0.5, TEGAS); b2.g.dari(said("arabica") - 0.2, { s: 0 }, 0.4, TEGAS); sound("letup", said("besar dari"), 0.9); sound("letup", said("arabica"), 0.7);
[[360, 260], [840, 150]].forEach(([x, r], i) => { const u = kotak(c, "", x, 1560, r * 2, 44, svg(r * 2, 44, `<path data-gambar d="M2 0V44M2 22H${r * 2 - 2}M${r * 2 - 2} 0V44" stroke="var(--w21)" stroke-width="4" fill="none"/>`)); draw(u, [said("besar dari") + 0.2, said("arabica") + 0.05][i], 0.35); });
tx(c, "Liberika", { x: 160, w: 400, y: 1640, size: 56, rata: "center", tulis: said("besar dari") + 0.1 }); tx(c, "dari", { x: 640, w: 400, y: 1130, size: 56, rata: "center" }); tx(c, "Arabica,", { x: 640, w: 400, y: 1640, size: 56, rata: "center" });

// 4. Un|ik splits, jackfruit pushes through and takes the page
const d = hal("kun", tA, tP, "Aroma");
tx(d, "aromanya", { x: 60, w: 960, y: 640, size: 110, rata: "center", b: tNk });
const uy = kataBelah(d, "unik,", said("unik"), { size: 300, y: 790, n: 2 }), nk = jen(d, "kulit-nangka.jpg", 540, 960, 0, 330); words("unik");
nk.jadi(said("unik") + 0.2, 540, 985, 250, 330, 0.36); uy[0].ke(said("unik") + 0.2, { x: -140 }, 0.36, TEGAS); uy[1].ke(said("unik") + 0.2, { x: 140 }, 0.36, TEGAS);
penuh(nk, tNk, 0.42); G(el(d, "layar", "position:absolute;background:linear-gradient(var(--w22),var(--w23) 26%,transparent 50%)"), { o: 0 }).ke(tNk + 0.1, { o: 1 }, 0.25); const isiN = jen(d, "isi-nangka.jpg", 540, 1100, 0, 1180); isiN.jadi(tNk + 0.32, 540, 1100, 960, 1180, 0.4); sound("letup", tNk + 0.4, 0.8);
tx(d, "ada|nangkanya.", { x: 60, y: 190, size: 158, css: "--t1:var(--w1);--t2:var(--w24);line-height:.98;z-index:3" });

// 5. Three packs on a ruler; the row slides, each stops dead centre
const e = hal("hal", tP, tM, "Produk");
tx(e, "Parit Tujuh", { x: 60, w: 960, y: 220, size: 176 });
tx(e, "nyediain tiga pilihan,", { x: 60, w: 960, y: 420, size: 78, b: tBi });
const rel = kotak(e, "", 540, 1040, 1080, 900), P = [["biji.png", "Biji<br>utuh", "linear-gradient(160deg,var(--w25),var(--w26))"], ["bubuk.png", "Bubuk<br>halus", "linear-gradient(160deg,var(--w27),var(--w28))"], ["teh-celup.png", "Kantong<br>celup", "linear-gradient(160deg,var(--w29),var(--w30))"]];
const kem = P.map(([f, n, w], i) => { const q = kotak(rel, "bung", 210 + i * 330, 450, 290, 420, `<div class="lab" data-boleh-tumpang="tulisan di kemasan"><span>Parit<br>Tujuh</span><img src="assets/foto/${f}"><span>${n}</span></div>`, { css: `--bw:${w}` }); q.g.dari(tP + 0.06 + i * 0.09, { y: 1100 }, 0.45, kurva(0.33, 1, 0.68, 1)).ke(tP + 0.7, { s: 1.08 }, tBi - tP - 0.7, RATA); return q; }); sound("letup", tP + 0.2, 0.8);
const fokus = (t, j) => { kem.forEach((q, i) => q.g.ke(t, { x: (i - j) * 780 + 330 - i * 330, s: i === j ? 1.95 : 1.2 }, 0.42, TEGAS)); sound("angin", t + 0.1, 0.8); };
fokus(tBi, 0); fokus(tBu, 1); fokus(tKa, 2);
tx(e, "biji utuh,", { x: 60, w: 960, y: 1540, size: 130, b: tBu }); tx(e, "bubuk halus,", { x: 60, w: 960, y: 1540, size: 130, b: tKa }); tx(e, "sama kantong celup.", { x: 60, w: 960, y: 1545, size: 104, b: tBr });
kem.forEach((q, i) => q.g.ke(tBr, { x: 0, s: 1 }, 0.4, TEGAS)); tx(e, "Baru mau nyoba?", { x: 60, w: 960, y: 1430, size: 124 });

// 6. How to: a cup drawn like a diagram, filling up
const f = hal("gel", tM, tL, "Cara seduh");
tx(f, "Mulai dari|kantong celup.", { x: 60, y: 210, size: 140, css: "line-height:1;z-index:4", b: tS }); tx(f, "Tinggal|seduh.", { x: 60, y: 210, size: 190, css: "line-height:.98" });
const cg = kotak(f, "", 540, 1200, 720, 640, svg(720, 640, `<defs><clipPath id="cg"><path d="M60 60H560L530 520Q525 580 460 580H160Q95 580 90 520Z"/></clipPath></defs><g clip-path="url(#cg)"><rect width="720" height="640" fill="rgb(255 255 255 / .13)"/><path d="M96 60L122 580H150L122 60Z" fill="rgb(255 255 255 / .22)"/><g class="air"><path d="M-400 0Q-300 -26 -200 0T0 0T200 0T400 0T600 0T800 0T1000 0V640H-400Z" fill="url(#kpi)"/></g></g><linearGradient id="kpi" x1="0" y1="0" x2="0" y2="1"><stop stop-color="var(--w31)"/><stop offset="1" stop-color="var(--w32)"/></linearGradient><path data-gambar d="M60 60H560L530 520Q525 580 460 580H160Q95 580 90 520ZM556 150H610Q690 160 676 270Q660 380 542 380" fill="none" stroke="var(--w21)" stroke-width="7"/>`)); draw(cg, tM + 0.05, 0.6);
const air = cg.querySelector(".air"); TIAP.push((t) => { const p = HALUS(Math.min(1, Math.max(0, (t - tS + 0.1) / 1.1))); const n = 3 + 20 * Math.sin(Math.PI * p); let k = "M-400 640V0"; for (let x = -400; x <= 1000; x += 25) k += `L${x} ${(n * Math.sin(x / 64 + t * 7)).toFixed(1)}`; air.firstElementChild.setAttribute("d", `${k}V640Z`); air.setAttribute("transform", `translate(0 ${600 - 440 * p})`); });
const ktg = gbr(f, "teh-celup.png", 500, 760, 380); cg.before(ktg); ktg.g.dari(said("kantong", said("mulai dari")) - 0.1, { x: 900, r: 24 }, 0.45, kurva(0.33, 1, 0.68, 1)).ke(tS - 0.1, { y: 330 }, 0.4, TEGAS); sound("letup", said("kantong", said("mulai dari")) + 0.1, 0.7); sound("angin", tS, 0.7);

// 7. Every poster comes back as a thumbnail around the mark
const h = hal("hal", tL, END, "Katalog");
[["biji-lebar.jpg", 200, 420], ["gambut.jpg", 540, 420], ["isi-nangka.jpg", 880, 420], ["kulit-nangka.jpg", 540, 960]].forEach(([n, x, y], i) => { const q = jen(h, n, 540, 960, 1080, 1920); show(q, tL + (i ? 0.02 * i : 0), END); q.style.zIndex = 9 - i; if (i < 3) q.jadi(tL + 0.03 * i, x, y, 300, 420, 0.55); else q.g.ke(tL + 0.1, { cb: 100 }, 0.5, TEGAS); });
P.forEach(([f, n, w], i) => { const q = kotak(h, "bung", 200 + i * 340, 1500, 290, 420, `<div class="lab" data-boleh-tumpang="tulisan di kemasan"><span>Parit<br>Tujuh</span><img src="assets/foto/${f}"><span>${n}</span></div>`, { css: `--bw:${w}` }); q.g.dari(tL + 0.35 + i * 0.08, { y: 700 }, 0.5, kurva(0.33, 1, 0.68, 1)).ke(tL + 0.6, { y: -44, s: 1.07, r: (i - 1) * 2 }, END - tL - 0.6, RATA); });
sound("angin", tL + 0.15, 1);
tx(h, "Lihat katalog|lengkapnya", { x: 60, w: 960, y: 760, size: 128, rata: "center", css: "line-height:1.02" });
const lk = kotak(h, "", 540, 1130, 520, 128, "", { css: "background:linear-gradient(165deg,var(--w25),var(--w26))", cl: 50, cr: 50 }); lk.g.ke(said("di link") - 0.12, { cl: 0, cr: 0 }, 0.36, TEGAS);
tx(h, "di link bio.", { x: 60, w: 960, y: 1093, size: 72, rata: "center", css: "--t1:var(--w1);--t2:var(--w33)" });
