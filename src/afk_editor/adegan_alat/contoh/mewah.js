// Elegant and exclusive: engraved gold over the dynamic look, whose big words stay on the footage.
// The pages carry their own words; everything else is a drawing next to the speaker.
const gold = (paths, css = "", box = "0 0 1080 1920", size = [1080, 1920]) => `<svg class="emas" width="${size[0]}" height="${size[1]}" viewBox="${box}" style="${css}">${paths}</svg>`;

// 1. Time is running out.
{
  const b = said("welcome") - 0.05;
  const clock = el("#front", "mv kaca", "left:60px;top:1190px;width:380px;height:380px;border-radius:50%");
  el(clock, "bingkai", "border-radius:50%");
  const marks = Array.from({ length: 12 }, (_, i) => `<path d="M0-152V${i % 3 ? -138 : -124}" transform="rotate(${i * 30})"/>`).join("");
  el(clock, "", "position:absolute;inset:0", gold(marks, "", "-190 -190 380 380", [380, 380]));
  for (const [size, wide, from, to] of [[88, 12, -62, 6], [128, 7, 20, 760]]) {
    const hand = el(clock, "mv isi-aksen", `left:${190 - wide / 2}px;top:${190 - size}px;width:${wide}px;height:${size}px;border-radius:${wide}px;transform-origin:50% 100%`);
    move(hand, { rotation: from }, { rotation: to }, 0, b, "power1.in");
  }
  show(clock, 0, b);
  move(clock, { scale: 0.9, rotationY: 40 }, { scale: 1, rotationY: 0 }, 0, 0.6);
  then(clock, { x: -560 }, b - 0.32, 0.32, "power3.in");
}

// 2. An engraved street plan where one address lights up.
let streets = "";
for (let i = -3; i < 13; i++) streets += `<path d="M${i * 150}-300C${i * 150 + 60} 500 ${i * 150 - 90} 1200 ${i * 150 + 40} 2300" stroke-width="${i % 4 ? 1.6 : 4}" opacity="${i % 4 ? 0.3 : 0.55}"/><path d="M-400 ${i * 170 + 150}C100 ${i * 170 - 60} 700 ${i * 170 + 140} 1500 ${i * 170 - 120}" stroke-width="${i % 5 ? 1.6 : 4}" opacity="${i % 5 ? 0.3 : 0.55}"/>`;
{
  const [a, b] = [said("our newest") - 0.05, said("this one story") - 0.05];
  const sheet = page(a, b, "gelap");
  const town = el(sheet, "mv", "left:0;top:0;transform-origin:54% 56%", gold(streets));
  move(town, { scale: 1.6, rotation: -9 }, { scale: 1.25, rotation: -4 }, a, 0.9);
  const pin = el(sheet, "mv ic isi-aksen pendar", "left:500px;top:990px;width:150px;height:150px;border-radius:50%;color:var(--gelap2)", icon('<path d="M3 11l9-7 9 7M5.500 9.500V20h13V9.500M10 20v-6h4v6"/>', 86, 1.8));
  pop(pin, said("prosper listing"));
  for (let i = 0; i < 3; i++) {
    const wave = el(sheet, "mv", "left:425px;top:915px;width:300px;height:300px;border-radius:50%;border:3px solid var(--aksen2)");
    tl.fromTo(wave, { scale: 0.3, opacity: 0 }, { keyframes: [{ scale: 0.9, opacity: 0.9 }, { scale: 2.2, opacity: 0 }], duration: 0.8 }, said("prosper listing") + 0.1 + i * 0.14);
  }
  text(sheet, [["c", "our newest", { dx: -130 }], ["h", "Prosper"], ["m", "listing", { dx: 130 }]], { y: 320, a, b, potong: true });
}

// 3. The house draws itself in ink on paper.
{
  const [a, b] = [said("this one story") - 0.05, said("truly shows") - 0.05];
  const sheet = page(a, b, "terang");
  const lines = ["M90 1330H990", "M170 1330V1040M910 1330V1040", "M110 1050L330 860H750L970 1050Z", "M400 860L540 740 680 860", "M470 1330V1120H610V1330", "M230 1110H400V1240H230ZM315 1110V1240M230 1175H400", "M680 1110H850V1240H680ZM765 1110V1240M680 1175H850", "M700 860V770H760V860", "M150 1330C150 1270 210 1270 210 1330M870 1330C870 1270 930 1270 930 1330"];
  const house = el(sheet, "mv", "left:0;top:0;transform-origin:50% 57%", `<svg class="tinta" width="1080" height="1920">${lines.map((d) => `<path data-gambar d="${d}"/>`).join("")}</svg>`);
  draw(house, a, 0.5);
  move(house, { scale: 1.25 }, { scale: 1.02 }, a, 0.7);
  const door = el(sheet, "mv isi-aksen pendar", "left:474px;top:1124px;width:132px;height:204px;transform-origin:50% 100%");
  move(door, { scaleY: 0 }, { scaleY: 1 }, a + 0.3, 0.3);
  text(sheet, [["c", "this", { dx: -260 }], ["h", "one story"], ["c", "home", { dx: 220 }]], { y: 330, a, b, cls: "ink", potong: true });
}

// 4. Beds turn into baths on one engraved panel.
{
  const [a, turn, b] = [said("four bedrooms"), said("three full") - 0.03, done("full bathrooms") + 0.2];
  const BED = "M12 112V74a10 10 0 0110-10h92a10 10 0 0110 10v38M12 96H124M26 64V38a10 10 0 0110-10h64a10 10 0 0110 10V64M40 64V54a5 5 0 015-5h17a5 5 0 015 5V64M69 64V54a5 5 0 015-5h17a5 5 0 015 5V64";
  const TUB = "M8 70H128V78a34 34 0 01-34 34H42A34 34 0 018 78ZM26 70V32a14 14 0 0127-5M44 38l18-10M36 112l-6 12M100 112l6 12";
  const panel = el("#front", "mv kaca", "left:100px;top:1170px;width:880px;height:250px;border-radius:14px;overflow:hidden");
  el(panel, "bingkai", "border-radius:6px");
  show(panel, a, b);
  move(panel, { y: 760, rotationX: 60 }, { y: 0, rotationX: 0 }, a, 0.42, "power4.out");
  sound("angin", a);
  for (let i = 0; i < 4; i++) {
    const [x, spread] = [40 + i * 214, 90 + i * 260];
    const bed = el(panel, "mv", `left:${x}px;top:52px`, gold(`<path d="${BED}"/>`, "", "0 0 136 136", [150, 150]));
    move(bed, { y: 220 }, { y: 0 }, a + 0.12 + i * 0.1, 0.3);
    then(bed, { y: -240 }, turn + i * 0.05, 0.3, "power3.inOut");
    if (i < 3) move(el(panel, "mv", `left:${spread}px;top:52px`, gold(`<path d="${TUB}"/>`, "", "0 0 136 136", [150, 150])), { y: 240 }, { y: 0 }, turn + i * 0.05, 0.3, "power3.inOut");
  }
  then(panel, { y: 860 }, b - 0.24, 0.24, "power3.in");
}

// 5. A line runs from the home to the school.
{
  const [a, b] = [said("the top") - 0.05, said("high schools") - 0.05];
  const sheet = page(a, b, "gelap");
  const town = el(sheet, "mv", "left:0;top:0", gold(streets));
  move(town, { scale: 1.35, x: 120 }, { scale: 1.1, x: -40 }, a, b - a, "none");
  const way = el(sheet, "mv pendar", "left:0;top:0", gold('<path data-gambar d="M250 1450C250 1200 470 1260 520 1110S600 990 760 960" stroke-width="9"/>'));
  draw(way, a + 0.1, 0.7);
  const home = el(sheet, "mv ic isi-aksen", "left:170px;top:1370px;width:160px;height:160px;border-radius:50%;color:var(--gelap2)", icon('<path d="M3 11l9-7 9 7M5.500 9.500V20h13V9.500M10 20v-6h4v6"/>', 90, 1.8));
  pop(home, a + 0.05);
  const school = el(sheet, "mv ic kaca pendar", "left:690px;top:830px;width:260px;height:260px;border-radius:50%;color:var(--aksen1)", icon('<path d="M2.500 9.500L12 5l9.500 4.500L12 14zM6.500 11.800v4.700c3 2.300 8 2.300 11 0v-4.700M21.500 9.500v5.500"/>', 150, 1.4));
  pop(school, a + 0.65);
  text(sheet, [["c", "the", { dx: -300 }], ["h", "top rated"], ["c", "Prosper ISD", { dx: 130 }]], { y: 330, a, b, potong: true });
}

// 6. One golden frame walks through the rooms; the names sit on what the camera shows.
{
  const cuts = FILM.sambungan.filter((t) => t > done("look around") && t < said("contact me") - 0.1);
  const ROOMS = [["Living room", 200, 620, 680, 760], ["Kitchen", 420, 800, 420, 520], ["Fireplace", 480, 840, 420, 420], ["Open kitchen", 180, 760, 720, 520], ["Dining area", 120, 850, 840, 560], ["Wood wall", 120, 360, 640, 600], ["Bedroom", 120, 800, 840, 560], ["Soaking tub", 140, 900, 760, 480]];
  cuts.forEach((a, i) => {
    if (!ROOMS[i]) return;
    const [name, x, y, w, h] = ROOMS[i];
    const b = cuts[i + 1] ?? said("contact me") - 0.1;
    const corners = `M0 70V0H70M${w - 70} 0H${w}V70M${w} ${h - 70}V${h}H${w - 70}M70 ${h}H0V${h - 70}`;
    const frame = el("#front", "mv pendar", `left:${x}px;top:${y}px`, gold(`<path d="${corners}" stroke-width="5"/>`, "", `0 0 ${w} ${h}`, [w, h]));
    show(frame, a, b);
    move(frame, { scale: 1.3, opacity: 0 }, { scale: 1, opacity: 1 }, a, 0.34);
    const tag = el("#front", "mv kaca", `left:${Math.min(x, 560)}px;top:${Math.min(y + h + 34, 1420)}px;width:420px;height:116px;border-radius:8px`);
    el(tag, "bingkai", "inset:8px;border-radius:4px");
    const label = text(tag, [["c", name, { size: 58, lebar: 380, tulis: a + 0.06 }]], { a, b, potong: true });
    label.style.top = "26px";
    show(tag, a, b);
    move(tag, { x: -160, opacity: 0 }, { x: 0, opacity: 1 }, a, 0.32);
  });
}

// 7. The invitation: a date is picked.
{
  const a = said("contact me") - 0.05;
  const card = el("#front", "mv kaca", "left:110px;top:1180px;width:860px;height:300px;border-radius:14px");
  el(card, "bingkai", "border-radius:6px");
  show(card, a);
  move(card, { y: 780, rotationX: 50 }, { y: 0, rotationX: 0 }, a, 0.5, "power4.out");
  let days = '<path data-gambar d="M10 40H250V230H10ZM10 90H250M70 20V60M190 20V60"/>';
  for (let i = 0; i < 12; i++) days += `<circle cx="${45 + (i % 4) * 57}" cy="${122 + (i >> 2) * 36}" r="4"/>`;
  draw(el(card, "", "position:absolute;left:56px;top:28px", gold(days, "", "0 0 260 240", [260, 240])), a + 0.1, 0.45);
  pop(el(card, "mv isi-aksen pendar", "left:193px;top:164px;width:44px;height:44px;border-radius:50%"), said("today"));
  const button = el(card, "mv isi-aksen timbul ic", "left:390px;top:150px;width:410px;height:104px;border-radius:8px;color:var(--gelap2)");
  move(button, { y: 80, opacity: 0 }, { y: 0, opacity: 1 }, a + 0.25, 0.4);
  const tick = el(button, "", "", '<svg width="70" height="70" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.600" stroke-linecap="round"><path data-gambar d="M5 12.500l4.500 4.500L19 7"/></svg>');
  draw(tick, said("showing") + 0.1, 0.34);
  then(button, { scale: 0.92 }, said("showing"), 0.1);
  then(button, { scale: 1 }, said("showing") + 0.1, 0.24, "back.out(2)");
  const line = text(card, [["c", "private showing", { size: 70, lebar: 420 }]], { a: said("private") - 0.06 });
  Object.assign(line.style, { left: "390px", width: "410px", top: "46px" });
}
