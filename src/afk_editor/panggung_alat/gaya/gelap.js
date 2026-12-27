// Darkness first. One lit thing per shot, small words far apart, a camera that only creeps;
// shots change by the light going out, never by a wipe or a flight.
MASUK = (g, t) => { g.dari(t, { o: 0, b: 16, y: 10 }, 0.55); };
const LEMBUT = kurva(0.45, 0, 0.25, 1);
const malam = (cls, a, b, dorong = 1.09, padam = 0.24) => {
  const s = layar(cls, Math.max(0, a - 0.02), b);
  if (a > 0) s.g.dari(a, { o: 0 }, 0.5, HALUS);
  if (b < END) s.g.ke(b - padam, { o: 0 }, padam, LARI);
  s.k.g.ke(a, { s: dorong }, b - a, RATA);
  sound("dentum", a + 0.05, a ? 0.55 : 0.9);
  return s.k;
};
// Words hang still in front while the lit thing creeps closer.
const kt = (h, ...r) => tx(h.parentElement, ...r);
const inti = (h, x, y, w, o) => kotak(h, "inti", x, y, w, w, "", o);
const debu = (h, n, seed, warna = "var(--debu1)") => { for (let i = 0; i < n; i++) { const d = 4 + acak(i + seed) * 12, q = kotak(h, "", acak(i * 3 + seed) * 1080, acak(i * 5 + seed) * 1920, d, d, "", { css: `border-radius:50%;background:radial-gradient(circle,color-mix(in srgb, ${warna} 90%, transparent),transparent 70%)`, o: 0.12 + acak(i + 9) * 0.4 }); q.g.ke(0, { x: (acak(i + 3) - 0.5) * 900, y: -500 - acak(i + 4) * 900 }, END, RATA); } };
