// A guideline sheet: white, still, precise. A small word opens like a door, the picture in the
// gap grows into a full poster and shrinks back. Hard cuts; nothing drifts once it is placed.
MASUK = (g, t) => { g.dari(t, { cb: 100, y: 46 }, 0.36, kurva(0.33, 1, 0.68, 1)); };
const TEGAS = kurva(0.83, 0, 0.17, 1);
// Name above and subject below every page; gerak.js fills them in.
let KOP = ["", ""];
let nomor = 0;
const hal = (cls, a, b, bab) => { const s = layar(cls, a, b); nomor++; el(s, "kop ikutkan", "top:72px", `<span data-tulis>${KOP[0]}</span><span data-tulis>${bab}</span>`); el(s, "kop ikutkan", "bottom:72px", `<span data-tulis>${KOP[1]}</span><span data-fakta="bukan: nomor halaman">${String(nomor).padStart(2, "0")}</span>`); el(s, "gt", "left:60px;right:60px;top:128px;height:2px"); el(s, "gt", "left:60px;right:60px;bottom:128px;height:2px"); if (a > 0) sound("ketuk", a, 0.9); return s; };
// A window on a picture. The frame changes size; the picture inside always covers it.
const jen = (host, f, x, y, w, h, o = {}) => { const q = el(host, "pt", "left:0;top:0", `<img src="assets/foto/${f}" style="object-position:${o.fokus ?? "50% 50%"}">`); const g = G(q, { kiri: x - w / 2, atas: y - h / 2, w, h, br: o.br ?? 0 }); q.jadi = (t, x, y, w, h, d = 0.62, f = TEGAS) => { g.ke(t, { kiri: x - w / 2, atas: y - h / 2, w, h }, d, f); return q; }; return q; };
const penuh = (q, t, d) => { q.jadi(t, 540, 960, 1080, 1920, d); sound("angin", t + 0.15, 0.9); return q; };
const kataBelah = (s, kata, t, o = {}) => { // a word whose two halves can move apart
  const y = o.y ?? 880, z = o.size ?? 150, n = o.n ?? Math.ceil(kata.length / 2), box = el(s, "", `position:absolute;left:0;width:1080px;top:${y}px;display:flex;justify-content:center`);
  terdengar(box, kata);
  // The seam, not the middle of the word, belongs on the centre line.
  PAS.push(() => { const [l, r] = [...box.children].map((c) => c.firstElementChild.getBoundingClientRect().width); box.style.left = `${(r - l) / 2}px`; });
  return [kata.slice(0, n), kata.slice(n)].map((k, i) => { const q = el(box, "tx", `position:relative;font-size:${z}px`, `<span>${k}</span>`); const g = G(q); if (t > 0.03) g.dari(t - 0.06, { cb: 100, y: 60 }, 0.4, kurva(0.33, 1, 0.68, 1)); return g; });
};
