// Measures the text of one composition over time and prints what it saw as JSON.
// The verdicts are made in grafis.py, so every threshold stays in ambang.py.
import { createRequire } from "node:module";
import { pathToFileURL } from "node:url";

const [page_path, browser_path, tools, step, share, letter] = process.argv.slice(2);
const { chromium } = createRequire(tools)("playwright");
const browser = await chromium.launch({ executablePath: browser_path, headless: true, args: ["--allow-file-access-from-files"] });
try {
  const page = await browser.newPage({ viewport: { width: 1920, height: 1920 } });
  const errors = [];
  page.on("pageerror", (e) => errors.push(String(e.message).slice(0, 200)));
  const own = pathToFileURL(page_path).href;
  const assets = own.slice(0, own.lastIndexOf("/") + 1) + "assets/";
  // The scene page keeps its motion beside it, and its fingerprint includes that file.
  const motion = own.slice(0, own.lastIndexOf("/") + 1) + "gerak.js";
  page.on("request", (r) => {
    const url = r.url();
    // Anything else would change the picture without changing the graphic's fingerprint.
    if (url !== own && url !== motion && !url.startsWith(assets) && !/^(data|blob):/.test(url))
      errors.push(`${url.slice(0, 200)} ada di luar assets/. Pindahkan ke sana`);
  });
  await page.addInitScript(() => {
    window.__drawn = new Set();
    for (const kind of [CanvasRenderingContext2D, window.OffscreenCanvasRenderingContext2D]) {
      for (const name of ["fillText", "strokeText"]) {
        const real = kind?.prototype[name];
        if (!real) continue;
        kind.prototype[name] = function (text, ...rest) {
          if (/[\p{L}\d]/u.test(text)) window.__drawn.add(String(text).slice(0, 60));
          return real.call(this, text, ...rest);
        };
      }
    }
  });
  page.on("requestfailed", (r) => errors.push(`tidak termuat: ${r.url().slice(0, 200)}`));
  await page.goto(pathToFileURL(page_path).href, { waitUntil: "load" });
  await page.evaluate(async () => {
    await document.fonts.ready;
    await window.SIAP;
  });
  const seen = await page.evaluate(([step, share, letter]) => {
    const root = document.querySelector("[data-composition-id][data-duration]");
    if (!root) return { salah: "tidak ada elemen data-composition-id dengan data-duration" };
    if (document.querySelector("[data-composition-src]"))
      return { salah: "taruh semua adegan di index.html, tanpa data-composition-src" };
    const timeline = (window.__timelines || {})[root.dataset.compositionId];
    if (!timeline) return { salah: "timeline belum didaftarkan di window.__timelines" };
    const duration = Number(root.dataset.duration);
    const canvas = root.getBoundingClientRect();
    const numbers = new Map();
    const inline = (el) => getComputedStyle(el).display.startsWith("inline");
    // Walked again at every sample, because counters and typed text replace their nodes.
    const blocksNow = () => {
      const owners = new Map();
      const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
      while (walker.nextNode()) {
        const node = walker.currentNode;
        if (!node.data.trim() || node.parentElement.closest("script,style")) continue;
        let owner = node.parentElement;
        while (owner !== root && inline(owner)) owner = owner.parentElement;
        if (!owners.has(owner)) owners.set(owner, []);
        owners.get(owner).push(node);
      }
      return owners;
    };
    const known = [];
    const describe = (el, nodes) => {
      if (!numbers.has(el)) {
        numbers.set(el, known.length);
        const marked = [el, ...nodes.map((x) => x.parentElement)].find((x) => x.closest("[data-fakta]"));
        known.push({
          nomor: known.length,
          fakta: marked ? marked.closest("[data-fakta]").dataset.fakta || "ya" : null,
          tulis: [el, ...nodes.map((x) => x.parentElement)].some((x) => x.closest("[data-tulis]")),
          tumpang: el.closest("[data-boleh-tumpang]")?.dataset.bolehTumpang || null,
          font: getComputedStyle(nodes[0].parentElement).fontFamily,
        });
      }
      return numbers.get(el);
    };
    const strength = (el) => {
      let value = 1;
      for (let x = el; x && x !== document.documentElement; x = x.parentElement) {
        const style = getComputedStyle(x);
        if (style.display === "none" || style.visibility === "hidden") return 0;
        value *= Number(style.opacity);
      }
      return value;
    };
    // Hit testing honours masks and clip-path, so every element has to take part in it.
    const all = document.createElement("style");
    all.textContent = "* { pointer-events: auto !important; }";
    document.head.append(all);
    const pen = document.createElement("canvas").getContext("2d");
    const cased = (node) => {
      const kind = getComputedStyle(node.parentElement).textTransform;
      if (kind === "uppercase") return node.data.toUpperCase();
      if (kind === "lowercase") return node.data.toLowerCase();
      if (kind === "capitalize") return node.data.replace(/(^|\s)(\S)/g, (_, a, b) => a + b.toUpperCase());
      return node.data;
    };
    // A line box includes leading, so the letters themselves are measured.
    const inkOf = (node, box, text = cased(node).trim()) => {
      const style = getComputedStyle(node.parentElement);
      pen.font = `${style.fontStyle} ${style.fontWeight} ${style.fontSize} ${style.fontFamily}`;
      const m = pen.measureText(text);
      const scale = box.height / (m.fontBoundingBoxAscent + m.fontBoundingBoxDescent);
      const line = box.top + m.fontBoundingBoxAscent * scale;
      return [box.left, line - m.actualBoundingBoxAscent * scale, box.right, line + m.actualBoundingBoxDescent * scale];
    };
    // Every letter on its own, because a descender may hang between two letters below it.
    const lettersOf = (node) => {
      const found = [];
      const text = cased(node);
      const range = document.createRange();
      for (let i = 0; i < node.data.length; i++) {
        if (!node.data[i].trim()) continue;
        range.setStart(node, i);
        range.setEnd(node, i + 1);
        const box = range.getBoundingClientRect();
        if (box.width >= 1 && box.height >= 1) found.push(inkOf(node, box, text[i] ?? node.data[i]));
      }
      return found;
    };
    const cutBy = (el, x, y) => {
      for (let p = el; p && p !== root.parentElement; p = p.parentElement) {
        const style = getComputedStyle(p);
        if (style.overflowX === "visible" && style.overflowY === "visible") continue;
        const e = p.getBoundingClientRect();
        if (x < e.left || x > e.right || y < e.top || y > e.bottom) return true;
      }
      return false;
    };
    // The box around tilted text has empty corners that belong to nothing.
    const tilted = (el) => {
      for (let x = el; x && x !== root.parentElement; x = x.parentElement) {
        const style = getComputedStyle(x);
        const m = style.transform === "none" ? null : new DOMMatrix(style.transform);
        if ((m && (Math.abs(m.b) > 0.01 || Math.abs(m.c) > 0.01)) || !/^(none|0deg)$/.test(style.rotate)) return true;
      }
      return false;
    };
    // Grain and vignettes lie over everything but are mostly transparent.
    const alphaAt = (el, x, y) => {
      const box = el.getBoundingClientRect();
      const wide = el.naturalWidth || el.videoWidth || el.width;
      const tall = el.naturalHeight || el.videoHeight || el.height;
      try {
        pen.clearRect(0, 0, 1, 1);
        pen.drawImage(el, ((x - box.left) / box.width) * wide, ((y - box.top) / box.height) * tall, 1, 1, 0, 0, 1, 1);
        return pen.getImageData(0, 0, 1, 1).data[3] / 255;
      } catch {
        return 1;
      }
    };
    // A wipe that is still travelling is about to uncover the text.
    const resting = new Map();
    let moment = 0;
    const rests = (el) => {
      const box = el.getBoundingClientRect();
      const now = [box.left, box.top, box.right, box.bottom];
      const old = resting.get(el);
      if (old?.moment === moment) return old.still;
      const still = !old || (old.moment === moment - 1 && now.every((v, k) => Math.abs(v - old.now[k]) <= 0.01 * canvas.width));
      resting.set(el, { moment, now, still });
      return still;
    };
    const solid = (el, x, y) => {
      const style = getComputedStyle(el);
      if (strength(el) < 0.8 || !rests(el)) return false;
      if (/^(img|video|canvas)$/i.test(el.tagName)) return alphaAt(el, x, y) > 0.8;
      if (/^(rect|circle|path|ellipse|polygon)$/i.test(el.tagName))
        return style.fill !== "none" && Number(style.fillOpacity) > 0.8;
      const alpha = style.backgroundColor.match(/rgba?\(([^)]+)\)/)?.[1].split(/[ ,/]+/)[3];
      return alpha === undefined ? style.backgroundColor.startsWith("rgb") : Number(alpha) > 0.8;
    };
    // Share of points on the letters that nothing cuts away or covers.
    const shownAt = (node, [left, top, right, bottom]) => {
      const slanted = tilted(node.parentElement);
      let seen = 0;
      let asked = 0;
      for (const v of [0.12, 0.5, 0.88])
        for (let i = 0; i < 8; i++) {
          const x = left + ((i + 0.5) / 8) * (right - left);
          const y = top + v * (bottom - top);
          if (x < 0 || y < 0 || x >= innerWidth || y >= innerHeight) continue;
          const inside = [...node.parentElement.getClientRects()].some(
            (e) => x >= e.left && x <= e.right && y >= e.top && y <= e.bottom,
          );
          // Letters may hang out of a tight line; only a mask can cut them there.
          if (!inside && !cutBy(node.parentElement, x, y)) continue;
          if (slanted && !document.elementsFromPoint(x, y).some((e) => node.parentElement.contains(e))) continue;
          asked++;
          const stack = document.elementsFromPoint(x, y);
          const own = stack.findIndex((e) => node.parentElement.contains(e));
          if (own >= 0 && !stack.slice(0, own).some((e) => !e.contains(node) && solid(e, x, y))) seen++;
        }
      return asked ? seen / asked : 1;
    };
    // One plain colour over a large shape or a big word, and whether anything has depth or light.
    const flat = new Map();
    let depth = false;
    const light = (colour) => Math.max(...(colour.match(/[\d.]+/g) || [0]).slice(0, 3).map(Number)) > 90;
    const alphaOf = (colour) => Number(colour.match(/rgba?\(([^)]+)\)/)?.[1].split(/[ ,/]+/)[3] ?? 1);
    const judge = (el) => {
      const style = getComputedStyle(el);
      if (/^matrix3d/.test(style.transform)) depth = true;
      // A picture of a solid thing has its depth inside the picture, where styles do not show it.
      if (el.dataset.timbul) depth = true;
      for (const shadow of `${style.filter} ${style.boxShadow} ${style.textShadow}`.match(/rgba?\([^)]+\)( -?[\d.]+px){3}/g) || []) {
        const [x, y, blur] = shadow.match(/-?[\d.]+(?=px)/g).map(Number);
        const glows = blur >= 8 && Math.abs(x) + Math.abs(y) < blur / 2;
        // Several hard copies under each other are the side of a raised shape.
        const raised = blur === 0 && y > 0 && (style.filter.match(/drop-shadow/g) || []).length > 2;
        if (light(shadow) && (glows || raised)) depth = true;
      }
      const box = el.getBoundingClientRect();
      const wide = Math.min(box.right, canvas.right) - Math.max(box.left, canvas.left);
      const tall = Math.min(box.bottom, canvas.bottom) - Math.max(box.top, canvas.top);
      if (wide <= 0 || tall <= 0) return;
      const large = wide * tall >= share * canvas.width * canvas.height;
      const name = `<${el.tagName.toLowerCase()}${el.id ? ` id=${el.id}` : ""}${el.className && typeof el.className === "string" ? ` class="${el.className}"` : ""}>`;
      if (el instanceof SVGGraphicsElement && !(el instanceof SVGSVGElement)) {
        const shape = /^(rect|circle|path|ellipse|polygon)$/i.test(el.tagName);
        if (large && shape && style.fill.startsWith("rgb") && alphaOf(style.fill) * Number(style.fillOpacity) > 0.5) flat.set(name, "bentuk");
        return;
      }
      if (large && style.backgroundImage === "none" && style.backgroundColor.startsWith("rgb") && alphaOf(style.backgroundColor) > 0.5)
        flat.set(name, "bidang");
      const own = [...el.childNodes].some((n) => n.nodeType === 3 && /[\p{L}\d]/u.test(n.data));
      const clipped = [el, el.parentElement].some((e) => /text/.test(getComputedStyle(e).webkitBackgroundClip));
      if (own && !clipped && parseFloat(style.fontSize) >= letter * Math.min(canvas.width, canvas.height))
        flat.set(`'${el.textContent.trim().slice(0, 30)}'`, "teks besar");
    };
    if (root.dataset.afk !== "tembus") judge(document.body);
    const clips = [...document.querySelectorAll(".clip")];
    const samples = [];
    for (let i = 0; i * step < duration - 1e-6; i++) {
      const at = i * step;
      timeline.seek(at, false);
      moment = i;
      for (const clip of clips) {
        const start = Number(clip.dataset.start || 0);
        const length = Number(clip.dataset.duration || duration);
        clip.style.visibility = at >= start - 1e-6 && at < start + length - 1e-6 ? "" : "hidden";
      }
      if (i % 5 === 0) for (const el of [root, ...root.querySelectorAll("*")]) if (el.checkVisibility({ visibilityProperty: true, opacityProperty: true })) judge(el);
      const visible = [];
      for (const [el, nodes] of blocksNow()) {
        const opacity = Math.max(...nodes.map((x) => strength(x.parentElement)));
        if (opacity < 0.05) continue;
        const lines = [];
        const shares = [];
        const letters = [];
        const placed = (ink) => ink.map((v, k) => Math.round((v - (k % 2 ? canvas.top : canvas.left)) * 10) / 10);
        for (const node of nodes) {
          if (strength(node.parentElement) < 0.05) continue;
          const range = document.createRange();
          range.selectNodeContents(node);
          for (const box of range.getClientRects()) {
            if (box.width < 1 || box.height < 1) continue;
            const ink = inkOf(node, box);
            shares.push(shownAt(node, ink));
            lines.push(placed(ink));
          }
          letters.push(...lettersOf(node).map(placed));
        }
        const teks = nodes.map(cased).join(" ").replace(/\s+/g, " ").trim();
        if (lines.length) visible.push({ nomor: describe(el, nodes), teks, kuat: opacity, tampak: Math.min(...shares), baris: lines, huruf: letters });
      }
      samples.push({ detik: Math.round(at * 1000) / 1000, teks: visible });
    }
    const hidden = new Set([...window.__drawn].map((t) => `canvas: ${t}`));
    for (const el of [root, ...root.querySelectorAll("*")])
      for (const part of ["::before", "::after"]) {
        const text = getComputedStyle(el, part).content;
        if (/^["'].*[\p{L}\d]/u.test(text)) hidden.add(`${part}: ${text.slice(1, 60)}`);
      }
    const probe = document.createElement("canvas").getContext("2d");
    const width = (family) => {
      probe.font = `80px ${family}`;
      return probe.measureText("mmmMMMillWQ@0123").width;
    };
    const missing = new Set();
    for (const block of known) {
      const first = block.font.split(",")[0].trim();
      if (/^(sans-serif|serif|monospace|system-ui)$/.test(first)) continue;
      const found = ["monospace", "serif"].some((f) => width(`${first}, ${f}`) !== width(f));
      if (!found) missing.add(first);
    }
    return {
      durasi: duration,
      ukuran: [Number(root.dataset.width), Number(root.dataset.height)],
      jenis: root.dataset.afk || "utuh",
      blok: known,
      polos: [...flat].map(([name, kind]) => `${kind} ${name}`),
      timbul: depth,
      blur: root.dataset.motionBlur || null,
      catatan: window.CATATAN || null,
      font_hilang: [...missing],
      teks_tersembunyi: [...hidden],
      cuplikan: samples,
    };
  }, [step, share, letter].map(Number));
  process.stdout.write(JSON.stringify({ ...seen, galat: errors }));
} finally {
  await browser.close();
}
