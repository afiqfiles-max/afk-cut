// Teaching: words and cards on the free wall above the head, numbered steps on bright pages.
lower(210);
camera({ kata: ["video tutorials", "full experience", "handing over"] });
const PLAY = '<path d="M8.500 5.500v13l10.500-6.500z" fill="currentColor"/>';
const FACE = { fokus: [50, 34], besar: 1.7 };
const HAND = { fokus: [70, 66], besar: 2 };
const DESK = { fokus: [30, 88], besar: 1.9 };

// One word nobody says, large behind the head: the news before the sentence.
inFront(0, said("video"));
text("#back", [["h", "new", { size: 440, tulis: -1 }]], { y: 520, a: 0, b: said("video") - 0.06, cls: "timbul" });
text("#front", [["c", "because we're adding"]], { y: 250, b: said("video") - 0.06, cls: "ink" });
const course = said("AI photoshoot") - 0.06;
{
  const a = said("video") - 0.06;
  text("#front", [["h", "video", { dx: -130, size: 190 }], ["h", "tutorials", { size: 190 }]], { y: 236, a, b: course, cls: "ink", potong: true });
  const play = el("#front", "mv ic isi-aksen pendar", "left:690px;top:240px;width:170px;height:170px;border-radius:50%", icon(PLAY, 92));
  show(play, a + 0.1, course);
  pop(play, a + 0.1);
}

{
  const [a, b] = [course, said("the goal") - 0.06];
  const sheet = page(a, b, "aksen");
  text(sheet, [["m", "AI Photoshoot"], ["m", "Masterclass", { size: 160 }]], { y: 250, a, b, potong: true });
  const card = el(sheet, "mv kartu", "left:90px;top:640px;width:900px;height:960px");
  move(card, { y: 800, rotationX: 40, rotation: 6 }, { y: 0, rotationX: 0, rotation: 0 }, a, 0.6);
  el(card, "garis isi-pudar", "left:48px;top:52px;width:260px;height:26px");
  const rows = [[1, FACE], [0.4, DESK], [1.6, HAND], [2.3, FACE]].map(([t, look], i) => {
    const row = el(card, "mv", `left:40px;top:${120 + i * 204}px;width:820px;height:180px`);
    photo(row, t, "left:0;top:0;width:220px;height:172px;border-radius:28px", look);
    if (i) {
      el(row, "garis isi-pudar", `left:262px;top:46px;width:${420 - i * 60}px;height:26px`);
      el(row, "garis isi-pudar", "left:262px;top:96px;width:240px;height:20px");
    }
    move(row, { x: 160, opacity: 0 }, { x: 0, opacity: 1 }, a + 0.12 + i * 0.07, 0.4);
    return row;
  });
  const badge = el(rows[0], "mv isi-aksen pendar ic", "left:262px;top:92px;width:150px;height:60px;border-radius:30px;font-size:34px;font-weight:700", "New");
  badge.dataset.fakta = "bukan: tanda materi baru, dari ucapan 'adding'";
  const title = text(rows[0], [["m", "Video tutorials", { size: 62, lebar: 540, tulis: said("masterclass"), fakta: "bukan: judul pelajaran" }]], { a, b, cls: "ink", potong: true });
  Object.assign(title.style, { top: "10px", left: "262px", width: "540px", alignItems: "flex-start" });
  pop(badge, said("masterclass") + 0.2);
}

{
  const b = said("not just") - 0.06;
  text("#front", [["c", "the goal is to give your clients"], ["m", "the full", { mt: 26, size: 180 }], ["q", "experience", { size: 200, mt: -26 }]], { y: 240, b, cls: "ink", potong: true });
}
// Pictures alone, fanned out and then handed over.
{
  const [a, away, b] = [said("not just") - 0.06, said("handing"), said("you'll know") - 0.06];
  [[0.4, HAND, 130, -9], [1, FACE, 385, 1], [2.3, HAND, 640, 9]].forEach(([t, look, x, r], i) => {
    const card = photo("#front", t, `left:${x}px;top:${i === 1 ? 312 : 344}px;width:300px;height:370px;border-radius:26px;z-index:${i === 1 ? 2 : 1}`, look);
    show(card, a + i * 0.1, b);
    move(card, { y: 320, rotation: r * 4, scale: 0.5, opacity: 0 }, { y: 0, rotation: r, scale: 1, opacity: 1 }, a + i * 0.1, 0.42);
    then(card, { x: 385 - x, rotation: (i - 1) * 4 }, away - 0.5, 0.4, "power3.inOut");
    then(card, { x: 1500 - x, y: 200, rotation: 30, scale: 1.3 }, done("over photos") - 0.2 + (2 - i) * 0.07, 0.4, "power2.in");
  });
  talk("#front", [[["c", "not just pretty images"]], [["c", "so instead of just handing over photos"]]], { y: 240, b, cls: "ink" });
}

const STEPS = [said("consistent") - 0.06, said("stronger") - 0.06, said("and a more") - 0.06];
{
  const [a, b] = [said("you'll know") - 0.06, STEPS[0]];
  text("#front", [["c", "you'll know how to create"]], { y: 240, a, b, cls: "ink", potong: true });
  const three = text("#front", [["h", "3", { size: 520, tulis: a, lebar: 400, fakta: "bukan: jumlah langkah" }]], { y: 290, a, b, cls: "timbul", potong: true });
  Object.assign(three.style, { width: "420px", left: "60px" });
  for (let i = 0; i < 3; i++) {
    const card = el("#front", "mv kartu", `left:450px;top:${326 + i * 142}px;width:520px;height:120px;border-radius:60px`);
    el(card, "nomor isi-aksen", "left:14px;top:14px;width:92px;height:92px;font-size:46px", i + 1);
    el(card, "garis isi-pudar", `left:134px;top:47px;width:${[320, 250, 350][i]}px;height:26px`);
    show(card, a + 0.08 + i * 0.09, b);
    move(card, { x: 420, opacity: 0 }, { x: 0, opacity: 1 }, a + 0.08 + i * 0.09, 0.36);
  }
}
// The three steps, each shown instead of only named.
function step(i, a, b) {
  const sheet = page(a, b, "terang");
  for (let k = 0; k < 3; k++) {
    if (k) el(sheet, `garis ${k <= i ? "isi-aksen" : "isi-pudar"}`, `left:${356 + (k - 1) * 240}px;top:281px;width:128px;height:10px`);
    const dot = el(sheet, `nomor mv ${k <= i ? "isi-aksen pendar" : "isi-pudar"}`, `left:${254 + k * 240}px;top:240px;width:92px;height:92px;font-size:44px`, k + 1);
    if (k === i) move(dot, { scale: 0 }, { scale: 1 }, a + 0.05, 0.34, "back.out(1.8)");
  }
  return sheet;
}
{
  const [a, b] = STEPS;
  const sheet = step(0, a, b);
  text(sheet, [["m", "consistent"], ["m", "branding"]], { y: 384, a, b, cls: "ink", potong: true });
  const odd = ["hue-rotate(160deg) saturate(1.6)", "grayscale(1) contrast(1.4)", "sepia(1) hue-rotate(20deg)", "hue-rotate(280deg) saturate(1.3)"];
  [[1, FACE], [0.4, HAND], [2, DESK], [2.3, FACE]].forEach(([t, look], i) => {
    const card = photo(sheet, t, `left:${150 + (i % 2) * 400}px;top:${700 + (i >> 1) * 420}px;width:380px;height:400px;border-radius:32px`, look);
    const wrong = photo(card, t, "inset:-8px;border-radius:32px;border:0", { ...look, css: `filter:${odd[i]}` });
    move(card, { y: 200, rotation: 14 - i * 9, scale: 0.7 }, { y: 0, rotation: [-4, 3, 3, -3][i], scale: 1 }, a + i * 0.04, 0.4);
    const turn = said("branding") + i * 0.05;
    then(card, { rotation: 0 }, turn, 0.34, "power3.inOut");
    move(wrong, { clipPath: "inset(0% 0% 0% 0%)" }, { clipPath: "inset(0% 0% 0% 100%)" }, turn, 0.36, "power2.inOut");
  });
}
{
  const [, a, b] = STEPS;
  const sheet = step(1, a, b);
  text(sheet, [["m", "stronger"], ["m", "visuals"]], { y: 384, a, b, cls: "ink", potong: true });
  const after = photo(sheet, 1, "left:170px;top:700px;width:740px;height:900px", { fokus: [50, 40], besar: 1.2 });
  const before = photo(after, 1, "inset:-8px;border:0", { fokus: [50, 40], besar: 1.2, css: "filter:saturate(.2) contrast(.65) brightness(.95)" });
  move(after, { y: 200, rotationY: 30 }, { y: 0, rotationY: 0 }, a, 0.45);
  move(before, { clipPath: "inset(0% 8% 0% 0%)" }, { clipPath: "inset(0% 90% 0% 0%)" }, a + 0.3, 0.8, "power2.inOut");
  const bar = el(after, "mv pendar", "left:0;top:0;width:10px;height:900px;background:linear-gradient(var(--terang1),var(--terang2))");
  move(bar, { x: 676 }, { x: 70 }, a + 0.3, 0.8, "power2.inOut");
}
{
  const a = STEPS[2];
  const sheet = step(2, a, END);
  text(sheet, [["c", "and a more", { mt: 0 }], ["m", "professional", { mt: 16 }], ["m", "final product"]], { y: 364, a, cls: "ink" });
  const inside = '<div class="mv" style="inset:16px;border-radius:52px;background:linear-gradient(160deg,var(--kertas1),var(--kertas2));overflow:hidden"></div>';
  const phone = box3d(sheet, 310, 760, 460, 900, 46, { depan: inside });
  // Flat sides would stick out at the round corners, so the body is a stack of round slabs.
  phone.querySelectorAll(".kanan, .kiri, .atas, .bawah").forEach((side) => side.remove());
  for (let z = -20; z < 23; z += 4) el(phone, "muka", `width:460px;height:900px;transform:translateZ(${z}px)`);
  for (const face of phone.children) Object.assign(face.style, { borderRadius: "68px", background: "linear-gradient(150deg,var(--gelap1),var(--gelap2))" });
  const glass = phone.querySelector(".depan > .mv");
  photo(glass, 1, "left:18px;top:18px;width:392px;height:470px;border-radius:38px;border:0", FACE);
  [HAND, DESK, FACE].forEach((look, i) => {
    const small = photo(glass, 0.4 + i, `left:${18 + i * 134}px;top:510px;width:124px;height:150px;border-radius:22px;border:0`, look);
    move(small, { y: 200, opacity: 0 }, { y: 0, opacity: 1 }, a + 0.5 + i * 0.09, 0.36);
  });
  const button = el(glass, "mv isi-aksen pendar", "left:58px;top:716px;width:312px;height:92px;border-radius:46px");
  pop(button, said("final"));
  move(phone, { rotationY: -70, rotationX: 14, y: 500 }, { rotationY: -20, rotationX: 5, y: 0 }, a, 0.6);
  then(phone, { rotationY: 14, rotationX: 0 }, a + 0.6, END - a - 0.6, "sine.inOut");
}
