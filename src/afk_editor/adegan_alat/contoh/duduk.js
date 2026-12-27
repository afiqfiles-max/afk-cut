// Seated speaker: words on the chest, a list that builds up, and one 3D object on two pages.
dim(0.45, 0.75);
camera({ kata: ["Claudius", "full control", "one goal"] });
talk("#near", [
  [["c", "Meet", { dx: -250 }], ["h", "Claudius"]],
  [["m", "an AI that"], ["c", "operated", { dx: 150 }]],
], { y: 1040, a: 0, b: said("a vending") - 0.06 });

// The machine: a solid box whose front is a lit window full of goods.
const GOODS = ["isi-aksen", "isi-tiga", "isi-dua", "isi-aksen"];
function machine(host, x, y) {
  let shelves = "";
  for (let row = 0; row < 4; row++) {
    for (let k = 0; k < 4; k++) {
      const look = `left:${54 + k * 104}px;top:${196 + row * 128}px;width:68px;height:88px;border-radius:${k % 2 ? 30 : 12}px`;
      shelves += `<div class="mv barang ${GOODS[(row + k) % 4]}" style="${look};box-shadow:0 8px 10px rgb(0 0 0 / .3)"></div>`;
    }
    shelves += `<div class="garis isi-pudar" style="left:36px;top:${288 + row * 128}px;width:430px;height:10px"></div>`;
  }
  const front = `
    <div class="mv isi-aksen pendar" style="left:26px;top:30px;width:628px;height:74px;border-radius:18px"></div>
    <div class="mv" style="left:26px;top:150px;width:450px;height:590px;border-radius:24px;background:linear-gradient(160deg,var(--kertas1),var(--kertas2));box-shadow:inset 0 0 40px rgb(0 0 0 / .25)"></div>
    ${shelves}
    <div class="mv kaca" style="left:504px;top:150px;width:150px;height:170px;border-radius:26px">
      <div class="mv isi-aksen mata" style="left:34px;top:44px;width:24px;height:52px;border-radius:12px"></div>
      <div class="mv isi-aksen mata" style="left:92px;top:44px;width:24px;height:52px;border-radius:12px"></div>
    </div>
    ${[0, 1, 2, 3, 4, 5].map((i) => `<div class="mv isi-pudar" style="left:${512 + (i % 3) * 48}px;top:${356 + (i >> 1) * 52}px;width:38px;height:38px;border-radius:10px"></div>`).join("")}
    <div class="mv" style="left:60px;top:800px;width:390px;height:110px;border-radius:20px;background:linear-gradient(var(--gelap2),var(--gelap1));box-shadow:inset 0 10px 20px rgb(0 0 0 / .6)"></div>`;
  el(host, "bayang", `left:${x - 70}px;top:${y + 930}px;width:860px;height:120px`);
  const solid = box3d(host, x, y, 680, 960, 300, { depan: front });
  for (const face of solid.children) face.style.background = face.className.includes("depan") ? "linear-gradient(155deg,var(--gelap1),var(--gelap2))" : "linear-gradient(180deg,var(--tiga2),var(--gelap2))";
  return solid;
}

{
  const [a, b] = [said("a vending") - 0.06, said("at anthropic's") - 0.06];
  const sheet = page(a, b, "terang");
  const band = el(sheet, "mv isi-aksen", "left:-200px;top:900px;width:1480px;height:480px");
  move(band, { scaleX: 0, transformOrigin: "0 50%" }, { scaleX: 1 }, a, 0.4);
  const solid = machine(sheet, 200, 790);
  move(solid, { rotationY: -74, y: 260, scale: 0.88 }, { rotationY: -28, y: 0, scale: 0.88 }, a, 0.55);
  then(solid, { rotationY: -16 }, a + 0.55, b - a - 0.55, "none");
  const drop = solid.querySelectorAll(".barang")[9];
  then(drop, { y: 380, rotation: 50 }, a + 0.95, 0.3, "power2.in");
  sound("letup", a + 1.2);
  text(sheet, [["c", "a", { dx: -300 }], ["h", "vending", { mt: 4 }], ["h", "machine"], ["c", "store", { dx: 250 }]], { y: 230, a, b, cls: "ink", potong: true });
}
talk("#near", [
  [["c", "at", { dx: -290 }], ["h", "Anthropic's"], ["m", "San Francisco"], ["c", "headquarters", { dx: 160 }]],
  [["c", "The AI was given", { dx: -100 }], ["h", "full control"]],
], { y: 1040, b: said("to order") - 0.05 });

// Every task becomes a pill that stays, so the list grows while the speaker sums up.
const TASKS = [
  ["order stock", '<path d="M12 3l8 4.500v9L12 21l-8-4.500v-9z"/><path d="M4 7.500l8 4.500 8-4.500M12 12v9"/>'],
  ["manage inventory", '<rect x="5" y="4" width="14" height="17" rx="2"/><path d="M9 4V2.500h6V4M8.500 10h7M8.500 14h7"/>'],
  ["set prices", '<path d="M3 12V3h9l9 9-9 9z"/><circle cx="8" cy="8" r="1.500"/>'],
  ["sell to employees", '<circle cx="9" cy="8" r="4"/><path d="M2 21c.6-5 3-7 7-7s6.400 2 7 7M16 4.500a4 4 0 010 7M18 14.500c2.500 1 3.600 3 4 6.500"/>'],
];
const out = said("with one") - 0.06;
TASKS.forEach(([name, paths], i) => {
  const at = said(name) - 0.06;
  const pill = el("#near", "mv timbul isi-aksen", `left:190px;top:${1010 + i * 112}px;width:700px;height:98px;border-radius:59px`);
  el(pill, "mv ic", "left:44px;top:17px", icon(paths, 64, 2));
  const line = text(pill, [["c", name, { size: 58, lebar: 520 }]], { a: at, b: out, potong: true });
  Object.assign(line.style, { top: "16px", left: "60px" });
  show(pill, at, out);
  move(pill, { y: 90, scale: 0.8, opacity: 0, rotationX: -60 }, { y: 0, scale: 1, opacity: 1, rotationX: 0 }, at, 0.36, "back.out(1.4)");
  sound("letup", at);
});
text("#near", [["c", "with", { dx: -260 }], ["h", "one goal"]], { y: 1080, b: said("make money") - 0.06, potong: true });

{
  const a = said("make money") - 0.06;
  const sheet = page(a, END, "gelap");
  const glow = el(sheet, "mv pendar", "left:190px;top:760px;width:700px;height:900px;border-radius:50%;background:radial-gradient(closest-side,var(--sinar),transparent);opacity:.5");
  move(glow, { scale: 0.4 }, { scale: 1 }, a, 0.5);
  move(machine(sheet, 200, 780), { rotationY: 40, scale: 0.8 }, { rotationY: 18, scale: 1 }, a, 0.6);
  for (let i = 0; i < 18; i++) {
    const [x, y] = [(i * 397) % 1000 - 20, (i * 541) % 1500 + 60];
    const note = el(sheet, "mv isi-tiga", `left:${x}px;top:${y}px;width:150px;height:76px;border-radius:10px;box-shadow:0 12px 22px rgb(0 0 0 / .4)`);
    el(note, "mv", "left:54px;top:17px;width:42px;height:42px;border-radius:50%;background:linear-gradient(var(--terang1),var(--tiga1))");
    move(note, { y: -900 - (i % 5) * 160, rotation: i * 47, rotationX: 0 }, { y: 120, rotation: i * 47 + 130, rotationX: 300 }, a + (i % 6) * 0.05, 1.3, "power1.out");
  }
  text(sheet, [["c", "make", { dx: -260 }], ["h", "money", { size: 250 }]], { y: 330, a, cls: "pendar" });
}
