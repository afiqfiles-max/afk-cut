// 1. A line of light that lives for 72 seconds and then lies flat
const a = malam("hangat", 0, said("agustus") - 0.12, 1.12), tS = said("sunyi");
debu(a, 16, 2);
const ombak = el(a, "pendar", "position:absolute;left:0;top:660px", svg(1080, 600, '<path fill="none" stroke="var(--w1)" stroke-width="26" stroke-linecap="round"/><path fill="none" stroke="url(#g-aksen)" stroke-width="6" stroke-linecap="round"/>'));
const jalurO = ombak.querySelectorAll("path");
TIAP.push((t) => { const h = Math.max(0, 1 - Math.max(0, t - tS + 0.12) / 0.5) ** 2 * (0.8 + 0.2 * Math.sin(t * 7)); let d = ""; for (let i = 0; i <= 180; i++) { const x = i * 6, e = Math.exp(-(((x - 540) / 210) ** 2)); d += `${i ? "L" : "M"}${x} ${(300 + 0.8 * Math.sin(x * 0.05) + 235 * h * e * Math.sin(x * 0.072 + t * 9) * (0.6 + 0.4 * Math.sin(x * 0.019 - t * 5))).toFixed(1)}`; } jalurO.forEach((p) => p.setAttribute("d", d)); });
G(ombak); ombak.g.ke(tS + 0.6, { cl: 49.6, cr: 49.6 }, 1.1, LEMBUT);
const cahayaA = inti(a, 540, 960, 900, { o: 0.75 }); cahayaA.g.ke(tS - 0.1, { s: 0.16, o: 0.9 }, 0.7);
kt(a, "72", { x: 70, y: 210, size: 360, cls: "api", css: "font-weight:300;letter-spacing:-.05em" });
kt(a, "detik.", { x: 660, y: 470, w: 340, size: 92 });
sound("letup", 0.05, 1);
kt(a, "Habis itu", { x: 84, y: 1320, size: 78 });
kt(a, "sunyi", { x: 300, y: 1390, w: 700, size: 190, css: "letter-spacing:.06em" });
kt(a, "sampai sekarang.", { x: 480, y: 1650, w: 540, size: 72, rata: "right" });

// 2. A dish found by a passing light
const t2 = said("agustus") - 0.12, tM = said("menangkap"), t3 = said("30") - 0.12;
const b = malam("hitam", t2, t3, 1.07);
const siluet = el(b, "sinar", "position:absolute;left:0;top:0;width:1080px;height:1920px"); G(siluet, { "--lx": -100, "--ly": 700, "--lr": 520, "--le": 1.25 });
const bg2 = el(siluet, "", "position:absolute;inset:0;background:radial-gradient(60% 45% at 50% 50%,var(--w2),var(--w3) 70%,transparent)");
gbr(siluet, "teleskop.png", 560, 1050, 860, { css: "filter:sepia(.5) contrast(1.3) brightness(.95)" });
siluet.g.ke(t2 + 0.1, { "--lx": 470, "--ly": 860 }, 1.5, LEMBUT).ke(said("teleskop") - 0.1, { "--lx": 560, "--ly": 940, "--lr": 760 }, 1.1, LEMBUT);
debu(b, 12, 40, "var(--debu2)");
kt(b, "Agustus", { x: 84, y: 210, size: 74 });
kt(b, "1977,", { x: 330, y: 250, w: 670, size: 250, rata: "right", css: "font-weight:400;letter-spacing:-.03em" });
kt(b, "teleskop|di Ohio", { x: 84, y: 1440, w: 460, size: 84 });
// The signal: one thread of light down into the dish
const benang = kotak(b, "berkas pendar", 392, 330, 7, 1160, "", { r: -8, css: "transform-origin:50% 100%;", cb: 100 }); benang.style.top = "-330px"; benang.style.left = "440px";
benang.g.ke(tM - 0.1, { cb: 0 }, 0.45, LARI).ke(tM + 0.9, { o: 0.35 }, 1);
const tangkap = inti(b, 445, 800, 620, { s: 0, o: 0 }); tangkap.g.ke(tM + 0.28, { s: 1, o: 1 }, 0.35).ke(tM + 0.75, { s: 0.55, o: 0.7 }, 1.1, LEMBUT); sound("letup", tM + 0.3, 1); sound("angin", tM, 0.7);
kt(b, "menangkap", { x: 440, y: 1530, w: 560, size: 76, rata: "right" });
kt(b, "sinyal radio|aneh,", { x: 340, y: 1610, w: 660, size: 110, cls: "api", rata: "right" });

// 3. One star outshines the noise
const t4 = said("beberapa") - 0.12, tK = said("kuat");
const c = malam("hitam", t3, t4, 1.14);
for (let i = 0; i < 130; i++) kotak(c, "", acak(i + 1) * 1080, 330 + acak(i * 2 + 7) * 1160, 3 + acak(i) * 5, 3 + acak(i) * 5, "", { o: 0.2 + acak(i + 5) * 0.45, css: "border-radius:50%;background:radial-gradient(circle,var(--w4),var(--w5))" });
const leret = kotak(c, "leret", 540, 900, 1500, 26, "", { sx: 0.1, o: 0.4 }), tegak = kotak(c, "leret", 540, 900, 20, 1000, "", { sy: 0.06, o: 0.4 }), suar = inti(c, 540, 900, 900, { s: 0.1, o: 0.8 });
[[leret, { sx: 0.5, o: 0.9 }, { sx: 1.35, sy: 2.2, o: 1 }], [tegak, { sy: 0.35, o: 0.9 }, { sy: 1.2, sx: 1.8, o: 1 }], [suar, { s: 0.4, o: 1 }, { s: 1.25 }]].forEach(([q, k1, k2]) => q.g.ke(t3 + 0.1, k1, 0.8).ke(tK - 0.2, k2, 0.55)); sound("dentum", tK, 1); sound("angin", tK - 0.3, 0.8);
kt(c, "30", { x: 70, y: 200, size: 300, cls: "api", css: "font-weight:300;letter-spacing:-.04em" });
kt(c, "kali", { x: 420, y: 385, size: 92 });
kt(c, "lebih kuat", { x: 300, y: 1390, w: 700, size: 150, rata: "right" });
kt(c, "dari derau langit.", { x: 300, y: 1570, w: 700, size: 76, rata: "right" });

// 4. The print-out under a lamp; the pen finds six characters
const tL = said("melingkari"), tW = said("wow") - 0.24, tD = said("dia nulis");
const d = malam("hitam", t4, tW, 1.04);
const ruangD = el(d, "", "position:absolute;inset:0;perspective:1500px");
const LK = 2300, TK = LK * 1192 / 2112;
const lampu = kotak(ruangD, "", 540, 960, LK, TK, "", { rx: 34, r: -11, x: -60, y: -330 });
const terang = el(lampu, "sinar", "position:absolute;inset:0;background:linear-gradient(120deg,var(--w6),var(--w7)),url(assets/foto/kertas-data.jpg) 0 0/100% 100%;background-blend-mode:multiply"); G(terang, { "--lx": 1230, "--ly": 1050, "--lr": 520, "--le": 0.8 });
terang.g.ke(t4, { "--lx": 1040, "--ly": 540 }, tL - t4, LEMBUT).ke(tD - 0.2, { "--lx": 540, "--ly": 520, "--lr": 400 }, 0.9, LEMBUT);
lampu.g.ke(t4, { x: 120, y: 30 }, tL - t4, LEMBUT).ke(tD - 0.2, { x: 760, y: 40, r: -7 }, 0.9, LEMBUT);
const ling = el(lampu, "pendar", `position:absolute;--sinar:var(--w8);left:${0.415 * LK}px;top:${0.2 * TK}px`, svg(0.078 * LK, 0.43 * TK, '<path data-gambar d="M92 12C52 6 46 60 44 130C38 260 22 380 40 440C52 496 96 508 116 470C146 420 140 250 134 130C132 60 124 14 80 16" stroke="url(#g-dua)" fill="none" stroke-width="12" stroke-linecap="round"/>').replace(/viewBox="[^"]+"/, 'viewBox="0 0 164 510" preserveAspectRatio="none"')); draw(ling, tL - 0.05, 0.75); G(ling).ke(tD - 0.2, { o: 0 }, 0.3); sound("ketuk", tL, 1);
const kecil = el(lampu, "pendar", `position:absolute;--sinar:var(--w9);left:${0.0355 * LK}px;top:${0.238 * TK}px;width:${0.283 * LK}px`, '<img src="assets/foto/tinta-wow.png" style="width:100%;display:block">'); G(kecil, { cr: 100 }); kecil.g.ke(said("satu kata"), { cr: 0 }, 0.85, RATA); sound("ketuk", said("satu kata"), 0.8);
kt(d, "Beberapa hari kemudian,", { x: 84, y: 210, size: 78, b: tD });
kt(d, "seorang astronom", { x: 84, y: 310, size: 78, b: tD });
kt(d, "melingkari|datanya.", { x: 300, y: 1490, w: 700, size: 130, cls: "darah", rata: "right", b: tD });
kt(d, "Dia nulis", { x: 84, y: 1500, size: 84 });
kt(d, "satu kata.", { x: 84, y: 1590, size: 150 });
// The word fills the dark by itself
const t5 = said("langit yang") - 0.12;
const e = malam("hitam", tW, t5, 1.1, 0.12);
kotak(e, "", 540, 900, 1500, 1500, "", { css: "background:radial-gradient(closest-side,var(--w10),transparent)", s: 0.5, o: 0 }).g.ke(tW, { s: 1, o: 1 }, 0.6);
const wow = gbr(e, "wow-besar.png", 530, 900, 900, { cr: 100, ct: -60, cls: "pendar", css: "--sinar:var(--w11)" }); wow.g.ke(tW + 0.04, { cr: 0 }, 0.3, LEMBUT); sound("letup", tW + 0.05, 1); sound("dentum", tW + 0.1, 1);
words("wow", 15);

// 5. The searchlight comes back empty
const t6 = said("sumbernya") - 0.12, tG = said("gak");
const f = malam("hitam", t5, t6, 1.06);
const langit = el(f, "sinar", "position:absolute;inset:-160px;isolation:isolate", '<img src="assets/foto/langit-olah.jpg" style="position:absolute;inset:0;width:100%;height:100%;display:block">'); G(langit, { "--lx": 200, "--ly": 560, "--lr": 430, "--le": 1.2 });
const kerucut = kotak(f, "kerucut", 540, 540, 900, 1500, "", { r: -26, css: "transform-origin:50% 100%;" });
gbr(f, "teleskop.png", 570, 1390, 300, { css: "filter:brightness(.34) sepia(.5)" });
[[t5, 900, 24], [said("dicari") + 0.1, 330, -17], [said("berkali-kali"), 1010, 20], [tG, 660, 0]].forEach(([t, x, r], i) => { const l = i === 3 ? 0.7 : 0.95; langit.g.ke(t, { "--lx": x }, l, LEMBUT); kerucut.g.ke(t, { r }, l, LEMBUT); sound("angin", t + 0.3, 0.5); });
const tMu = said("lagi", said("muncul")); langit.g.ke(tMu - 0.15, { "--lr": 60, o: 0 }, 0.5, LEMBUT); kerucut.g.ke(tMu - 0.15, { o: 0 }, 0.4, LEMBUT); sound("dentum", tMu, 0.9);
kt(f, "Langit yang sama", { x: 84, y: 1600, size: 92, b: tG - 0.1 });
kt(f, "dicari berkali-kali,", { x: 84, y: 1700, size: 92, b: tG - 0.1 });
kt(f, "gak pernah|muncul lagi.", { x: 84, y: 1590, w: 912, size: 116, rata: "right" });

// 6. Something stands in front of its own light
const tI = said("itu apa");
const h = malam("hangat", t6, END, 1.12);
const korona = kotak(h, "", 540, 930, 1500, 1500, "", { css: "background:radial-gradient(closest-side,transparent 26%,var(--w12) 28.5%,var(--w13) 34%,var(--w14) 58%,transparent)", o: 0.12, s: 0.92 });
debu(h, 14, 70);
kotak(h, "", 540, 930, 420, 420, "", { css: "border-radius:50%;background:radial-gradient(circle,var(--w15) 70%,var(--w16))" });
const kilau = inti(h, 672, 782, 520, { s: 0, o: 0 });
korona.g.ke(t6 + 0.2, { o: 0.5 }, 1.6, LEMBUT).ke(tI - 0.35, { o: 1, s: 1 }, 0.7, LEMBUT); kilau.g.ke(tI - 0.2, { s: 1, o: 1 }, 0.5); sound("angin", tI - 0.4, 0.9); sound("dentum", tI, 1);
kt(h, "Sumbernya masih|diperdebatkan.", { x: 84, y: 210, size: 88 });
kt(h, "Menurutmu...", { x: 84, y: 1450, size: 84 });
kt(h, "itu apa?", { x: 300, y: 1540, w: 700, size: 210, cls: "api", rata: "right" });
