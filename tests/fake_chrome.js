#!/usr/bin/env node
/* Stand-in for Google Chrome, used only by the cloud dry run of run_on_mac.sh (tests/mac_dry_run.py).

Unlike a stub that answers "loaded", it really runs each page: it fetches the HTML from the local
server, loads the page's own scripts and style sheets into jsdom, gives them fetch() and a
localStorage that is kept in the --user-data-dir between runs (as Chrome keeps it), waits for the
page's own check (site/assets/app.js, ?measure=1) and prints the DOM like --dump-dom.

It copies the ways the Mac's Chrome differs from what the page asks for:
- The page gets FAKE_CHROME_INSET px less height than the window (default 87: on the Mac a 900 px
  window gave the page 813 px), so scripts/screens.py has to find the right window height.
- --screenshot writes a PNG of the whole window (FAKE_CHROME_SHOT=window, default) or of the page
  only (=page). The picture is not a drawing of the page: it has a few coloured rows when the page
  shows text and is one flat colour when it shows none, so the blank-page check is exercised.
- Only 127.0.0.1 is reachable: "localhost" fails (it can resolve to ::1 first, and IPv6 is
  blackholed on the Mac), and so does any outside address.
- Script errors are printed to stderr as "Uncaught ...", as Chrome does with --enable-logging=stderr.
FAKE_CHROME_MODE=crash exits 1; =nodom prints an empty document; =noscript loads no script.
FAKE_CHROME_SHOT=none writes no screenshot; FAKE_CHROME_BLANK=1 writes a flat one.
Needs Node 18+ and jsdom (NODE_PATH pointing at a node_modules that holds it).

A simple stand-in layout (FAKE_CHROME_LAYOUT=off turns it off): every drawn text node gets a line
of its own down the page and every element the box around its lines, so nothing drawn overlaps.
Like Chrome, it still gives the content of a closed <details> a place: here the place of that
section's summary, on top of the summary's own text. A page check that measures content nobody can
see therefore finds an "overlap" on the real pages, as Mac round 3 did, while a correct one finds none.

Not copied (only the Mac can check these): Chrome's real layout and drawing. Widths, wrapping,
cut text, the smallest font drawn and real overlaps still come back clean here; broken pictures
are seen only as failed image requests.
*/
"use strict";
const fs = require("fs");
const path = require("path");
const zlib = require("zlib");

function arg(name) {
  const a = process.argv.find((x) => x === "--" + name || x.startsWith("--" + name + "="));
  if (!a) return null;
  return a.includes("=") ? a.slice(a.indexOf("=") + 1) : true;
}
const url = process.argv.slice(2).filter((x) => !x.startsWith("--")).pop();
const mode = process.env.FAKE_CHROME_MODE || "";
if (arg("version")) { console.log("Google Chrome 999.0.0.0 (fake for the cloud dry run)"); process.exit(0); }
if (mode === "crash") { process.stderr.write("fake chrome: crash on purpose\n"); process.exit(1); }
if (!url) { process.stderr.write("fake chrome: no address given\n"); process.exit(1); }

const [W, H] = String(arg("window-size") || "800,600").split(",").map((n) => parseInt(n, 10));
const inset = parseInt(process.env.FAKE_CHROME_INSET || "87", 10);
const pageH = H - inset;
const budget = parseInt(arg("virtual-time-budget") || "0", 10);
const profile = arg("user-data-dir") || null;
const logging = arg("enable-logging") === "stderr";

let jsdom;
try { jsdom = require("jsdom"); } catch (e) { process.stderr.write("fake chrome: jsdom not found (set NODE_PATH)\n"); process.exit(3); }
const { JSDOM, VirtualConsole, ResourceLoader } = jsdom;

// Stand-in layout: one line per drawn text node, one box per element around its lines. Content of a closed
// <details> (all but its summary) gets the summary's place, as Chrome too gives it a place though it is not drawn.
function simpleLayout(win) {
  const R = (left, top, width, height) => ({ left, top, width, height, right: left + width, bottom: top + height, x: left, y: top, toJSON() { return this; } });
  const ZERO = R(0, 0, 0, 0);
  let boxes = null, total = 0;
  const obs = new win.MutationObserver(() => { boxes = null; });
  const skip = new Set(["SCRIPT", "STYLE", "TEMPLATE", "HEAD", "TITLE", "META", "LINK", "NOSCRIPT"]);
  function none(e) {
    if (skip.has(e.tagName) || e.hidden || (e.tagName === "DIALOG" && !e.open)) return true;
    return win.getComputedStyle(e).display === "none";
  }
  function build() {
    boxes = new Map();
    let y = 8;
    const inner = Math.max(100, win.innerWidth - 32);
    function walk(n, ghost) {
      for (const c of n.childNodes) {
        if (c.nodeType === 3) {
          if (!c.nodeValue.trim()) continue;
          if (ghost) boxes.set(c, ghost);
          else { boxes.set(c, R(16, y, Math.min(inner, 7 * c.nodeValue.trim().length + 1), 20)); y += 24; }
        } else if (c.nodeType === 1) {
          if (none(c)) { boxes.set(c, ZERO); continue; }
          const top = y;
          if (ghost) { walk(c, ghost); boxes.set(c, ghost); continue; }
          if (c.tagName === "DETAILS" && !c.open) {
            const sum = c.querySelector(":scope > summary");
            if (sum) { walk({ childNodes: [sum] }, null); }
            const g = sum && boxes.get(sum) || R(16, top, inner, 20);
            if (!sum) y += 24;
            for (const k of c.childNodes) if (k !== sum) walk({ childNodes: [k] }, g);
          } else walk(c, null);
          if (y === top) y += 24;   // an empty element (an input, a picture) still takes a line
          boxes.set(c, R(16, top, inner, y - top - 4));
        }
      }
    }
    if (win.document.body) walk({ childNodes: [win.document.body] }, null);
    total = y + 8;
  }
  function box(n) {
    if (obs.takeRecords().length) boxes = null;
    if (!boxes) build();
    return boxes.get(n) || ZERO;
  }
  obs.observe(win.document, { subtree: true, childList: true, attributes: true, characterData: true });
  win.Element.prototype.getBoundingClientRect = function () { return box(this); };
  // the page's own height and width, for the tall window of the result picture
  const realH = Object.getOwnPropertyDescriptor(win.Element.prototype, "scrollHeight");
  const realW = Object.getOwnPropertyDescriptor(win.Element.prototype, "scrollWidth");
  Object.defineProperty(win.Element.prototype, "scrollHeight", { configurable: true, get() {
    if (this === win.document.documentElement || this === win.document.body) { box(this); return total; }
    return realH && realH.get ? realH.get.call(this) : 0; } });
  Object.defineProperty(win.Element.prototype, "scrollWidth", { configurable: true, get() {
    if (this === win.document.documentElement || this === win.document.body) return win.innerWidth;
    return realW && realW.get ? realW.get.call(this) : 0; } });
  win.Element.prototype.getClientRects = function () { const b = box(this); return b.width || b.height ? [b] : []; };
  win.Range.prototype.getClientRects = function () {
    const n = this.startContainer;
    const b = n.nodeType === 3 ? box(n) : box(n);
    return b.width || b.height ? [b] : [];
  };
}

function allowed(u) {
  const x = new URL(u);
  if (x.hostname !== "127.0.0.1") throw new Error("net::ERR_ADDRESS_UNREACHABLE " + x.hostname + " (only 127.0.0.1 answers here)");
  return x;
}
class Loader extends ResourceLoader {
  fetch(u, options) {
    try { allowed(u); } catch (e) { errlog("Failed to load resource: " + e.message); return null; }
    if (mode === "noscript" && /\.js(\?|$)/.test(u)) return null;
    return super.fetch(u, options);
  }
}
function errlog(s) { if (logging) process.stderr.write("[fake:INFO:CONSOLE] " + s + "\n"); }

const storeFile = profile ? path.join(profile, "fake-local-storage.json") : null;
function loadStore() { try { return JSON.parse(fs.readFileSync(storeFile, "utf8")); } catch (e) { return {}; } }

function png(file, w, h, rows) {
  const line = (rgb) => Buffer.concat([Buffer.from([0]), Buffer.alloc(w * 3, 0).map((_, i) => rgb[i % 3])]);
  const bg = line([250, 248, 244]);
  const lines = [];
  for (let y = 0; y < h; y++) lines.push(rows && y >= 40 && y < 40 + rows * 6 && y % 6 < 3 ? line([30 + (y % 50), 40, 60 + (y % 90)]) : bg);
  const crcTable = Array.from({ length: 256 }, (_, n) => { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; return c >>> 0; });
  const crc = (b) => { let c = 0xffffffff; for (const x of b) c = crcTable[(c ^ x) & 255] ^ (c >>> 8); return (c ^ 0xffffffff) >>> 0; };
  const chunk = (t, d) => { const len = Buffer.alloc(4); len.writeUInt32BE(d.length); const td = Buffer.concat([Buffer.from(t), d]); const c = Buffer.alloc(4); c.writeUInt32BE(crc(td)); return Buffer.concat([len, td, c]); };
  const ihdr = Buffer.alloc(13); ihdr.writeUInt32BE(w, 0); ihdr.writeUInt32BE(h, 4); ihdr[8] = 8; ihdr[9] = 2;
  fs.writeFileSync(file, Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), chunk("IHDR", ihdr),
    chunk("IDAT", zlib.deflateSync(Buffer.concat(lines))), chunk("IEND", Buffer.alloc(0))]));
}

(async function main() {
  let html;
  try {
    const res = await fetch(allowed(url));
    html = await res.text();
  } catch (e) { process.stderr.write("fake chrome: " + e.message + "\n"); process.exit(1); }
  const vc = new VirtualConsole();
  vc.on("jsdomError", (e) => process.stderr.write("[fake:INFO:CONSOLE] \"Uncaught " + (e.detail && e.detail.message || e.message) + "\"\n"));
  vc.on("error", (...a) => errlog(a.map(String).join(" ")));
  const saved = storeFile ? loadStore() : {};
  const origin = new URL(url).origin;
  const dom = new JSDOM(html, {
    url, runScripts: mode === "noscript" ? undefined : "dangerously", resources: new Loader(), pretendToBeVisual: true, virtualConsole: vc,
    beforeParse(window) {
      Object.defineProperty(window, "innerWidth", { value: W, configurable: true });
      Object.defineProperty(window, "innerHeight", { value: pageH, configurable: true });
      for (const [k, v] of Object.entries(saved[origin] || {})) window.localStorage.setItem(k, v);
      window.fetch = (u, opts) => {
        let target;
        try { target = allowed(new URL(u, window.location.href).href); } catch (e) { return Promise.reject(new window.TypeError("Failed to fetch")); }
        return fetch(target, opts);
      };
      if (process.env.FAKE_CHROME_LAYOUT !== "off") simpleLayout(window);
      // what Chrome has and jsdom lacks: scrolling does nothing here (there is no layout)
      window.Element.prototype.scrollIntoView = function () {};
      window.Element.prototype.scrollTo = function () {};
      window.scrollTo = window.scrollBy = function () {};
      window.alert = window.confirm = window.prompt = () => { throw new Error("a dialog opened during page load"); };
      if (window.HTMLDialogElement && !window.HTMLDialogElement.prototype.showModal) {
        window.HTMLDialogElement.prototype.showModal = function () { this.setAttribute("open", ""); };
        window.HTMLDialogElement.prototype.close = function () { this.removeAttribute("open"); };
      }
      // pictures: jsdom loads none, so ask the server for each one through the page's own fetch, which the
      // page check counts; a missing picture shows as a failed request
      new window.MutationObserver((muts) => {
        for (const m of muts) {
          const imgs = m.type === "attributes" ? [m.target] : [...m.addedNodes].flatMap((n) => n.nodeType === 1 ? (n.tagName === "IMG" ? [n] : [...n.querySelectorAll("img")]) : []);
          for (const i of imgs) if (i.tagName === "IMG" && i.getAttribute("src") && !i.getAttribute("src").startsWith("data:") && !i.getAttribute("src").startsWith("blob:")) window.fetch(i.getAttribute("src")).catch(() => {});
        }
      }).observe(window.document, { subtree: true, childList: true, attributes: true, attributeFilter: ["src"] });
    },
  });
  const w = dom.window;
  const measuring = /[?&]measure=1(&|$)/.test(url);
  const limit = Date.now() + Math.max(3000, Math.min(30000, (budget || 2000) * 4));
  await new Promise((resolve) => {
    (function poll() {
      if (measuring && w.document.getElementById("dk-measure")) return resolve();
      if (Date.now() > limit) return resolve();
      setTimeout(poll, measuring ? 50 : 200);
    })();
  });
  if (!measuring) await new Promise((r) => setTimeout(r, Math.min(budget || 1000, 1500)));
  if (storeFile) {
    const all = loadStore();
    const mine = {};
    for (let i = 0; i < w.localStorage.length; i++) { const k = w.localStorage.key(i); mine[k] = w.localStorage.getItem(k); }
    all[origin] = mine;
    fs.mkdirSync(profile, { recursive: true });
    fs.writeFileSync(storeFile, JSON.stringify(all));
  }
  const shot = arg("screenshot");
  if (shot && process.env.FAKE_CHROME_SHOT === "none") process.stderr.write("fake chrome: no screenshot on purpose\n");
  else if (shot) {
    const text = (w.document.body && w.document.body.textContent || "").trim().length;
    const file = shot === true ? "screenshot.png" : shot;
    // with the stand-in layout the coloured rows run as far down as the page's lines do
    const laid = process.env.FAKE_CHROME_LAYOUT !== "off" ? w.document.documentElement.scrollHeight : 0;
    const rows = process.env.FAKE_CHROME_BLANK === "1" || !text ? 0 : laid > 40 ? Math.ceil((laid - 40) / 6) : Math.min(100, Math.ceil(text / 80));
    png(file, W, process.env.FAKE_CHROME_SHOT === "page" ? pageH : H, rows);
    process.stderr.write("Written to file " + file + ".\n");
  }
  if (arg("dump-dom")) process.stdout.write(mode === "nodom" ? "<html><head></head><body></body></html>\n" : dom.serialize() + "\n");
  w.close();
  process.exit(0);
})();
