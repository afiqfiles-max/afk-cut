// Records the scene page. In the final render every frame is the average of the moments the
// shutter is open; a draft takes one half-size picture per frame.
import fs from "node:fs";
import { createRequire } from "node:module";
import { pathToFileURL } from "node:url";

const job = JSON.parse(fs.readFileSync(process.argv[2], "utf-8"));
const need = createRequire(job.alat);
const { chromium } = need("playwright");
const sharp = need("sharp");
sharp.concurrency(1);
const { fps, rana, langkah, paling, draf } = job;
const [W, H] = job.ukuran;
const scale = draf ? 0.5 : 1;
const browser = await chromium.launch({
  executablePath: job.browser,
  headless: true,
  args: ["--allow-file-access-from-files"],
});
try {
  const page = await browser.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: scale });
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.goto(pathToFileURL(job.halaman).href);
  await page.evaluate(async (draf) => {
    if (draf) document.documentElement.classList.add("draf");
    await window.SIAP;
  }, draf);
  if (errors.length) throw new Error(errors.join("; "));
  await record(page);
} finally {
  await browser.close();
}

async function record(page) {
  const cuts = await page.evaluate(async (job) => {
    const line = window.__timelines.utama;
    const cover = document.querySelector("#fg");
    const film = document.querySelector("#bg");
    const movers = new Set([film, ...window.CATATAN.ikut.map((id) => document.getElementById(id))]);
    for (const tween of line.getChildren(true, true, false))
      for (const one of tween.targets()) if (one instanceof Element) movers.add(one);
    const list = [...movers];
    // Nothing is returned: a timeline sent back to Node would exhaust the browser's memory.
    window.go = (t) => {
      line.seek(Math.max(t, 0.001), false);
    };
    const seen = (e) => {
      if (!e.checkVisibility({ visibilityProperty: true })) return null;
      for (let q = e; q && q.id !== "utama"; q = q.parentElement)
        if (Number(getComputedStyle(q).opacity) < 0.03) return null;
      const c = e.getBoundingClientRect();
      const out = c.right < 0 || c.left > innerWidth || c.bottom < 0 || c.top > innerHeight;
      if (out) return null;
      const look = getComputedStyle(e);
      // The tip of a line that draws itself moves while its box stays the same.
      const line = e instanceof SVGGeometryElement && look.strokeDasharray !== "none";
      const long = line ? (e.getTotalLength() * e.getScreenCTM().a) / (e.pathLength.baseVal || e.getTotalLength()) : 0;
      const wipe = [...look.clipPath.matchAll(/(-?[\d.]+)(%|px)/g)].slice(0, 8);
      const size = Math.max(c.width, c.height) / 100;
      const edge = Array.from({ length: 8 }, (_, k) => (wipe[k] ? wipe[k][1] * (wipe[k][2] === "%" ? size : 1) : 0));
      return [c.left, c.top, c.right, c.bottom, parseFloat(look.strokeDashoffset) * long || 0, ...edge];
    };
    // How far anything travels while the shutter is open, in pixels.
    window.reach = (from, to) => {
      const looks = [0, 0.5, 1].map((k) => (go(from + (to - from) * k), list.map(seen)));
      let most = 0;
      for (let i = 0; i < list.length; i++)
        for (const j of [0, 1]) {
          const [one, two] = [looks[j][i], looks[j + 1][i]];
          if (one && two) most = Math.max(most, 2 * Math.max(...one.map((v, k) => Math.abs(v - two[k]))));
        }
      return most;
    };
    const load = async (image, source) => {
      if (image.dataset.kini === source) return;
      image.dataset.kini = source;
      image.src = source;
      await image.decode();
    };
    const wall = document.querySelector("#wall");
    const stretch = () => {
      const [y, until] = [Number(wall.dataset.turun), Number(wall.dataset.batas)];
      const pen = wall.getContext("2d");
      const bend = (1 - until / (until + y)) / (until + y);
      const place = (row) => row * (1 - 2 * bend * (until + y) + bend * row);
      const size = film.naturalHeight / innerHeight;
      for (let row = 0; row < wall.height; row += 2) {
        const [a, b] = [place(row), place(row + 2)];
        pen.drawImage(film, 0, a * size, film.naturalWidth, (b - a) * size, 0, row, wall.width, 2);
      }
    };
    window.film = async (i) => {
      await load(film, `film/${job.gambar[i]}.jpg`);
      if (wall) stretch();
      const cutout = job.orang[i];
      if (cutout) await load(cover, cutout);
      cover.style.display = cutout ? "block" : "none";
    };
    for (const still of document.querySelectorAll("img[data-saat]")) {
      const i = Math.min(job.gambar.length - 1, Math.round(still.dataset.saat * job.fps));
      await load(still, `film/${job.gambar[i]}.jpg`);
    }
    return window.CATATAN.potong;
  }, job);
  const cdp = await page.context().newCDPSession(page);
  const grab = async (quality) => {
    await page.evaluate(() => new Promise((ok) => requestAnimationFrame(() => requestAnimationFrame(ok))));
    const shot = await cdp.send("Page.captureScreenshot", { format: "jpeg", quality, optimizeForSpeed: true });
    return Buffer.from(shot.data, "base64");
  };
  // Light adds up linearly, so the average is taken before the display curve.
  const linear = new Float32Array(256).map((_, i) => (i / 255) ** 2.2);
  const back = new Uint8Array(4096).map((_, i) => Math.round(255 * (i / 4095) ** (1 / 2.2)));
  for (const i of job.frame) {
    const target = `${job.tujuan}/${String(i).padStart(5, "0")}.jpg`;
    if (fs.existsSync(target)) continue;
    const part = `${target}.sebagian`;
    const t = i / fps;
    await page.evaluate((i) => window.film(i), i);
    let count = 1;
    let from = t;
    let to = t;
    if (!draf) {
      // The shutter never reaches over a cut, or the old scene would ghost into the new one.
      const c = cuts.findLastIndex((x) => x <= t + 1e-6);
      const low = cuts[c] + 0.0003;
      const high = (cuts[c + 1] ?? Infinity) - 0.0005;
      from = Math.max(low, t - rana / 2);
      to = from + rana;
      if (to > high) [from, to] = [Math.max(low, high - rana), high];
      const travel = await page.evaluate(([a, b]) => window.reach(a, b), [from, to]);
      count = travel < 0.6 ? 1 : Math.min(paling, Math.ceil(travel / langkah) + 1);
    }
    if (count === 1) {
      await page.evaluate((t) => window.go(t), t);
      fs.writeFileSync(part, await grab(draf ? 85 : 95));
    } else {
      const sum = new Float32Array(W * H * 3);
      for (let k = 0; k < count; k++) {
        await page.evaluate((t) => window.go(t), from + ((to - from) * (k + 0.5)) / count);
        const raw = await sharp(await grab(95)).removeAlpha().raw().toBuffer();
        for (let q = 0; q < raw.length; q++) sum[q] += linear[raw[q]];
      }
      const mixed = Buffer.allocUnsafe(sum.length);
      const share = 4095 / count;
      for (let q = 0; q < mixed.length; q++) mixed[q] = back[(sum[q] * share + 0.5) | 0];
      const picture = sharp(mixed, { raw: { width: W, height: H, channels: 3 } });
      fs.writeFileSync(part, await picture.jpeg({ quality: 96, chromaSubsampling: "4:4:4" }).toBuffer());
    }
    // A killed render must not leave half a picture behind (EC-09).
    fs.renameSync(part, target);
  }
}
