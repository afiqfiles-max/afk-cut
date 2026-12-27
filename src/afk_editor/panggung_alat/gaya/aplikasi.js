// One shape lives through the whole film: it stretches, folds and fills the screen, and every
// screen grows out of the one before. Flat, upright, one element at a time.
MASUK = (g, t) => { g.dari(t, { o: 0, y: 22 }, 0.26); };
const LUAR = kurva(0.2, 0, 0, 1);
const latar = (cls, a, b, d = 0.28) => { const q = el("#pentas", `layar ${cls}`, "position:absolute"); G(q); if (a > 0) q.g.dari(a, { o: 0 }, d, RATA); show(q, a, b); return q; };
const tulis = (kal, o = {}) => tx("#front", kal, { x: 60, w: 960, y: 300, size: 92, rata: "center", ...o });
const bentuk = (cls, cx, cy, w, h, br, a, b) => {
  const q = el("#pentas", `s ${cls}`, "position:absolute;left:0;top:0"); const g = G(q, { kiri: cx - w / 2, atas: cy - h / 2, w, h, br }); show(q, a, b);
  q.jadi = (t, cx, cy, w, h, br, d = 0.5, f = LUAR) => { g.ke(t, { kiri: cx - w / 2, atas: cy - h / 2, w, h, br }, d, f); return q; };
  q.isi = (a, b, html, css = "") => { const k = el(q, "", `position:absolute;inset:0;${css}`, html); G(k); if (a > 0) k.g.dari(a, { o: 0 }, 0.18, RATA); k.g.ke(b - 0.12, { o: 0 }, 0.12, RATA); show(k, a, b); return k; };
  return q;
};
// Typing and wiping out, as a pure function of time.
const ketik = (q, langkah) => TIAP.push((t) => { let isi = ""; for (const [a, d, kata, hapus] of langkah) if (t >= a) { const p = Math.min(1, (t - a) / d); isi = kata.slice(0, Math.round(kata.length * (hapus ? 1 - p : p))); } if (q.dataset.isi !== isi) { q.dataset.isi = isi; q.textContent = isi || "\u00a0"; } });
const jari = (a, b) => { const q = kotak("#front", "jari", 0, 0, 104, 104); show(q, a, b); q.ketuk = (t) => { q.g.ke(t - 0.1, { s: 0.72 }, 0.1, RATA).ke(t, { s: 1 }, 0.25); const r = kotak("#front", "gelang", q.g.di.x, q.g.di.y, 110, 110, "", { s: 0.6, o: 0.9 }); show(r, t - 0.02, t + 0.45); r.g.ke(t, { s: 2.6, o: 0 }, 0.42); sound("ketuk", t, 1); return q; }; return q; };
