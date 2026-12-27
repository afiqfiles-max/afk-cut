// One board that never moves: tag, grid, heading, panel, caption. Only the contents change,
// flicked upwards in place. Flat icons, one idea at a time, counted things are countable.
MASUK = (g, t) => { g.dari(t, { o: 0, y: 34 }, 0.22); };
let BAB = [];
// The fixed board: a subject tag, and one bar per part that fills while the part lasts.
const papan = (judul, bab) => {
  BAB = bab;
  const q = el("#pentas", "layar kisi", "position:absolute");
  el(q, "tanda ikutkan", "", judul).dataset.tulis = "";
  for (let i = 0; i < bab.length - 1; i++) { const p = el(q, "titik6", `left:${1028 - (bab.length - 1 - i) * 74}px;width:62px`, "<i></i>"); TIAP.push((t) => { p.firstChild.style.transform = `translateX(${-100 + 100 * Math.min(1, Math.max(0, (t - BAB[i]) / (BAB[i + 1] - BAB[i])))}%)`; }); }
};
// The flick: out upwards, in from below, both smeared by speed.
const isi = (i) => { const [a, b] = [BAB[i], BAB[i + 1]], s = layar("", Math.max(0, a - 0.06), Math.min(END, b + 0.08)); if (a > 0) { s.g.dari(a - 0.04, { y: 1500, sy: 1.25 }, 0.34); sound("angin", a + 0.05, 0.9); } if (b < END) s.g.ke(b - 0.16, { y: -1500, sy: 1.25 }, 0.22, LARI); return s; };
const G1 = (n) => `fill="url(#g-${n})"`, garisI = 'fill="none" stroke="url(#g-gelap)" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"';
const IK = {
  apel: `<path d="M50 30C30 14 6 28 8 56C10 82 30 98 50 90C70 98 90 82 92 56C94 28 70 14 50 30Z" ${G1("dua")}/><path d="M50 30Q50 14 62 6" ${garisI}/><path d="M56 20Q74 2 88 14Q74 30 56 20Z" ${G1("tiga")}/>`,
  roti: `<path d="M10 42C4 18 30 12 50 12S96 18 90 42Q88 50 82 52V88H18V52Q12 50 10 42Z" ${G1("aksen")}/><path d="M36 34V62M52 34V62M68 34V62" ${garisI} opacity=".45"/>`,
  ikan: `<path d="M6 50Q34 14 68 42L94 22V78L68 58Q34 86 6 50Z" ${G1("tiga")}/><circle cx="28" cy="46" r="6" ${G1("gelap")}/>`,
  wortel: `<path d="M30 28Q56 22 72 40Q78 60 12 94Q10 40 30 28Z" transform="rotate(12 50 50)" ${G1("dua")}/><path d="M64 34L86 10M60 30L66 6M68 40L94 34" fill="none" stroke="url(#g-tiga)" stroke-width="10" stroke-linecap="round"/>`,
  nasi: `<path d="M20 48Q24 14 50 16T80 48Z" ${G1("terang")}/><path d="M8 48H92Q90 88 50 90T8 48Z" ${G1("dua")}/>`,
  orang: `<circle cx="50" cy="20" r="17" ${G1("terang")}/><path d="M18 96V66Q18 42 50 42T82 66V96Z" ${G1("terang")}/>`,
  panen: `<path d="M50 96V36" stroke="url(#g-aksen)" stroke-width="7" stroke-linecap="round"/>${[30, 50, 70].map((y) => `<path d="M50 ${y + 12}Q26 ${y + 8} 22 ${y - 14}Q46 ${y - 12} 50 ${y + 12}Q74 ${y + 8} 78 ${y - 14}Q54 ${y - 12} 50 ${y + 12}Z" ${G1("aksen")}/>`).join("")}<path d="M50 30Q38 18 50 2Q62 18 50 30Z" ${G1("aksen")}/>`,
  gudang: `<path d="M4 40L50 8L96 40V94H4Z" ${G1("tiga")}/><path d="M22 94V54H78V94Z" ${G1("terang")}/><path d="M22 68H78M22 81H78" ${garisI} opacity=".5"/>`,
  jalan: `<path d="M2 22H60V74H2Z" ${G1("dua")}/><path d="M62 38H82L98 56V74H62Z" ${G1("terang")}/><circle cx="24" cy="78" r="13" ${G1("gelap")} stroke="url(#g-terang)" stroke-width="5"/><circle cx="78" cy="78" r="13" ${G1("gelap")} stroke="url(#g-terang)" stroke-width="5"/>`,
  piring: `<circle cx="50" cy="50" r="46" ${G1("terang")}/><circle cx="50" cy="50" r="30" fill="none" stroke="url(#g-gelap)" stroke-opacity=".28" stroke-width="4"/>`,
};
const ik = (n, w) => svg(100, 100, IK[n]).replace('width="100" height="100"', `width="${w}" height="${w}"`);
const ikon = (h, n, x, y, w, o) => kotak(h, "", x, y, w, w, ik(n, w), o);
const kepala = (h, kecil, besar, o = {}) => { if (kecil) tx(h, kecil, { x: 60, w: 960, y: 222, size: 92, cls: "q", ...o.k }); return tx(h, besar, { x: 60, w: 960, y: 326, size: 200, besar: 1, ...o.b }); };
const kaki = (h, k, o = {}) => tx(h, k, { x: 60, w: 960, y: 1660, size: 104, besar: 1, rata: "center", ...o });
