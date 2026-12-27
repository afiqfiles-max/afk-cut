// Quiet studio: tiny capitals against very large words, fast cuts between wide and close,
// and one bright page where the price is drawn inside the hour it buys.
dim(0.6, 0.6);
camera({ dekat: 1.24, potong: ["we will", "all in", "no contracts", "all vas"], kata: ["looking", "trained virtual", "bilingual"] });
const price = said("starting");
talk("#front", [
  [["c", "are you"], ["h", "looking"], ["c", "to hire a", { mt: 24 }]],
  [["h", "virtual"], ["h", "assistant"]],
  [["c", "we will hire you a"], ["h", "highly", { mt: 14 }], ["h", "trained"]],
  [["c", "virtual assistant"]],
  [["c", "in your"], ["h", "industry", { mt: 14 }]],
], { y: 1080, a: 0, b: price - 0.06 });

{
  const [a, b] = [price - 0.06, said("all in") - 0.06];
  const sheet = page(a, b, "terang");
  let marks = "";
  for (let i = 0; i < 60; i++) marks += `<path d="M0-372V${i % 5 ? -350 : -330}" stroke-width="${i % 5 ? 3 : 6}" transform="rotate(${i * 6})"/>`;
  const dial = el(sheet, "mv", "left:140px;top:510px;width:800px;height:800px;border-radius:50%;background:linear-gradient(150deg,var(--kertas1),var(--kertas2));box-shadow:0 40px 80px rgb(0 0 0 / .22),inset 0 3px 0 rgb(255 255 255 / .9),inset 0 -20px 50px rgb(0 0 0 / .08)");
  el(dial, "", "", `<svg width="800" height="800" viewBox="-400 -400 800 800" fill="none" stroke="currentColor" stroke-linecap="round" style="color:var(--gelap2)"><g opacity=".4">${marks}</g><path data-gambar d="M0-386A386 386 0 1 1-.1-386" stroke="var(--dua2)" stroke-width="14"/></svg>`);
  move(dial, { scale: 0.7, rotationX: 50, opacity: 0 }, { scale: 1, rotationX: 0, opacity: 1 }, a, 0.5);
  draw(dial, a + 0.35, done("an hour") - a - 0.35);
  const hand = el(dial, "mv pendar isi-dua", "left:380px;top:-6px;width:40px;height:40px;border-radius:50%;transform-origin:20px 406px");
  move(hand, { rotation: 0 }, { rotation: 360 }, a + 0.35, done("an hour") - a - 0.35, "power2.inOut");
  text(sheet, [["c", "starting at just"]], { y: 390, a, b, cls: "ink", potong: true });
  text(sheet, [["h", "$8", { size: 400, tulis: said("eight") }]], { y: 700, a, b, cls: "ink timbul", potong: true });
  text(sheet, [["c", "an hour", { dari: said("eight") }]], { y: 1130, a, b, cls: "ink", potong: true });
}

text("#front", [["h", "all in", { size: 290 }]], { y: 1080, b: said("no fees") - 0.06 });
// What nobody has to pay gets crossed out.
for (const [first, thing, until] of [["no", "fees", "no contracts"], ["no", "contracts", "all vas"]]) {
  const start = said(`${first} ${thing}`);
  const box = text("#front", [["c", first], ["h", thing, { mt: 14 }]], { y: 1110, b: said(until) - 0.06, potong: true });
  const line = el(box, "mv pendar isi-dua", "left:200px;top:156px;width:680px;height:14px;border-radius:7px;transform-origin:0 50%");
  move(line, { scaleX: 0 }, { scaleX: 1 }, done(`${first} ${thing}`, start - 0.05) - 0.1, 0.24, "power3.inOut");
  sound("angin", start + 0.4, 0.6);
}
text("#front", [["c", "all VAs are"], ["h", "bilingual", { mt: 14 }]], { y: 1080, b: END });
