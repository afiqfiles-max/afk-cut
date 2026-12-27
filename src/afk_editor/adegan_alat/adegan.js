// Shared stage for every look: words timed by the speech, a camera that never stops, pages,
// light and depth. gerak.js uses these functions; colours come from the palette variables.
const FILM = window.FILM;
const END = FILM.durasi;
const [WIDE, TALL] = FILM.ukuran;
const UNIT = Math.min(WIDE, TALL) / 1080;
const SAFE = FILM.aman;
const tl = gsap.timeline({ paused: true });
const NOTES = { potong: [0, ...FILM.sambungan], depan: [], tutup: [], bunyi: [], hilang: [], telat: [], ikut: [] };
window.CATATAN = NOTES;
window.__timelines = { utama: tl };
let serial = 0;

const $ = (q) => (typeof q === "string" ? document.querySelector(q) : q);
const el = (parent, cls = "", css = "", html = "") => {
  const made = document.createElement("div");
  made.className = cls;
  made.style.cssText = css;
  made.innerHTML = html;
  made.id = `e${++serial}`;
  if (made.classList.contains("nomor")) made.dataset.fakta = "bukan: nomor urut";
  $(parent).append(made);
  return made;
};
const cut = (t) => t > 0 && t < END && NOTES.potong.push(t);
const sound = (jenis, mulai, keras = 1) => mulai >= 0 && mulai < END && NOTES.bunyi.push({ jenis, mulai, keras });

// Visible from a to b. A whole-frame layer appearing is a cut, so no blur reaches over it.
const SHOWN = new Map();
// The moment something is switched on or off; panggung.js moves it between two exposures.
let SWITCH = (t) => t;
const show = (q, a, b = END) => {
  const one = $(q);
  SHOWN.set(one, [a, b]);
  tl.set(one, { autoAlpha: a <= 0 ? 1 : 0 }, 0);
  if (a > 0) tl.set(one, { autoAlpha: 1 }, SWITCH(a));
  if (b < END) tl.set(one, { autoAlpha: 0 }, SWITCH(b));
  if (one.classList.contains("full")) [a, b].forEach(cut);
  return one;
};
const move = (q, from, to, t, d = 0.35, ease = "power3.out") =>
  tl.fromTo(q, from, { ...to, duration: d, ease, immediateRender: true }, Math.max(0, t));
const then = (q, to, t, d = 0.25, ease = "power2.in") => tl.to(q, { ...to, duration: d, ease }, t);
const pop = (q, t, o = {}) => {
  move(q, { scale: 0.6, opacity: 0, y: o.y ?? 70, rotation: (o.r ?? 0) - 8 }, { scale: 1, opacity: 1, y: 0, rotation: o.r ?? 0 }, t, 0.4, o.ease ?? "back.out(1.5)");
  sound("letup", t, o.keras ?? 1);
};
const draw = (q, t, d = 0.5, ease = "power2.inOut") => {
  for (const line of $(q).querySelectorAll("[data-gambar]")) {
    line.setAttribute("pathLength", 1000);
    line.style.strokeDasharray = "1000 1002";
    tl.fromTo(line, { strokeDashoffset: 1001 }, { strokeDashoffset: 0, duration: d, ease }, t);
  }
};

// --- speech ---------------------------------------------------------------------------

const plain = (text) => text.toLowerCase().replace(/[^\p{L}\p{N}]+/gu, "");
let heard = 0;
const match = (goals, first, last = FILM.kata.length) => {
  for (let i = first; i <= last && i + goals.length <= FILM.kata.length; i++)
    if (goals.every((g, k) => plain(FILM.kata[i + k][0]) === g)) return i;
  return -1;
};
// The words of a phrase with their times. Searches on from the last phrase found, or from
// second `since`; the page is refused when the phrase is never said (AC-43).
const words = (text, since, look = false) => {
  const goals = text.split(/\s+/).map(plain).filter(Boolean);
  const first = since === undefined ? heard : FILM.kata.findIndex((w) => w[1] >= since - 0.05);
  let at = first < 0 ? -1 : match(goals, first);
  // The text may already be past the phrase whose time is asked for.
  for (let i = heard; look && at < 0 && since === undefined && i >= 0; i--) at = match(goals, i, i);
  if (at < 0) {
    if (!NOTES.hilang.includes(text)) NOTES.hilang.push(text);
    return goals.map(() => ["", 0, 0]);
  }
  // Asking when something is said must not move the place where the text goes on.
  if (!look) heard = at + goals.length;
  return FILM.kata.slice(at, at + goals.length);
};
const said = (text, since) => words(text, since, true)[0][1];
const done = (text, since) => words(text, since, true).at(-1)[2];

// --- text -----------------------------------------------------------------------------

// Text in #near and #back grows with the camera, so it is set narrower.
const ROWS = [];
// One block of text. Rows are [class, "words as spoken", options]:
//   c small line, m middle line, h key word, q brush. Options: size, mt, dx, warna (1-3),
//   tulis: second at which words that nobody says appear, fakta: why such a word is no claim.
function block(host, rows, o = {}) {
  const box = el(host, `st ${o.cls ?? ""}`, `top:${(o.y ?? 1080) * UNIT}px`);
  let first = Infinity;
  let last = 0;
  const spoken = [];
  for (const [cls, text, x = {}] of rows) {
    const row = el(box, `r ${cls}${x.warna ? ` w${x.warna}` : ""}`);
    if (x.size) row.style.fontSize = `${x.size * UNIT}px`;
    if (x.mt !== undefined) row.style.marginTop = `${x.mt * UNIT}px`;
    if (x.dx) row.style.translate = `${x.dx * UNIT}px 0`;
    const written = x.tulis !== undefined;
    // Words matched to the speech are proven by it; written ones still need a source.
    if (written) row.dataset.tulis = "";
    if (!written || x.fakta) row.dataset.fakta = x.fakta ?? "bukan: terdengar di ucapan";
    // A dash on its own is not a word, so it stays with the word before it.
    const parts = [];
    for (const piece of text.split(/\s+/).filter(Boolean)) {
      if (plain(piece) || written || !parts.length) parts.push(piece);
      else parts[parts.length - 1] += ` ${piece}`;
    }
    const times = written ? parts.map((_, i) => ["", x.tulis + i * 0.08, x.tulis + i * 0.08]) : words(text, x.dari);
    parts.forEach((word, i) => {
      const one = document.createElement("span");
      one.textContent = word;
      row.append(one);
      const at = times[i]?.[1] ?? 0;
      first = Math.min(first, at);
      last = Math.max(last, times[i]?.[2] ?? 0);
      if (!written && times[i]?.[0]) spoken.push([word, at]);
      const big = cls !== "c";
      const lead = o.langsung ? 0 : Math.max(0, at - 0.06);
      if (lead <= 0.02) tl.set(one, { opacity: 1 }, 0);
      else if (o.sisi) move(one, { opacity: 0, x: o.sisi * (big ? 220 : 90) }, { opacity: 1, x: 0 }, lead, big ? 0.3 : 0.2);
      else move(one, { opacity: 0, y: big ? 70 : 34, scale: big ? 0.84 : 1 }, { opacity: 1, y: 0, scale: 1 }, lead, big ? 0.28 : 0.2);
      if (big && lead > 0.02) sound("ketuk", lead + 0.04, 0.5);
    });
    ROWS.push({ row, most: (x.lebar ?? o.lebar ?? (/near|back/.test(host) ? 690 : 880)) * UNIT, box });
  }
  return { box, first, last, spoken };
}
// Words that the block, or the page it stands on, shows too late or never (AC-43).
const onTime = ({ box, spoken }) => {
  let [from, to] = [0, END];
  for (let q = box; q; q = q.parentElement) {
    const [a, b] = SHOWN.get(q) ?? [0, END];
    [from, to] = [Math.max(from, a), Math.min(to, b)];
  }
  for (const [word, at] of spoken) if (at + 0.1 < from || at - 0.1 > to) NOTES.telat.push([word, at, from]);
};
// Leaves with speed, or is cut off by whatever takes its place.
const leave = (box, b, hard) => {
  if (!hard && b < END) then(box.children, { opacity: 0, y: -46, stagger: 0.012 }, b - 0.16, 0.14);
};
function text(host, rows, o = {}) {
  const made = block(host, rows, o);
  const a = o.a ?? Math.max(0, made.first - 0.07);
  const b = o.b ?? Math.min(END, made.last + 0.45);
  show(made.box, a, b);
  onTime(made);
  leave(made.box, b, o.potong);
  if (o.ikut) RIDERS.push({ ...o, box: made.box, a, host });
  return made.box;
}
// Several blocks on one place: each stays until the next one is spoken.
function talk(host, blocks, o = {}) {
  const made = blocks.map((rows) => block(host, rows, o));
  made.forEach((one, i) => {
    const a = i ? Math.max(0, one.first - 0.07) : (o.a ?? Math.max(0, one.first - 0.07));
    const next = made[i + 1];
    const b = next ? Math.min(next.first - 0.07, one.last + 0.6) : (o.b ?? Math.min(END, one.last + 0.45));
    show(one.box, a, b);
    onTime(one);
    leave(one.box, b, o.potong);
    if (o.ikut) RIDERS.push({ ...o, box: one.box, a, host });
  });
  return made.map((one) => one.box);
}

// --- person ---------------------------------------------------------------------------

// The person covers everything in #back from a to b.
const inFront = (a, b) => NOTES.depan.push([a, b]);
// The room gets darker and paler while the speaker keeps the full light.
const dim = (light = 0.5, colour = 0.7) => {
  $("#cam").style.setProperty("--ruang", `brightness(${light}) saturate(${colour})`);
  inFront(0, END);
};
// Moves the picture down to make room for words above the head. Only the strip above `until`
// is stretched to fill the gap, more towards the top, so lines run on without a bend.
let lowered = 0;
const lower = (y, until = TALL * 0.23) => {
  lowered = y;
  const wall = document.createElement("canvas");
  Object.assign(wall, { id: "wall", width: WIDE, height: Math.round(until + y) });
  Object.assign(wall.dataset, { turun: y, batas: until });
  $("#bg").after(wall);
  for (const q of ["#bg", "#fg"]) $(q).style.top = `${y}px`;
};
const RIDERS = [];
const headAt = (t) => {
  if (!FILM.kepala.length) return [WIDE / 2, TALL * 0.2, WIDE * 0.24];
  const f = Math.min(FILM.kepala.length - 1, Math.max(0, t * FILM.fps));
  const i = Math.floor(f + 1e-6);
  // Never slide from one shot's head to the next one's.
  const j = FILM.sambungan.some((s) => Math.round(s * FILM.fps) === i + 1) ? i : Math.min(FILM.kepala.length - 1, i + 1);
  return FILM.kepala[i].map((v, k) => v + (FILM.kepala[j][k] - v) * (f - i) + (k === 1 ? lowered : 0));
};
// Text that belongs to a walking speaker: over the head in #back, on the chest in #near.
const ride = () => {
  const t = tl.time();
  const scale = gsap.getProperty("#cam", "scale");
  const [ox, oy] = CENTRE;
  for (const one of RIDERS) {
    if (one.box.style.visibility === "hidden") continue;
    const [start, now] = [headAt(one.a + 0.12), headAt(t)];
    const [wide, tall] = [one.box.offsetWidth, one.box.offsetHeight];
    const inner = [ox - (ox - SAFE[0]) / scale, ox + (SAFE[2] - ox) / scale];
    const grow = Math.min((now[2] / start[2]) ** 0.45, (inner[1] - inner[0]) / wide);
    const half = (wide * grow) / 2;
    const chest = one.host === "#near";
    const pull = chest ? 0.75 : 0.4;
    const x = Math.min(inner[1] - half, Math.max(inner[0] + half, (WIDE / 2) * (1 - pull) + now[0] * pull));
    const want = chest ? now[1] + now[2] * (one.di ?? 2.35) - (tall * grow) / 2 : now[1] + now[2] * (one.di ?? 0.42) - tall * grow;
    const y = Math.min(oy + (SAFE[3] - oy) / scale - tall * grow, Math.max(oy + (SAFE[1] - oy) / scale, want));
    one.box.style.transform = `translate(${x - half}px,${y}px) scale(${grow})`;
  }
};

// --- camera ---------------------------------------------------------------------------

const CENTRE = [WIDE / 2, TALL * 0.44];
// Fast moves with soft landings: every cut lands from closer in, wide and close shots take
// turns, and the camera pushes in on the given words. Between moves it keeps travelling.
function camera(o = {}) {
  const wide = o.jauh ?? 1.03;
  const near = o.dekat ?? 1.17;
  const force = o.dorong ?? 0.12;
  // A long unbroken take gets cuts of its own: the picture jumps between wide and close.
  const extra = (o.potong ?? []).map((k) => (typeof k === "number" ? k : said(k, 0)) - 0.05).map((t) => Math.round(t * FILM.fps) / FILM.fps);
  extra.forEach(cut);
  const joins = [...new Set([0, ...FILM.sambungan, ...extra])].filter((t) => t < END - 0.4).sort((a, b) => a - b);
  joins.push(END);
  const pushes = (o.kata ?? []).map((k) => (typeof k === "number" ? k : said(k, 0))).sort((a, b) => a - b);
  let close = false;
  let held = -9;
  const go = (t, d, a, b, ease) => tl.fromTo("#cam", { scale: a }, { scale: b, duration: d, ease, immediateRender: t === 0 }, t);
  for (let i = 0; i + 1 < joins.length; i++) {
    const [a, b] = [joins[i], joins[i + 1]];
    if (i && a - held >= 1.1 && !o.tetap) close = !close;
    if (i === 0 || a - held >= 1.1) held = a;
    const base = close ? near : wide;
    let level = base;
    let at = a;
    const drift = (to) => {
      const next = level * (1 + 0.012 * Math.max(0, to - at));
      if (to - at > 0.02) go(at, to - at, level, next, "none");
      [level, at] = [next, to];
    };
    const land = Math.min(0.5, (b - a) * 0.8);
    go(a, land, base * 1.085, base, "power3.out");
    at = a + land;
    for (const p of pushes.filter((p) => p >= a && p < b - 0.25)) {
      if (p - 0.08 < at) continue;
      if (level > base + force * 0.7 && p - at > 1) {
        drift(at + (p - at) * 0.4);
        go(at, 0.42, level, base, "power3.inOut");
        [level, at] = [base, at + 0.42];
      }
      drift(p - 0.08);
      const d = Math.min(0.36, b - at);
      go(at, d, level, level + force, "power3.inOut");
      [level, at] = [level + force, at + d];
      sound("angin", p + 0.08, 0.45);
    }
    drift(b);
  }
}

// --- pages, light and depth -----------------------------------------------------------

// A full graphic page with slow folds of light, always pushing in. Kinds: terang, gelap, aksen, dua, tiga.
function page(a, b, kind = "terang", o = {}) {
  const sheet = el("#pages", `full pg ${kind}`);
  const light = el(sheet, "lipat");
  for (let i = 0; i < 4; i++) {
    const fold = el(light, `lipatan n${i % 2}`, `left:${(i % 2) * 46 - 6}%;top:${(i >> 1) * 46 - 4}%`);
    const side = i % 2 ? 1 : -1;
    tl.fromTo(fold, { x: -130 * side, y: 70 * ((i % 3) - 1) }, { x: 130 * side, y: -70 * ((i % 3) - 1), duration: b - a, ease: "none" }, a);
  }
  const inner = el(sheet, "isi");
  const land = Math.min(0.5, (b - a) / 2);
  tl.fromTo(inner, { scale: o.dari ?? 1.14 }, { scale: 1, duration: land, ease: "power3.out" }, a);
  tl.to(inner, { scale: o.ke ?? 1.04, duration: b - a - land, ease: "none" }, a + land);
  show(sheet, a, b);
  // Nothing below a full page is seen, so it is not drawn or measured either.
  if (!o.tembus) NOTES.tutup.push([a, b]);
  if (!o.tembus) tl.set("#stage", { autoAlpha: 0 }, a).set("#stage", { autoAlpha: 1 }, b);
  sound("angin", a, 1);
  sound("dentum", a, 0.8);
  return inner;
}
// A warm light leak that is brightest exactly on a cut.
function leak(t, d = 0.62) {
  const shine = el("#top", "bocor");
  show(shine, Math.max(0, t - d / 2), t + d / 2);
  tl.fromTo(shine, { xPercent: -46, opacity: 0 }, { xPercent: 0, opacity: 1, duration: d / 2, ease: "power2.in" }, t - d / 2);
  tl.to(shine, { xPercent: 42, opacity: 0, duration: d / 2, ease: "power2.out" }, t);
  sound("angin", t, 1);
}
// A solid box with three lit sides. Animate the returned element: rotationX, rotationY, x, y.
function box3d(host, x, y, w, h, d, faces = {}) {
  const room = el(host, "ruang", `left:${x}px;top:${y}px;width:${w}px;height:${h}px`);
  const solid = el(room, "balok", `width:${w}px;height:${h}px;transform-origin:50% 50% 0`);
  const side = (cls, css, html = "") => el(solid, `muka ${cls}`, css, html);
  side("depan", `width:${w}px;height:${h}px;transform:translateZ(${d / 2}px)`, faces.depan);
  side("belakang", `width:${w}px;height:${h}px;transform:rotateY(180deg) translateZ(${d / 2}px)`, faces.belakang);
  side("kanan", `width:${d}px;height:${h}px;left:${(w - d) / 2}px;transform:rotateY(90deg) translateZ(${w / 2}px)`, faces.kanan);
  side("kiri", `width:${d}px;height:${h}px;left:${(w - d) / 2}px;transform:rotateY(-90deg) translateZ(${w / 2}px)`);
  side("atas", `width:${w}px;height:${d}px;top:${(h - d) / 2}px;transform:rotateX(90deg) translateZ(${h / 2}px)`, faces.atas);
  side("bawah", `width:${w}px;height:${d}px;top:${(h - d) / 2}px;transform:rotateX(-90deg) translateZ(${h / 2}px)`);
  return solid;
}
// A picture taken from the film itself at second t; the recorder fills it in.
function photo(host, t, css, o = {}) {
  const [x, y] = o.fokus ?? [50, 30];
  const look = `object-position:${x}% ${y}%;transform-origin:${x}% ${y}%;scale:${o.besar ?? 1};${o.css ?? ""}`;
  return el(host, o.cls ?? "mv kartu foto", css, `<img data-saat="${t}" style="${look}">`);
}
// Gradients for drawn shapes: fill="url(#g-aksen)", also g-dua, g-tiga, g-terang, g-gelap.
const GRADIENTS = ["aksen", "dua", "tiga", "terang", "gelap"].map(
  (n) => `<linearGradient id="g-${n}" x1="0" y1="0" x2="0.3" y2="1"><stop offset="0" style="stop-color:var(--${n}1)"/><stop offset="1" style="stop-color:var(--${n}2)"/></linearGradient>`,
);
el("#top", "", "position:absolute", `<svg width="0" height="0"><defs>${GRADIENTS.join("")}</defs></svg>`);
const icon = (paths, size = 96, width = 1.9) =>
  `<svg width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="${width}" stroke-linecap="round" stroke-linejoin="round">${paths}</svg>`;

// Once the fonts are in, rows that are too wide shrink and the riders find their place.
const settle = () => {
  for (const { row, most, box } of ROWS) {
    const wide = [...row.children].reduce((sum, s) => sum + s.offsetWidth, 0) + (row.children.length - 1) * parseFloat(getComputedStyle(row).columnGap || 0);
    if (wide > most) row.style.fontSize = `${(parseFloat(getComputedStyle(row).fontSize) * most) / wide}px`;
    box.classList.toggle("ikut", RIDERS.some((r) => r.box === box));
  }
  NOTES.ikut = RIDERS.map((r) => r.box.id);
  NOTES.potong = [...new Set(NOTES.potong)].sort((a, b) => a - b);
  $("#cam").style.transformOrigin = `${CENTRE[0]}px ${CENTRE[1]}px`;
  tl.set({}, {}, END);
  tl.eventCallback("onUpdate", ride);
};
window.addEventListener("load", () => (window.SIAP = document.fonts.ready.then(settle)));
