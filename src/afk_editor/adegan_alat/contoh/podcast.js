// Conversation: leaning type on the lower third, glowing drawings behind the head, a light leak
// at every change of subject.
camera({ dekat: 1.12, potong: ["because if", "so far", "it's really"], kata: ["you think", "connect"] });
const HER = 1;
const HIM = 12.4;
const GUEST = '<circle cx="12" cy="8" r="4.600" fill="currentColor"/><path d="M3 22c.6-5.200 4.200-7.800 9-7.800s8.400 2.600 9 7.800z" fill="currentColor"/>';
const face = (host, x, y, size, t) => {
  const css = `left:${x - size / 2}px;top:${y - size / 2}px;width:${size}px;height:${size}px`;
  return t === null ? el(host, "mv avatar ic", css, icon(GUEST, size * 0.6)) : photo(host, t, css, { cls: "mv avatar", fokus: [50, 18], besar: 1.15 });
};
const ringAt = said("finding") - 0.06;
text("#front", [["c", "I think the"], ["h", "biggest", { size: 150 }], ["h", "challenge", { size: 150 }], ["c", "for Aussie creators"]], { y: 980, a: 0, b: ringAt, potong: true });
[HER, null, HIM].forEach((who, i) => {
  const one = face("#front", 410 + i * 130, 1610, 116, who);
  show(one, said("creators") + i * 0.08, ringAt);
  pop(one, said("creators") + i * 0.08);
});

{
  const [a, b] = [ringAt, said("because if") - 0.06];
  const sheet = page(a, b, "gelap");
  const rings = el(sheet, "mv pendar", "left:0;top:160px", '<svg width="1080" height="1080" viewBox="-540 -540 1080 1080" fill="none" stroke="var(--aksen2)"><circle data-gambar r="290" stroke-width="5"/><circle data-gambar r="400" stroke-width="4" opacity=".7"/><circle data-gambar r="500" stroke-width="3" opacity=".45"/></svg>');
  move(rings, { scale: 0.4, rotation: -60 }, { scale: 1, rotation: 0 }, a, 0.6);
  draw(rings, a, 0.7);
  move(face(sheet, 540, 700, 380, HER), { scale: 1.8 }, { scale: 1 }, a, 0.5);
  // Everybody circles around her; the wheel turns and the faces stay upright.
  const wheel = el(sheet, "mv", "left:540px;top:700px;width:0;height:0");
  tl.fromTo(wheel, { rotation: -24 }, { rotation: 22, duration: b - a, ease: "none" }, a);
  [[290, -40, 150], [290, 143, 120], [400, 20, 130], [400, 200, 150], [500, 60, 120], [500, 129, 130], [500, -72, 120]].forEach(([r, turn, size], i) => {
    const angle = (turn * Math.PI) / 180;
    const one = face(wheel, r * Math.cos(angle), r * Math.sin(angle), size, i === 1 ? HIM : null);
    tl.fromTo(one, { rotation: 24 }, { rotation: -22, duration: b - a, ease: "none" }, a);
    tl.fromTo(one, { scale: 0 }, { scale: 1, duration: 0.34, ease: "back.out(1.6)" }, a + 0.25 + i * 0.09);
    sound("letup", a + 0.25 + i * 0.09, 0.5);
  });
  text(sheet, [["c", "finding"], ["h", "community", { size: 190 }]], { y: 1240, a, b, potong: true });
}

const pair = said("like you and I") - 0.06;
text("#front", [["c", "because if"], ["h", "you think"], ["c", "about it"]], { y: 1060, b: pair, potong: true });
inFront(said("you think"), pair);
[[230, 430, 240, -14], [850, 350, 290, 12], [860, 780, 190, 20]].forEach(([x, y, size, r], i) => {
  const mark = el("#back", "st pendar", `left:${x - 200}px;top:${y - size / 2}px;width:400px`, `<div class="r h" style="font-size:${size}px"><span>?</span></div>`);
  const t = said("you think") + i * 0.12;
  show(mark, t, pair);
  move(mark, { y: 200, scale: 0.3, opacity: 0, rotation: r * 3 }, { y: 0, scale: 1, opacity: 1, rotation: r }, t, 0.36, "back.out(1.5)");
  sound("letup", t);
});

const years = said("for four") - 0.06;
{
  const [a, b] = [pair, years];
  const sheet = page(a, b, "terang");
  const swoop = el(sheet, "mv", "left:0;top:0", '<svg width="1080" height="1920" fill="none"><path data-gambar d="M1240 40C1120 820 560 1560-160 1640" stroke="var(--aksen2)" stroke-width="210" stroke-linecap="round"/></svg>');
  draw(swoop, a, 0.6, "power2.out");
  [[HIM, 100, 5, "you", "you and"], [HER, 560, -5, "& I", "I have"]].forEach(([who, x, r, label, cue], i) => {
    const t = said(cue, a) - 0.06;
    const card = photo(sheet, who, `left:${x}px;top:${640 - i * 80}px;width:420px;height:580px`, { fokus: [50, 24], besar: 1.1 });
    move(card, { y: 1000, rotation: r * 5, rotationY: 40 }, { y: 0, rotation: r, rotationY: 0 }, t, 0.42);
    const name = text(sheet, [["q", label, { size: 150, tulis: t + 0.06, lebar: 400 }]], { y: 480 - i * 80, a: t, b, potong: true });
    Object.assign(name.style, { left: `${x}px`, width: "420px" });
  });
  text(sheet, [["m", "have been"], ["m", "doing this"]], { y: 1320, a: said("have been"), b, cls: "ink", potong: true });
}

{
  const b = said("so far") - 0.06;
  text("#front", [["c", "for"], ["h", "four or five"], ["c", "years"]], { y: 1020, b, potong: true });
  const line = el("#front", "garis isi-pudar", "left:190px;top:1448px;width:700px;height:12px");
  const fill = el("#front", "garis mv isi-aksen pendar", "left:190px;top:1448px;width:700px;height:12px;transform-origin:0 50%");
  move(fill, { scaleX: 0 }, { scaleX: 1 }, years + 0.2, 0.7, "power2.inOut");
  [line, fill].forEach((one) => show(one, years + 0.1, b));
  for (let i = 0; i < 5; i++) {
    const dot = el("#front", `mv nomor pendar ${i < 4 ? "isi-aksen" : "kaca"}`, `left:${150 + i * 175}px;top:1414px;width:80px;height:80px;font-size:40px`, i + 1);
    show(dot, years + 0.15 + i * 0.13, b);
    pop(dot, years + 0.15 + i * 0.13, { keras: 0.6 });
  }
}
leak(said("so far") - 0.06);
const link = said("connect") - 0.06;
talk("#front", [[["c", "so far"], ["h", "there's been"]], [["h", "no spaces"], ["c", "for us to"]]], { y: 1060, b: link, potong: true });
for (let i = 0; i < 3; i++) {
  const t = said("no spaces") + i * 0.1;
  const ring = el("#front", "mv pendar", `left:${290 + i * 180}px;top:1420px`, '<svg width="140" height="140"><circle cx="70" cy="70" r="60" fill="none" stroke="var(--aksen1)" stroke-width="7" stroke-dasharray="20 15.500"/></svg>');
  show(ring, t, link);
  pop(ring, t);
  then(ring, { rotation: 70 }, t + 0.42, 0.8, "none");
}

// Here the recording itself changes to the other camera.
const turn = said("it's really");
inFront(link, turn);
{
  const POINTS = [[200, 330, 130], [880, 540, 150], [190, 850, 150], [890, 1000, 130], [860, 230, 110]];
  const net = el("#back", "mv pendar", "left:0;top:0", `<svg width="1080" height="1920" fill="none" stroke="var(--aksen1)" stroke-width="8">${[[0, 1], [1, 2], [2, 3], [0, 2], [4, 1]].map(([p, q]) => `<path data-gambar d="M${POINTS[p][0]} ${POINTS[p][1]}L${POINTS[q][0]} ${POINTS[q][1]}"/>`).join("")}</svg>`);
  show(net, link, turn);
  draw(net, link + 0.15, 0.5);
  POINTS.forEach(([x, y, size], i) => {
    const one = face("#back", x, y, size, null);
    show(one, link + i * 0.08, turn);
    pop(one, link + i * 0.08);
  });
  text("#front", [["h", "connect", { size: 210 }], ["c", "with anyone"]], { y: 1080, b: turn, potong: true });
}
leak(turn);
inFront(turn, END);
text("#front", [["c", "it's really"], ["h", "frustrating"]], { y: 1080, b: said("because like") - 0.06, potong: true });
{
  const scrawl = el("#back", "mv pendar", "left:0;top:0", '<svg width="1080" height="1920" fill="none" stroke="var(--aksen2)" stroke-width="13" stroke-linecap="round" stroke-linejoin="round"><path data-gambar d="M150 520C60 260 330 120 420 300S120 560 210 260 640 100 620 260 300 420 520 130 960 100 900 300 560 340 760 160 1000 260 960 470 740 380 900 260 1000 560 930 640"/></svg>');
  show(scrawl, said("frustrating"), said("where do"));
  draw(scrawl, said("frustrating"), 0.6, "power1.inOut");
  move(scrawl, { rotation: -3 }, { rotation: 2 }, said("frustrating"), 1.2, "none");
}
text("#front", [["c", "because like"], ["h", "where do you"], ["h", "go to"]], { y: 1060, b: END });
