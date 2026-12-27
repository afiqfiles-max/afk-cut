// Walking speaker: fat coloured words over the head and small ones on the chest, all riding along.
lower(170);
camera({ potong: ["one of the", "for canada"], kata: ["apply", "which country", "profile", "permanent"] });
const USER = '<circle cx="12" cy="8" r="4.200"/><path d="M4 20.500c.8-4.300 4-6.500 8-6.500s7.200 2.200 8 6.500"/>';
const over = (rows, b, o = {}) => text("#back", rows, { ikut: true, b, ...o });
const chest = (rows, b, o = {}) => text("#near", rows, { ikut: true, b, ...o });
const out = said("let me") - 0.06;
inFront(0, END);

over([["c", "are you", { dx: -220 }], ["h", "confused"]], said("which country") - 0.06, { a: 0 });
chest([["h", "to apply", { warna: 2 }]], said("which country") - 0.06, { sisi: -1 });
{
  const [a, b] = [said("which country"), said("and which") - 0.06];
  heard = FILM.kata.findIndex((w) => w[1] >= a - 0.01);
  over([["c", "which", { dx: -230 }], ["h", "country", { warna: 1 }]], b);
  [[150, 620, 150, "aksen"], [900, 560, 190, "dua"], [170, 930, 120, "terang"]].forEach(([x, y, size, fill], i) => {
    const pin = el("#back", "mv timbul", `left:${x - size / 2}px;top:${y}px`, `<svg width="${size}" height="${size * 1.25}" viewBox="0 0 24 30"><path d="M12 29S2 18.500 2 11.500a10 10 0 0120 0C22 18.500 12 29 12 29z" fill="url(#g-${fill})"/><circle cx="12" cy="11.500" r="4" fill="url(#g-gelap)"/></svg>`);
    show(pin, a + 0.12 + i * 0.1, b);
    move(pin, { y: -560, opacity: 0 }, { y: 0, opacity: 1 }, a + 0.12 + i * 0.1, 0.34, "power3.in");
    sound("letup", a + 0.44 + i * 0.1);
  });
}
over([["c", "and which is", { dx: -30 }], ["h", "better"]], out);
chest([["c", "for your"], ["h", "profile", { warna: 3 }]], out, { sisi: 1 });
{
  const a = said("profile");
  const card = el("#near", "mv kartu", "left:290px;top:1450px;width:500px;height:240px;z-index:2");
  show(card, a, out);
  move(card, { y: 420, rotation: 12, rotationX: 50 }, { y: 0, rotation: -3, rotationX: 0 }, a, 0.42);
  el(card, "mv ic isi-tiga pendar", "left:34px;top:44px;width:152px;height:152px;border-radius:50%", icon(USER, 92, 2));
  [["isi-dua", 0.82], ["isi-aksen", 0.58], ["isi-tiga", 0.94]].forEach(([look, share], i) => {
    el(card, "garis isi-pudar", `left:222px;top:${56 + i * 50}px;width:230px;height:28px`);
    const fill = el(card, `garis mv ${look}`, `left:222px;top:${56 + i * 50}px;width:230px;height:28px;transform-origin:0 50%`);
    move(fill, { scaleX: 0.06 }, { scaleX: share }, a + 0.2 + i * 0.08, 0.4, "power2.inOut");
  });
}
{
  const [a, b] = [out, said("one of the") - 0.06];
  const sheet = page(a, b, "dua");
  text(sheet, [["c", "let me", { size: 170, dx: -170 }], ["c", "help you", { size: 200, dx: -60 }], ["h", "out", { size: 460 }]], { y: 520, a, b, cls: "timbul", potong: true });
}

over([["c", "one of the", { dx: -150 }], ["h", "biggest"], ["c", "reasons", { dx: 170 }]], said("why people") - 0.06);
chest([["c", "why", { dx: -160 }], ["h", "people", { warna: 2 }], ["c", "apply", { dx: 130 }]], said("for permanent") - 0.06, { sisi: -1 });
over([["c", "for", { dx: -260 }], ["h", "permanent", { size: 180 }], ["h", "residency", { size: 180, warna: 1 }], ["c", "visa", { dx: 220 }]], said("for canada") - 0.06);
const LEAF = "M-90 2030l45-863a95 95 0 0 0-111-98l-859 151 116-320a65 65 0 0 0-20-73l-941-762 212-99a65 65 0 0 0 34-79l-186-572 542 115a65 65 0 0 0 73-38l105-247 423 454a65 65 0 0 0 111-57l-204-1052 327 189a65 65 0 0 0 91-27l332-652 332 652a65 65 0 0 0 91 27l327-189-204 1052a65 65 0 0 0 111 57l423-454 105 247a65 65 0 0 0 73 38l542-115-186 572a65 65 0 0 0 34 79l212 99-941 762a65 65 0 0 0-20 73l116 320-859-151a95 95 0 0 0-111 98l45 863z";
{
  const [a, b] = [said("for canada") - 0.06, said("it offers") - 0.06];
  over([["c", "for", { dx: -250 }], ["h", "Canada", { warna: 2 }]], b);
  const leaf = `<div class="mv isi-dua" style="left:0;top:0;width:25%;height:100%"></div><div class="mv isi-dua" style="right:0;top:0;width:25%;height:100%"></div><svg width="220" height="220" viewBox="-2100 -2100 4200 4200" style="position:absolute;left:140px;top:30px"><path d="${LEAF}" fill="url(#g-dua)"/></svg>`;
  const flag = box3d("#near", 290, 1060, 500, 280, 26, { depan: leaf });
  for (const face of flag.children) face.style.background = "linear-gradient(150deg,var(--kertas1),var(--kertas2))";
  show(flag, a + 0.1, b);
  move(flag, { y: 420, rotationY: -120, rotationX: 30 }, { y: 0, rotationY: -20, rotationX: 6 }, a + 0.1, 0.5);
  then(flag, { rotationY: 24 }, a + 0.6, b - a - 0.6, "sine.inOut");
}
over([["c", "it offers", { dx: -170 }], ["h", "benefits"]], said("with the entire") - 0.06);
{
  const a = said("with the entire");
  chest([["c", "with the entire"], ["h", "family", { warna: 2 }]], END, { sisi: 1 });
  [["isi-aksen", 92, 330, 176], ["isi-dua", 812, 330, 176], ["isi-tiga", 250, 180, 136], ["isi-aksen", 694, 180, 136]].forEach(([look, x, y, size], i) => {
    const one = el("#back", `mv ic pendar ${look}`, `left:${x}px;top:${y}px;width:${size}px;height:${size}px;border-radius:50%`, icon(USER, size * 0.6, 2.2));
    const t = a + 0.05 + i * 0.1;
    show(one, t);
    move(one, { x: 450 - x, y: 420, scale: 0.2 }, { x: 0, y: 0, scale: 1 }, t, 0.42);
    then(one, { y: -16 }, t + 0.42, 0.7, "none");
    sound("letup", t + 0.1);
  });
}
