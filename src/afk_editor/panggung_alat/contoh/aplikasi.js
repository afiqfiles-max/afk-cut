const tKopi = said("tumpahan"), tIlang = said("ilang") - 0.06, tMas = said("masalahnya") - 0.08, tDi = said("di bontara") - 0.12;
const tKetik = said("ketik"), tJml = said("jumlahnya"), tSim = said("kesimpan") - 0.06, tPas = said("pas jatuh") - 0.08, tKirim = said("kirim lewat"), tBhs = said("bahasanya") - 0.06, tRinci = said("rinciannya"), tYang = said("yang udah") - 0.1, tGeser = said("geser"), tBeres = said("beres") - 0.05, tKomen = said("komen") - 0.1;

// 1. The paper ledger, then one drop of coffee
latar("putih", 0, tMas + 0.3);
const buku = bentuk("buku", 540, 1080, 800, 1000, 30, 0, tMas);
buku.isi(0, tMas, [["Bu Sari", "45.000"], ["Pak Budi", "120.000"], ["Mas Jono", "18.500"], ["Bu Ratna", "67.000"], ["Bu Sari", "32.000"], ["Mas Jono", "25.000"]].map(([a, b], i) => `<div class="a" style="left:70px;right:70px;top:${134 + i * 109}px;font-size:66px;display:flex;justify-content:space-between"><b style="font-weight:400">${a}</b><b style="font-weight:400">${b}</b></div>`).join("") + '<div class="a" style="left:70px;top:32px;font-size:58px;color:var(--w1)">Utang</div>');
buku.g.awal.y = 34; buku.g.di.y = 34; buku.g.ke(0, { y: 0 }, 0.5).ke(0.4, { s: 1.045, r: -1 }, tKopi, RATA);
tulis("Utang pelanggan warungmu|masih di buku.", { size: 74, b: tKopi - 0.4 });
tulis("Satu tumpahan kopi,", { size: 92, b: tIlang - 0.1 });
// Rows are still being written when the film opens.
buku.querySelectorAll(".a").forEach((q, i) => { if (i > 1 && i < 6) { G(q, { cr: 100 }).ke(0.1 + i * 0.26, { cr: 0 }, 0.24, RATA); sound("ketuk", 0.1 + i * 0.26, 0.5); } });
const noda = (n, w) => { let d = ""; for (let i = 0; i <= 240; i++) { const a = (i / 240) * Math.PI * 2, r = w * (0.44 + 0.012 * Math.sin(a * 3 + n) + 0.014 * Math.sin(a * 6 + n * 2) + 0.008 * Math.sin(a * 11 + n)); d += `${i ? "L" : "M"}${(w / 2 + Math.cos(a) * r).toFixed(1)} ${(w / 2 + Math.sin(a) * r).toFixed(1)}`; } return svg(w, w, `<defs><linearGradient id="nd${n}" x1="0" y1="0" x2=".7" y2="1"><stop stop-color="var(--w2)"/><stop offset="1" stop-color="var(--w3)"/></linearGradient></defs><path d="${d}Z" fill="url(#nd${n})" stroke="var(--w4)" stroke-opacity=".5" stroke-width="${w * 0.02}"/>`); };
const tetes = kotak("#pentas", "kopi", 560, 1010, 90, 120, "", { css: "border-radius:50% 50% 50% 50%/62% 62% 38% 38%" }); show(tetes, tKopi - 0.12, tKopi + 0.24); tetes.g.dari(tKopi - 0.12, { y: -1150, sy: 1.7 }, 0.34, LARI);
const tumpah = kotak("#pentas", "", 560, 1030, 2900, 2900, noda(1, 2900), { s: 0 }); show(tumpah, tKopi + 0.2, tMas + 0.4); tumpah.g.ke(tKopi + 0.2, { s: 0.1 }, 0.26).ke(tKopi + 0.5, { s: 0.2 }, 0.3).ke(tIlang - 0.18, { s: 1 }, 0.42, TUKAR); sound("letup", tKopi + 0.2, 1); sound("angin", tIlang - 0.1, 0.8);
for (let i = 0; i < 9; i++) { const q = kotak("#pentas", "", 560, 1030, 50, 50, "", { css: "border-radius:50%;background:linear-gradient(140deg,var(--w2),var(--w3))" }), a = i * 0.7 + 0.3, r = 210 + acak(i) * 230; show(q, tKopi + 0.2, tIlang + 0.2); q.g.ke(tKopi + 0.2, { x: Math.cos(a) * r, y: Math.sin(a) * r, s: 0.4 + acak(i + 5), sx: 1.5, r: a * 57 }, 0.4); }
tulis("ilang semua.", { y: 860, size: 168, cls: "p", b: tMas - 0.02 });

// 2. A message that is hard to send
latar("hijau", tMas - 0.1, tDi + 0.6);
const pil = bentuk("", 540, 960, 24, 24, 12, tMas - 0.02, tPas);
pil.jadi(tMas - 0.02, 540, 960, 900, 10, 5, 0.32).jadi(tMas + 0.28, 540, 960, 900, 176, 88, 0.36);
const pesan = pil.isi(tMas + 0.5, tDi - 0.05, '<div class="a" style="left:60px;top:58px;font-size:52px"><span></span><i style="display:inline-block;width:5px;height:58px;margin-left:6px;vertical-align:-10px;background:linear-gradient(var(--w5),var(--w6))"></i></div>');
ketik(pesan.querySelector("span"), [[tMas + 0.62, 0.5, "Bu, soal utangnya"], [tMas + 1.45, 0.3, "Bu, soal utangnya", 1], [tMas + 1.95, 0.45, "Maaf ya Bu, itu"], [tMas + 2.55, 0.28, "Maaf ya Bu, itu", 1]]);
[0.7, 0.95, 2.0, 2.2].forEach((d) => sound("ketuk", tMas + d, 0.45));
tulis("Masalahnya,", { y: 640, size: 112, cls: "p", b: said("nagihnya") - 0.1 });
tulis("nagihnya juga|gak enak hati.", { y: 580, size: 112, cls: "p", b: tDi - 0.02 });

// 3. The pill becomes the next screen
pil.jadi(tDi - 0.02, 540, 960, 1080, 1920, 0, 0.46, TUKAR); sound("angin", tDi, 0.9);
tulis("Di Bontara,", { y: 230, size: 128, b: tKetik - 0.1 });
tulis("ketik nama|sama jumlahnya.", { y: 190, size: 104, b: tSim - 0.04 });
const hp = kotak("#pentas", "badan", 540, 1420, 860, 1860); show(hp, tDi + 0.12, tPas); hp.g.dari(tDi + 0.14, { y: 1500 }, 0.7, HALUS); hp.g.ke(tSim - 0.14, { y: 260, o: 0 }, 0.18, RATA); sound("angin", tDi + 0.3, 0.6);
const kc = el(hp, "kaca3");
kc.innerHTML = `<div style="position:absolute;left:290px;top:26px;width:240px;height:66px;border-radius:40px;background:linear-gradient(var(--w7),var(--w8))"></div><div class="a" style="left:60px;top:140px;font-size:62px;font-weight:760;letter-spacing:-.04em;color:var(--w6)">Bontara</div><div class="a abu" style="left:60px;top:250px;font-size:38px">Nama</div><div class="kolom" style="left:50px;top:304px;width:720px;height:130px"></div><div class="a k1" style="left:88px;top:338px;font-size:52px;color:var(--w9);font-weight:600"></div><div class="a abu" style="left:60px;top:470px;font-size:38px">Jumlah</div><div class="kolom" style="left:50px;top:524px;width:720px;height:130px"></div><div class="a k2" style="left:88px;top:558px;font-size:52px;color:var(--w9);font-weight:600"></div>${[["Pak Budi", "Rp120.000"], ["Mas Jono", "Rp18.500"], ["Bu Ratna", "Rp67.000"]].map(([a, b], i) => `<div style="position:absolute;left:60px;right:60px;top:${920 + i * 124}px;height:124px;border-bottom:2px solid var(--w10);display:flex;align-items:center;justify-content:space-between;font-size:46px;font-weight:560;color:var(--w9)"><span>${a}</span><span style="color:var(--w6)">${b}</span></div>`).join("")}`;
ketik(kc.querySelector(".k1"), [[said("nama sama"), 0.34, "Bu Sari"]]); ketik(kc.querySelector(".k2"), [[tJml, 0.36, "Rp45.000"]]); [0, 0.12, 0.24].forEach((d) => { sound("ketuk", said("nama sama") + d, 0.5); sound("ketuk", tJml + d, 0.5); });
// Phone screen starts at 130,510; the button sits at 540,1285
const btn = bentuk("hj", 540, 1285, 720, 150, 44, tDi + 0.12, tKirim + 0.1); btn.g.awal.y += 0; btn.g.dari(tDi + 0.14, { y: 1500 }, 0.7, HALUS);
btn.isi(tDi + 0.12, tSim + 0.02, '<div class="a" style="left:0;width:720px;text-align:center;top:42px;font-size:54px;font-weight:680">Simpan</div>');
const j1 = jari(tKetik - 0.3, tSim + 0.35); j1.g.awal.x = 980; j1.g.awal.y = 1700; Object.assign(j1.g.di, { x: 980, y: 1700 });
j1.g.ke(tKetik - 0.3, { x: 700, y: 880 }, 0.5); j1.ketuk(tKetik + 0.22); j1.g.ke(tJml - 0.42, { x: 720, y: 1100 }, 0.3); j1.ketuk(tJml - 0.08); j1.g.ke(tSim - 0.32, { x: 640, y: 1285 }, 0.24); j1.ketuk(tSim - 0.04); j1.g.ke(tSim + 0.08, { o: 0 }, 0.2);
btn.jadi(tSim, 540, 1000, 330, 330, 165, 0.42);
const cek = btn.isi(tSim + 0.12, tPas - 0.02, svg(330, 330, '<path data-gambar d="M96 172L146 220L238 118" fill="none" stroke="url(#g-terang)" stroke-width="30" stroke-linecap="round" stroke-linejoin="round"/>')); draw(cek, tSim + 0.14, 0.28); sound("letup", tSim + 0.12, 1);
[0, 1, 2].forEach((i) => { const r = kotak("#pentas", "gelang", 540, 1000, 330, 330, "", { o: 0.8 }); btn.before(r); show(r, tSim + 0.24, tPas + 0.1); r.g.ke(tSim + 0.24 + i * 0.09, { s: 1.6 + i * 0.75, o: 0 }, 0.75); });
tulis("Kesimpan.", { y: 480, size: 150, b: tPas - 0.02 });

// 4. The circle flattens to a line, the line opens into a reminder
const gelap2 = latar("hijau", tPas - 0.05, tYang + 0.4); btn.before(gelap2);
btn.jadi(tPas, 540, 1000, 920, 10, 5, 0.32).jadi(tPas + 0.32, 540, 1000, 920, 500, 56, 0.42); sound("angin", tPas + 0.3, 0.6);
const kartuP = bentuk("", 540, 1000, 920, 10, 5, tPas + 0.3, tBhs + 9); kartuP.jadi(tPas + 0.32, 540, 1000, 920, 500, 56, 0.42);
kartuP.isi(tPas + 0.5, tKirim + 0.06, '<div class="a abu" style="left:60px;top:56px;font-size:42px">Jatuh tempo hari ini</div><div class="a" style="left:60px;top:116px;font-size:76px;font-weight:700">Bu Sari</div><div class="a" style="right:60px;top:122px;font-size:68px;font-weight:660;color:var(--w6)">Rp45.000</div>');
const kirim = bentuk("hj", 540, 1140, 800, 150, 75, tPas + 0.62, tKirim + 0.5); kirim.g.dari(tPas + 0.62, { o: 0, s: 0.8 }, 0.32); kirim.isi(tPas + 0.62, tKirim + 0.1, '<div class="a" style="left:0;width:800px;text-align:center;top:44px;font-size:52px;font-weight:680">Kirim pengingat</div>');
tulis("Pas jatuh tempo,", { y: 480, size: 112, cls: "p", b: said("pengingatnya") - 0.08 });
tulis("pengingatnya|tinggal kirim|lewat WhatsApp.", { y: 290, size: 98, cls: "p", b: tBhs - 0.04 });
const j2 = jari(tKirim - 0.55, tKirim + 0.4); Object.assign(j2.g.awal, { x: 980, y: 1900 }); Object.assign(j2.g.di, { x: 980, y: 1900 }); j2.g.ke(tKirim - 0.55, { x: 690, y: 1140 }, 0.48); j2.ketuk(tKirim); j2.g.ke(tKirim + 0.12, { o: 0 }, 0.2);
// ...which turns into the message itself
kirim.jadi(tKirim + 0.06, 540, 1150, 900, 900, 60, 0.46); kirim.g.ke(tKirim + 0.24, { o: 0 }, 0.24, RATA);
kartuP.jadi(tKirim + 0.06, 540, 1150, 900, 900, 60, 0.46); sound("letup", tKirim + 0.2, 0.8);
const surat = kartuP.isi(tKirim + 0.38, tYang, `<div class="sorot h1" style="position:absolute;left:44px;top:62px;width:812px;height:206px"></div><div class="sorot h2" style="position:absolute;left:44px;top:330px;width:812px;height:376px"></div><div class="a" style="left:64px;top:70px;font-size:52px;line-height:1.75">Halo Bu Sari, semoga sehat.<br>Mau mengingatkan ya, Bu.</div><div style="position:absolute;left:64px;right:64px;top:350px;font-size:52px;line-height:2.1">${[["Beras 3 kg", "36.000"], ["Minyak 1 botol", "9.000"], ["<b>Total</b>", "<b>Rp45.000</b>"]].map(([a, b]) => `<div style="display:flex;justify-content:space-between"><span>${a}</span><span>${b}</span></div>`).join("")}</div><div class="a" style="left:64px;top:762px;font-size:52px">Terima kasih banyak, Bu.</div>`);
surat.querySelectorAll(".sorot").forEach((q, i) => G(q, { cr: 100 }).ke([said("sopan") - 0.1, tRinci + 0.1][i], { cr: 0 }, 0.4, LUAR));
tulis("Bahasanya sopan.", { y: 460, size: 112, cls: "p", b: tRinci - 0.06 });
tulis("Rinciannya lengkap.", { y: 460, size: 106, cls: "p", b: tYang });

// 5. The message splits into the list; paid ones are swiped away
const putih3 = latar("putih", tYang - 0.05, tKomen + 0.3); kartuP.before(putih3);
const Y = (i) => 760 + i * 206, nama = [["Bu Sari", "Rp45.000"], ["Pak Budi", "Rp120.000"], ["Mas Jono", "Rp18.500"], ["Bu Ratna", "Rp67.000"]];
kartuP.jadi(tYang, 540, Y(0), 920, 180, 44, 0.4);
const lunas = bentuk("hj", 540, Y(1), 916, 176, 44, tGeser - 0.3, tBeres + 0.4); lunas.isi(tGeser - 0.3, tBeres + 0.2, '<div class="a" style="left:60px;top:54px;font-size:58px;font-weight:700">Lunas</div>');
const baris = nama.map(([n, r], i) => { const q = i ? bentuk("", 540, Y(0), 920, 180, 44, tYang + 0.1, tBeres + 0.4) : kartuP; if (i) q.jadi(tYang + 0.12, 540, Y(i), 920, 180, 44, 0.42 + i * 0.05); q.isi(tYang + 0.2, tBeres + 0.1, `<div class="a" style="left:60px;top:56px;font-size:58px;font-weight:660">${n}</div><div class="a" style="right:60px;top:58px;font-size:54px;color:var(--w6)">${r}</div>`); return q; });
baris[1].g.ke(tGeser - 0.04, { x: 1000 }, 0.42, LUAR); sound("angin", tGeser, 1);
const j3 = jari(tGeser - 0.5, tBeres + 0.1); Object.assign(j3.g.awal, { x: 700, y: 1800 }); Object.assign(j3.g.di, { x: 700, y: 1800 }); j3.g.ke(tGeser - 0.5, { x: 300, y: Y(1) }, 0.4); j3.ketuk(tGeser - 0.06); j3.g.ke(tGeser - 0.04, { x: 980 }, 0.42, LUAR).ke(tGeser + 0.3, { o: 0 }, 0.15);
tulis("Yang udah lunas,", { y: 380, size: 112, b: tGeser - 0.06 });
tulis("geser.", { y: 360, size: 150, b: tBeres - 0.02 });
// Everything gathers into one dot, and the dot bursts
[...baris, lunas].forEach((q, i) => { q.jadi(tBeres - 0.04 + i * 0.015, 540, 1050, 40, 40, 20, 0.26, TUKAR); if (i === 1) q.g.ke(tBeres - 0.1, { o: 0 }, 0.05, RATA); if (i) q.g.ke(tBeres + 0.2, { o: 0 }, 0.08, RATA); });
for (let i = 0; i < 46; i++) { const a = i * 2.4, r = 200 + acak(i) * 520, z = 14 + acak(i + 3) * 30, q = kotak("#pentas", "s hj", 540, 1050, z, z, "", { css: "border-radius:50%;box-shadow:0 0 22px var(--w11)", s: 0.4 }); show(q, tBeres + 0.2, tKomen + 0.35); q.g.ke(tBeres + 0.2, { x: Math.cos(a) * r, y: Math.sin(a) * r, s: 1 }, 0.55).ke(tBeres + 0.4, { s: 0 }, 0.4, LARI); }
sound("letup", tBeres + 0.2, 1); sound("dentum", tBeres + 0.2, 0.7);
tulis("Beres!", { y: 420, size: 190, b: tKomen - 0.02 });

// 6. The dot opens once more, now as a comment box
latar("hijau", tKomen - 0.05, END);
const kom = bentuk("", 540, 960, 40, 40, 20, tKomen - 0.05, END); kom.jadi(tKomen, 540, 960, 920, 190, 95, 0.42);
const isiK = kom.isi(tKomen + 0.22, END + 1, '<div class="a" style="left:66px;top:58px;font-size:62px;font-weight:640"><span></span></div>'); ketik(isiK.querySelector("span"), [[said("warung, nanti"), 0.4, "warung"]]); [0, 0.12, 0.24].forEach((d) => sound("ketuk", said("warung, nanti") + d, 0.5));
const pana = bentuk("hj", 905, 960, 146, 146, 73, tKomen + 0.3, END); pana.g.dari(tKomen + 0.3, { s: 0 }, 0.35, LENTING); pana.isi(tKomen + 0.3, END + 1, svg(146, 146, '<path d="M73 106V42M44 70L73 40L102 70" fill="none" stroke="url(#g-terang)" stroke-width="14" stroke-linecap="round" stroke-linejoin="round"/>'));
tulis("Komen warung,", { y: 660, size: 122, cls: "p" });
const tN = said("nanti");
const j4 = jari(tN - 0.45, tN + 0.5); Object.assign(j4.g.awal, { x: 990, y: 1800 }); Object.assign(j4.g.di, { x: 990, y: 1800 }); j4.g.ke(tN - 0.45, { x: 925, y: 990 }, 0.42); j4.ketuk(tN); j4.g.ke(tN + 0.12, { y: 1500, o: 0 }, 0.35);
tulis("nanti aku kirim|cara pakainya.", { y: 1150, size: 100, cls: "p" });
[0, 1, 2].forEach((i) => { const r = kotak("#pentas", "gelang", 905, 960, 146, 146, "", { o: 0.8 }); show(r, tN, tN + 1); r.g.ke(tN + i * 0.1, { s: 2.2 + i, o: 0 }, 0.7); });
// The button keeps sending, so the last picture never stands still
for (let t = tN + 0.8; t < END; t += 0.45) { const r = kotak("#pentas", "gelang", 905, 960, 146, 146, "", { o: 0.7 }); show(r, t, t + 1.2); r.g.ke(t, { s: 4, o: 0 }, 1.2, RATA); }
document.querySelectorAll("#pentas > .s, #pentas > .badan").forEach((q) => { q.dataset.fakta = "bukan: contoh data, bukan catatan orang"; });
