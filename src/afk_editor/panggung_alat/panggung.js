// The stage of the motion graphic looks. It is loaded after adegan.js and shares its speech
// functions: said, words, done, show, draw, sound.
// A bare stage. It only knows time and smooth movement; how things look, enter and leave
// belongs to each look, so that no two looks can share a layout by accident.
const kurva = (x1, y1, x2, y2) => (p) => {
  let [a, b] = [0, 1];
  for (let i = 0; i < 22; i++) { const m = (a + b) / 2; if (3 * (1 - m) ** 2 * m * x1 + 3 * (1 - m) * m * m * x2 + m ** 3 < p) a = m; else b = m; }
  const m = (a + b) / 2;
  return 3 * (1 - m) ** 2 * m * y1 + 3 * (1 - m) * m * m * y2 + m ** 3;
};
const HALUS = kurva(0.16, 1, 0.3, 1), TUKAR = kurva(0.76, 0, 0.2, 1), LARI = kurva(0.6, 0, 0.9, 0.4), RATA = (p) => p;
const LENTING = (p) => 1 + 2.4 * (p - 1) ** 3 + 1.4 * (p - 1) ** 2;
const DASAR = { x: 0, y: 0, z: 0, s: 1, sx: 1, sy: 1, r: 0, rx: 0, ry: 0, kx: 0, o: 1, b: 0, cl: 0, cr: 0, ct: 0, cb: 0 };
const SEMUA = [];
// Everything that moves is the sum of its moves, so overlapping moves melt into each other.
function G(q, awal = {}) {
  const one = { q, awal: { ...DASAR, ...awal }, jalan: [] };
  one.di = { ...one.awal };
  one.ke = (t, ke, d = 0.6, f = HALUS) => {
    for (const k in ke) one.di[k] ??= one.awal[k] ??= 0;
    one.jalan.push([t, d, f, Object.entries(ke).map(([k, v]) => [k, v - one.di[k]])]);
    Object.assign(one.di, ke);
    return one;
  };
  // Comes from an offset to where it stands.
  one.dari = (t, beda, d = 0.6, f = HALUS) => {
    const ke = {};
    for (const k in beda) { ke[k] = one.di[k]; one.awal[k] = beda[k]; one.di[k] = beda[k]; }
    return one.ke(t, ke, d, f);
  };
  one.pada = (t) => {
    const v = { ...one.awal };
    for (const [a, d, f, beda] of one.jalan) { const p = t <= a ? 0 : t >= a + d ? 1 : f((t - a) / d); if (p) for (const [k, n] of beda) v[k] += n * p; }
    return v;
  };
  q.classList.add("g");
  SEMUA.push(one);
  q.g = one;
  return one;
}
const lukis = (one, t) => {
  if (one.q.style.visibility === "hidden") return;
  const v = one.pada(t), c = one.q.style;
  c.transform = `translate3d(${v.x}px,${v.y}px,${v.z}px) rotateX(${v.rx}deg) rotateY(${v.ry}deg) rotate(${v.r}deg) skewX(${v.kx}deg) scale(${Math.max(0, v.s * v.sx)},${Math.max(0, v.s * v.sy)})`;
  c.opacity = Math.min(1, Math.max(0, v.o));
  if (v.b > 0.15) { c.filter = `blur(${v.b}px)`; one.kabur = true; } else if (one.kabur) { c.filter = ""; one.kabur = false; }
  if (v.cl || v.cr || v.ct || v.cb || one.klip) { one.klip = true; c.clipPath = `inset(${v.ct}% ${v.cr}% ${v.cb}% ${v.cl}% round ${v.cs ?? 0}px)`; }
  for (const k in v) if (k.startsWith("--")) c.setProperty(k, v[k]); else if (k === "w") c.width = `${v[k]}px`; else if (k === "h") c.height = `${v[k]}px`; else if (k === "br") c.borderRadius = `${v[k]}px`; else if (k === "kiri") c.left = `${v[k]}px`; else if (k === "atas") c.top = `${v[k]}px`;
};
const TIAP = [];
// Each frame gathers light around its own time. Something switched on inside that window would
// be half there for one frame, and two pages would show through each other.
SWITCH = (t) => (Math.floor(t * FILM.fps) + 0.5) / FILM.fps;
const acak = (n) => { const v = Math.sin(n * 127.1 + 311.7) * 43758.5453; return v - Math.floor(v); };
const svg = (w, h, isi, css = "") => `<svg width="${w}" height="${h}" viewBox="0 0 ${w} ${h}" style="${css}">${isi}</svg>`;
// A thing by its centre. o may hold any start value of G.
const kotak = (host, cls, x, y, w, h, isi = "", o = {}) => { const { css = "", ...awal } = o; const q = el(host, cls, `position:absolute;left:${x - w / 2}px;top:${y - h / 2}px;width:${w}px;height:${h}px;${css}`, isi); G(q, awal); return q; };
const gbr = (host, f, x, y, w, o = {}) => { const { css = "", cls = "", ...awal } = o; const q = el(host, cls, `position:absolute;left:${x - w / 2}px;top:${y}px;width:${w}px;${css}`, `<img src="assets/foto/${f}" style="width:100%;display:block;translate:0 -50%">`); G(q, awal); return q; };
// A whole-frame layer with its own camera inside.
const layar = (cls, a = 0, b = END) => {
  const q = el("#pentas", `layar ${cls}`), k = el(q, "layar kam");
  G(q); G(k);
  if (a > 0 || b < END) show(q, a, b);
  q.k = k; q.a = a; q.b = b;
  return q;
};
// Words set by hand, such as stretched or split ones: proven only when they are really spoken.
const terdengar = (q, kata) => { if (FILM.kata.map((w) => plain(w[0])).join(" ").includes(kata.split(/\s+/).map(plain).join(" "))) q.dataset.fakta = "bukan: terdengar di ucapan"; return q; };
// Words timed by the speech. "|" starts a new line. How a word enters is set per look.
let MASUK = (g, t) => g.dari(t, { o: 0, y: 40 }, 0.4);
const PAS = [];
function tx(host, kalimat, o = {}) {
  const box = el(host, `tx ${o.cls ?? ""}`, `left:${o.x ?? 80}px;top:${o.y ?? 200}px;width:${o.w ?? 920}px;font-size:${o.size ?? 90}px;text-align:${o.rata ?? "left"};${o.css ?? ""}`);
  G(box, o.awal);
  // Words matched to the speech are proven by it; written ones still need a source.
  if (o.tulis !== undefined) box.dataset.tulis = "";
  if (o.tulis === undefined || o.fakta) box.dataset.fakta = o.fakta ?? "bukan: terdengar di ucapan";
  const bersih = kalimat.replaceAll("|", " ");
  const bagian = bersih.split(/\s+/).filter(Boolean);
  const kapan = o.tulis !== undefined ? bagian.map((_, i) => ["", o.tulis + i * (o.sela ?? 0.06), 0]) : words(bersih, o.dari);
  let i = 0, spoken = [];
  kalimat.split("|").forEach((baris, n) => {
    if (n) box.append(document.createElement("br"));
    baris.split(/\s+/).filter(Boolean).forEach((w, j) => {
      if (j) box.append(" ");
      const s = document.createElement("span"); s.textContent = o.besar ? w.toUpperCase() : w; s.id = `e${++serial}`; box.append(s);
      const t = Math.max(0, (kapan[i]?.[1] ?? 0) - 0.07);
      const g = G(s);
      if (t > 0.03 || o.paksa) (o.masuk ?? MASUK)(g, t, i, s);
      if (o.tulis === undefined) spoken.push([w, kapan[i]?.[1] ?? 0]);
      i++;
    });
  });
  if (o.a !== undefined || o.b !== undefined) show(box, o.a ?? 0, o.b ?? END);
  onTime({ box, spoken });
  if (o.pas) PAS.push(() => { const r = document.createRange(); r.selectNodeContents(box); box.style.whiteSpace = "nowrap"; const lebar = r.getBoundingClientRect().width; if (lebar) box.style.fontSize = `${(o.size ?? 90) * Math.min(o.paling ?? 9, (o.w ?? 920) / lebar)}px`; });
  return box;
}
const hitung = (q, dari, ke, t, d, tulis = (v) => Math.round(v).toLocaleString("id-ID")) => TIAP.push((s) => { const p = Math.min(1, Math.max(0, (s - t) / d)); q.textContent = tulis(dari + (ke - dari) * (1 - (1 - p) ** 3)); });
window.addEventListener("load", () => {
  window.SIAP = window.SIAP.then(async () => {
    PAS.forEach((f) => f());
    NOTES.ikut = [...new Set([...document.querySelectorAll(".g, .ikutkan")].map((q) => (q.id ||= `e${++serial}`)))];
    const semua = () => { const t = tl.time(); SEMUA.forEach((o) => lukis(o, t)); TIAP.forEach((f) => f(t)); };
    tl.eventCallback("onUpdate", semua);
    tl.seek(0.001, false); semua();
    await Promise.all([...document.images].filter((i) => i.id !== "bg" && i.id !== "fg").map((i) => i.decode().catch(() => { throw Error("gambar tidak ada: " + i.src); })));
  });
});
