// Cut paper: few pieces, much air. Words are laid down like slips, sheets are torn over one another.
MASUK = (g, t, i) => { g.dari(t, { cr: 100, x: -26 }, 0.34, HALUS); sound("ketuk", t + 0.05, 0.35); };
const sobek = (n, tinggi, lebar = 70) => { let p = `M${lebar} 0`; for (let y = 0; y <= tinggi; y += 26) p += `L${18 + acak(y * n + 3) * 34} ${y}`; return `${p}L${lebar} ${tinggi}Z`; };
// A fresh sheet is pulled over the old one; its torn edge shows white fibre.
const lembar = (cls, a, b, arah = "kanan") => {
  const s = layar("", Math.max(0, a - 0.02), b < END ? Math.min(END, b + 0.62) : END);
  s.style.zIndex = Math.round(a * 10);
  const alas = el(s, `layar ${cls}`, "position:absolute"); s.prepend(alas);
  if (a > 0) {
    const tepi = el(s, "", "position:absolute;left:-68px;top:-200px;filter:drop-shadow(-16px 0 18px var(--w1))", svg(70, 2320, `<path d="${sobek(a, 2320)}" fill="url(#g-terang)"/>`));
    if (arah === "bawah") { tepi.style.cssText = "position:absolute;left:1280px;top:-68px;transform-origin:0 0;transform:rotate(90deg);filter:drop-shadow(-16px 0 18px var(--w1))"; }
    s.prepend(tepi);
    s.g.dari(a - 0.02, arah === "bawah" ? { y: 2010, r: 3 } : arah === "kiri" ? { x: -1160, r: 0 } : { x: 1160, r: -2.5 }, 0.62, TUKAR);
    if (arah === "kiri") { tepi.style.left = "1078px"; tepi.style.transform = "scaleX(-1)"; }
    sound("angin", a + 0.2, 1);
  }
  // The table camera only creeps in; the pieces do the moving.
  s.k.g.ke(a + 0.5, { s: 1.055 }, Math.max(0.6, b - a), RATA);
  return s.k;
};
const cetak = (host, f, x, y, w, h, o = {}) => kotak(host, "cetak", x, y, w, h, `<img src="assets/foto/${f}" style="object-position:${o.fokus ?? "50% 40%"}">`, { r: o.r ?? 0 });
const selotip = (host, x, y, r) => kotak(host, "selotip", x, y, 190, 54, "", { r });
const taruh = (q, t, dari = { y: -1500, r: -24 }, d = 0.5) => { q.g.dari(t, dari, d); sound("letup", t + d * 0.5, 0.8); return q; };
const coret = (host, x, y, w, h, d, t, lama = 0.4, tebal = 14) => { const q = kotak(host, "", x, y, w, h, svg(w, h, `<path data-gambar d="${d}" fill="none" stroke="url(#g-aksen)" stroke-width="${tebal}" stroke-linecap="round" stroke-linejoin="round"/>`)); draw(q, t, lama); sound("ketuk", t, 0.6); return q; };
