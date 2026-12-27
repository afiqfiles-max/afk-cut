const tM = said("kira-kira") - 0.1, tB = said("bukan") - 0.1, tT = said("tapi") - 0.1, tP = said("padahal") - 0.1, tN = said("malam ini") - 0.1;
papan("Makanan terbuang", [0, tM, tB, tT, tP, tN, END]);

// 1. One person, a year of food circling
const a = isi(0); kepala(a, "Setahun,", "makanan yang|terbuang", { b: { tulis: 0, sela: 0, fakta: "bukan: terdengar di ucapan" } }); words("makanan yang terbuang");
[330, 440].forEach((r, i) => { kotak(a, "", 540, 1150, r * 2, r * 2, svg(r * 2, r * 2, `<circle cx="${r}" cy="${r}" r="${r - 3}" fill="none" stroke="var(--w1)" stroke-width="4" stroke-dasharray="${i ? "4 18" : "none"}" stroke-linecap="round"/>`)); });
kotak(a, "krt", 540, 1150, 380, 380, "", { css: "border-radius:50%" }); ikon(a, "orang", 540, 1140, 220);
["apel", "roti", "ikan", "wortel", "nasi"].forEach((n, i) => { const q = ikon(a, n, 540, 1150, 170), s = i * 1.2566; TIAP.push((t) => { const u = s + 0.9 * HALUS(Math.min(1, t / 0.9)) + t * 0.42; q.style.transform = `translate(${Math.cos(u) * 362}px,${Math.sin(u) * 362}px)`; }); SEMUA.splice(SEMUA.indexOf(q.g), 1); });
kaki(a, "per orang di Indonesia", { css: "z-index:2" });

// 2. A ruler that fills up to 115 kilos
const b = isi(1), t115 = said("115"); tx(b, "kira-kira seberat", { x: 60, w: 960, y: 222, size: 92, cls: "q" }); tx(b, "satu motor bebek,", { x: 60, y: 330, size: 156, besar: 1 });
const motor = kotak(b, "", 540, 830, 760, 480, svg(760, 480, `<g><circle cx="150" cy="370" r="92" fill="none" stroke="url(#g-terang)" stroke-width="30"/><circle cx="612" cy="370" r="92" fill="none" stroke="url(#g-terang)" stroke-width="30"/><circle cx="150" cy="370" r="24" ${G1("aksen")}/><circle cx="612" cy="370" r="24" ${G1("aksen")}/><path d="M150 370L300 340L420 356" fill="none" stroke="url(#g-gelap)" stroke-width="26" stroke-linecap="round"/><path d="M612 370L548 150L520 70" fill="none" stroke="url(#g-terang)" stroke-width="22" stroke-linecap="round"/><path d="M60 236Q110 150 260 176L360 252Q420 300 470 270L528 120L584 150L566 330Q500 404 380 392L262 356Q220 262 60 236Z" ${G1("dua")}/><path d="M96 168Q210 116 350 176Q372 208 330 214Q200 190 100 206Q74 190 96 168Z" ${G1("gelap")}/><path d="M476 62L560 54" stroke="url(#g-gelap)" stroke-width="22" stroke-linecap="round"/><path d="M548 96L612 118L596 160L552 152Z" ${G1("aksen")}/><path d="M520 352Q560 240 690 300" fill="none" stroke="url(#g-dua)" stroke-width="24" stroke-linecap="round"/></g>`)); motor.g.dari(tM, { x: -1000 }, 0.55); sound("letup", tM + 0.2, 0.8);
tx(b, "minimal", { x: 60, w: 960, y: 1130, size: 92, cls: "q" });
const besar = el(b, "tx ku pendar", "position:absolute;left:60px;top:1236px;font-size:330px;white-space:nowrap", "<span>115</span>"); G(besar).dari(t115 - 0.1, { o: 0, y: 60 }, 0.3); hitung(besar.firstChild, 0, 115, t115 - 0.1, 0.7); words("115", 5);
tx(b, "kilo.", { x: 520, w: 500, y: 1380, size: 180, besar: 1 });
const ukur = kotak(b, "", 540, 1650, 960, 120, `<div style="position:absolute;inset:0 0 50px;border-radius:14px;background:linear-gradient(170deg,var(--w2),var(--w3))"></div>${[0, 25, 50, 75, 100, 125].map((v) => `<span data-fakta="bukan: skala penggaris" style="position:absolute;left:${v / 125 * 100}%;top:82px;translate:${v === 0 ? 0 : v === 125 ? -100 : -50}% 0;font:680 50px InterV;letter-spacing:-.03em;color:var(--w4)">${v}</span>`).join("")}`);
const penuhU = el(ukur, "", "position:absolute;left:0;top:0;height:70px;width:883px;border-radius:14px;background:linear-gradient(100deg,var(--w5),var(--w6));box-shadow:0 0 50px var(--w7)"); penuhU.classList.add("ikutkan"); TIAP.push((t) => { const p = Math.min(1, Math.max(0, (t - t115 + 0.1) / 0.7)); penuhU.style.width = `${Math.max(0.1, 883 * (1 - (1 - p) ** 3))}px`; }); sound("dentum", t115 + 0.45, 1); sound("angin", t115, 0.6);

// 3. Not the plate alone: three more places, stacked in order
const c = isi(2); kepala(c, "Bukan cuma dari", "piringmu,", { b: { size: 230 } });
const pr = ikon(c, "piring", 540, 1100, 620), t3 = said("ada yang rusak"); pr.g.dari(tB, { s: 0.7 }, 0.5); sound("letup", said("piringmu"), 0.8);
const sisa = [["roti", 460, 1060, 190], ["apel", 650, 1130, 160], ["wortel", 500, 1220, 170]].map(([n, x, y, w], i) => { const q = ikon(c, n, x, y, w); q.g.dari(said("piringmu") + i * 0.07, { s: 0, o: 0 }, 0.3, LENTING); return q; });
[pr, ...sisa].forEach((q) => q.g.ke(t3 - 0.1, { y: -260, o: 0, s: 0.5 }, 0.28, LARI));
tx(c, "ada yang rusak di", { x: 60, w: 960, y: 580, size: 92, cls: "q", dari: said("ada yang rusak"), awal: {} });
const tempat = [["panen", "panen,", said("ada yang rusak") + 0.82], ["gudang", "gudang,", said("gudang")], ["jalan", "sama jalan.", said("sama jalan")]];
// A route, not a list: food travels from stop to stop.
const halte = (h, n, x, y, d, cls = "") => kotak(h, `krt ${cls}`, x, y, d, d, `<div style="position:absolute;inset:0;display:grid;place-items:center">${ik(n, d * 0.56)}</div>`, { css: "border-radius:50%" });
const POS = [[230, 850], [850, 1170], [230, 1490]];
const rute = kotak(c, "", 540, 1170, 1080, 900, svg(1080, 900, `<path d="M230 130H700Q850 130 850 260V320Q850 450 700 450H380Q230 450 230 580V770" fill="none" stroke="var(--w8)" stroke-width="34" stroke-linecap="round"/><path data-gambar d="M230 130H700Q850 130 850 260V320Q850 450 700 450H380Q230 450 230 580V770" fill="none" stroke="url(#g-aksen)" stroke-width="16" stroke-linecap="round"/>`)); show(rute, t3 + 0.1, tT + 0.1); rute.g.dari(t3 + 0.1, { o: 0 }, 0.25);
draw(rute, tempat[0][2], tempat[2][2] - tempat[0][2], "none");
tempat.forEach(([n, k, t], i) => { const q = halte(c, n, ...POS[i], 270); q.g.dari(t - 0.14, { s: 0, o: 0 }, 0.36, LENTING); sound("letup", t, 0.9); });
words("di", 9.5);
tx(c, "panen,", { x: 410, w: 560, y: 888, size: 146, besar: 1, tulis: tempat[0][2] - 0.02, fakta: "bukan: terdengar di ucapan" }); tx(c, "gudang,", { x: 110, w: 560, y: 1212, size: 146, besar: 1, rata: "right" }); tx(c, "sama jalan.", { x: 410, w: 620, y: 1425, size: 150, besar: 1 });

// 4. The last stop takes the light
const d = isi(3), tK = said("konsumsi"); tx(d, "tapi", { x: 60, y: 222, size: 92, cls: "q" }); tx(d, "paling banyak", { x: 60, y: 326, size: 200, besar: 1 });
const jalur4 = kotak(d, "", 540, 1000, 1080, 800, svg(1080, 800, '<path d="M190 90H880Q960 90 960 170V210Q960 290 880 290H620Q540 290 540 370V560" fill="none" stroke="var(--w9)" stroke-width="30" stroke-linecap="round"/><path data-gambar d="M190 90H880Q960 90 960 170V210Q960 290 880 290H620Q540 290 540 370V560" fill="none" stroke="url(#g-aksen)" stroke-width="16" stroke-linecap="round"/>')); draw(jalur4, tT + 0.25, tK - tT - 0.25, "power1.inOut");
[["panen", 190], ["gudang", 540], ["jalan", 880]].forEach(([n, x]) => { const q = halte(d, n, x, 690, 210); q.g.ke(tK - 0.25, { o: 0.45, s: 0.88 }, 0.35); });
tx(d, "justru di|tahap", { x: 60, y: 950, size: 92, cls: "q", css: "line-height:1.1" });
const kons = halte(d, "piring", 540, 1330, 460, "ny"); kons.g.dari(tK - 0.2, { s: 0, o: 0 }, 0.45, LENTING); sound("dentum", tK + 0.05, 1);
tx(d, "konsumsi.", { x: 60, w: 960, y: 1590, size: 240, besar: 1, rata: "center", cls: "ku" });

// 5. 61 figures, a million people each
const e = isi(4), t61 = said("61"); tx(e, "Padahal itu bisa", { x: 60, y: 222, size: 92, cls: "q" }); tx(e, "buat makan|minimal", { x: 60, y: 332, size: 130, besar: 1 });
const n61 = el(e, "tx ku pendar", "position:absolute;left:640px;top:310px;font-size:360px;white-space:nowrap", "<span>61</span>"); G(n61).dari(t61 - 0.1, { o: 0, s: 0.7 }, 0.3); hitung(n61.firstChild, 0, 61, t61 - 0.1, 0.8); words("61", 16);
for (let i = 0; i < 70; i++) { const x = 105 + (i % 10) * 97, y = 775 + Math.floor(i / 10) * 122, q = ikon(e, "orang", x, y, 86, { o: 0.1 }); if (i < 61) { const k = ikon(e, "orang", x, y, 86); k.querySelectorAll("circle,path").forEach((p) => p.setAttribute("fill", "url(#g-aksen)")); k.g.dari(t61 - 0.12 + 0.8 * (1 - (1 - i / 61) ** (1 / 3)), { o: 0, s: 0.3 }, 0.25, LENTING); if (i % 8 === 0) sound("ketuk", t61 + i * 0.013, 0.4); } }
tx(e, "juta orang.", { x: 60, w: 960, y: 1600, size: 150, besar: 1 }); el(e, "ikutkan", "position:absolute;left:64px;width:900px;top:1772px;font:680 50px InterV;letter-spacing:-.03em;color:var(--w10)", "1 ikon = 1 juta orang").dataset.fakta = "bukan: keterangan gambar";

// 6. The portion shrinks until it fits the ring
const f = isi(5), tS = said("secukupnya"); kepala(f, "Malam ini,", "coba takar nasi", { b: { size: 178 } });
ikon(f, "piring", 540, 1090, 860).g.dari(tN + 0.05, { s: 0.7, o: 0 }, 0.45);
const nasi = kotak(f, "", 540, 1090, 560, 560, svg(560, 560, `<defs><radialGradient id="ns" cx=".4" cy=".34"><stop stop-color="var(--w11)"/><stop offset="1" stop-color="var(--w12)"/></radialGradient></defs><path d="M280 14Q350 0 410 50Q500 70 516 160Q566 230 540 310Q540 410 460 450Q410 540 310 536Q220 566 150 506Q50 480 36 380Q-6 300 30 220Q30 110 130 80Q190 10 280 14Z" fill="url(#ns)" stroke="url(#g-gelap)" stroke-opacity=".25" stroke-width="5"/>${[...Array(46)].map((_, i) => `<ellipse cx="${100 + acak(i) * 360}" cy="${90 + acak(i + 60) * 380}" rx="14" ry="6" transform="rotate(${acak(i + 9) * 180} ${100 + acak(i) * 360} ${90 + acak(i + 60) * 380})" fill="url(#g-gelap)" opacity=".12"/>`).join("")}`), { s: 0 });
nasi.g.ke(said("takar") - 0.12, { s: 1.36 }, 0.35, LENTING).ke(tS - 0.05, { s: 0.7 }, 0.5); sound("letup", said("takar"), 0.8); sound("angin", tS, 0.7);
const cincin = kotak(f, "", 540, 1090, 440, 440, svg(440, 440, '<circle cx="220" cy="220" r="212" fill="none" stroke="url(#g-tiga)" stroke-width="12" stroke-dasharray="26 20" stroke-linecap="round"/>'), { o: 0, r: -40 }); cincin.g.ke(said("nasi"), { o: 1 }, 0.2).ke(said("nasi"), { r: 30 }, 1.4).ke(said("nasi") + 0.7, { r: 75 }, END - said("nasi") - 0.7, RATA);
const pas = kotak(f, "", 540, 1090, 470, 470, "", { css: "border-radius:50%;border:16px solid var(--w13);box-shadow:0 0 70px var(--w14),inset 0 0 40px var(--w15)", o: 0, s: 1.3 }); pas.g.ke(tS + 0.3, { o: 1, s: 1 }, 0.3); sound("dentum", tS + 0.4, 0.9);
kaki(f, "secukupnya.", { size: 190, y: 1580, cls: "ku" });
