// The word is the picture: type fills the whole frame, a real object slams on top of it and the
// letters give way. The camera stands still; force comes from things hitting letters.
MASUK = (g, t) => { g.dari(t, { o: 0, x: 60, kx: -14 }, 0.24); };
const dunia4 = (cls, a, b) => { const s = layar(cls, a, b); const j = el(s, "jendela"); s.prepend(j); G(j); j.g.ke(a, { x: 90, y: 30 }, b - a, RATA); return s; };
// Letters stretched to an exact box, w by h, however short the word is.
const H = (host, kata, x, y, w, h, t, o = {}) => {
  const q = el(host, "H", `left:${x}px;top:${y}px;font-size:${h / 0.875}px;transform-origin:0 0`, ""); const g = G(q);
  const isi = el(q, "", "transform-origin:0 0;display:inline-block;margin-top:-.135em"); isi.className = "H"; isi.style.position = "relative";
  [...kata].forEach((c, i) => { const s = document.createElement("span"); s.textContent = c === " " ? "\u00a0" : c; isi.append(s); const k = G(s); s.style.transformOrigin = "50% 90%"; if (t > 0.03) { const m = t - 0.09 + i * (o.jeda ?? 0.022); if (o.jatuh) k.dari(m, { y: -2300, r: (i % 2 ? 1 : -1) * 12 }, 0.32, LARI); else k.dari(m, { sy: 0, o: 0.25 }, o.d ?? 0.4, LENTING); } });
  PAS.push(() => { isi.style.transform = `scaleX(${w / isi.offsetWidth})`; });
  if (t > 0.03) sound("dentum", t, 0.8);
  terdengar(q, kata); if (o.boleh) q.dataset.bolehTumpang = o.boleh;
  q.huruf = [...isi.children].map((s) => s.g); return q;
};
// The hit: letters duck, tilt away from the blow and spring back a little lower.
const hantam = (hh, t, kuat = 1) => { sound("dentum", t, 1); hh.forEach((h, k) => h.huruf.forEach((g, i) => { const n = h.huruf.length, a = (i - (n - 1) / 2) / n; g.ke(t, { sy: 1 - 0.13 * kuat, y: g.di.y + 16 * kuat, r: a * 14 * kuat, x: a * 34 * kuat }, 0.1, HALUS).ke(t + 0.1, { sy: 1, r: a * 4 * kuat, x: a * 10 * kuat, y: 0 }, 0.5, LENTING); })); };
const goncang = (s, t, n = 16) => s.g.ke(t, { y: n, r: 0.5 }, 0.06, RATA).ke(t + 0.06, { y: 0, r: 0 }, 0.4, LENTING);
const banting = (host, f, x, y, w, t, o = {}) => { const { dari = { y: -1900, r: -38 }, bay = 1, ...lain } = o; if (bay) { const b = kotak(host, "bayangan", x + 30, y + w * (o.tinggi ?? 0.62), w * 0.95, w * 0.2, "", { o: 0, s: 0.4 }); b.g.ke(t - 0.16, { o: 1, s: 1 }, 0.18, LARI); } const q = gbr(host, f, x, y, w, lain); q.dataset.timbul = "benda padat"; q.g.dari(t - 0.24, dari, 0.24, LARI); q.g.ke(t, { sy: 0.92, sx: 1.05 }, 0.07, RATA).ke(t + 0.07, { sy: 1, sx: 1 }, 0.4, LENTING); q.bayang = [...host.querySelectorAll(".bayangan")].at(-1); return q; };
// Way out: the frame is wrung like a cloth.
const peras = (s, t, arah = 1) => { s.g.ke(t - 0.2, { r: arah * 46, s: 0.12, kx: arah * 34, b: 10 }, 0.24, LARI); sound("angin", t - 0.1, 1); };
const mekar = (s, t, arah = 1) => { s.g.dari(t, { r: arah * -30, s: 2.1, kx: arah * -20, b: 12 }, 0.34); };
// Way out: the object is thrown at the lens.
const lempar = (q, t) => { q.g.ke(t - 0.26, { s: 9, r: q.g.di.r + 70 }, 0.32, LARI); sound("angin", t - 0.15, 1); };

// The next scene's paper already lies underneath, so a wrung or thrown frame never opens on black.
const alas = (cls, t) => { const q = el("#pentas", `layar ${cls}`); G(q); $("#pentas").prepend(q); show(q, t - 0.35, t + 0.45); };
const runtuh = (hh, t) => hh.forEach((h) => h.huruf.forEach((g, i) => g.ke(t + (i % 5) * 0.015, { sy: 0, o: 0 }, 0.18, LARI)));
