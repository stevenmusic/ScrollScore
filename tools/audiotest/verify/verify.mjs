// 固定驗收:改完 index.html 後跑一次,跟基準版本(預設 origin/main)比。
// 用法:node tools/audiotest/verify/verify.mjs [--base <git ref>] [--score 檔案]... [--skip-load]
//       node tools/audiotest/verify/verify.mjs --site [--base <git ref>]   (合併後:網站是不是已經換新版)
// 失敗(exit 1)代表:古典或鼓的演奏/聲音設定/取樣變了、快慢不平滑或快的音太趕、載入明顯變慢、網站沒更新、頁面出錯。
import { createRequire } from "node:module";
import { execFileSync } from "node:child_process";
import http from "node:http"; import fs from "node:fs"; import os from "node:os"; import path from "node:path"; import crypto from "node:crypto";
import { fileURLToPath } from "node:url";

const require = createRequire(import.meta.url);
const HERE = path.dirname(fileURLToPath(import.meta.url)), ROOT = path.resolve(HERE, "../../..");
const args = process.argv.slice(2);
const opt = (k, d) => { const i = args.indexOf(k); return i >= 0 ? args[i + 1] : d; };
const BASE = opt("--base", "origin/main");
const git = (...a) => execFileSync("git", ["-C", ROOT, ...a], { maxBuffer: 1 << 28 });
const SITE = "https://stevenmusic.github.io/ScrollScore/index.html";

// 門檻。快慢的數字照 PRODUCT.md;改門檻要有理由。
const LIMIT = {
  reversal: 0.35,      // 速度線來回反向的比例(平滑約 0.2,忽快忽慢約 0.6)
  speedup: 0.05,        // 相鄰兩拍最多忽然加快
  denseFast: 0.04,     // 密的拍子最快比整首中位數快多少
  fastP90: 0.05,       // 快速音相鄰間隔差的 p90
  loadRatio: 1.25, loadSlack: 0.3,   // 載入時間:基準 × 1.25 + 0.3 秒
};

const fails = [];
const check = (ok, name, detail) => { console.log(`${ok ? "通過" : "失敗"}  ${name}${detail ? "  " + detail : ""}`); if (!ok) fails.push(name); };
const sha = s => crypto.createHash("sha256").update(s).digest("hex");

if (args.includes("--site")) {
  // GitHub Pages 合併後要幾分鐘才換版,最多等 8 分鐘。經過代理時用 curl。
  const want = sha(git("show", `${BASE}:index.html`));
  let got = "";
  for (let i = 0; i < 17; i++) {
    try { got = sha(execFileSync("curl", ["-fsSL", `${SITE}?t=${Date.now()}`], { maxBuffer: 1 << 28 })); } catch (e) { got = "讀不到網站"; }
    if (got === want) break;
    if (i < 16) await new Promise(r => setTimeout(r, 30000));
  }
  check(got === want, "網站已更新", got === want ? `跟 ${BASE} 一樣` : `網站跟 ${BASE} 的 index.html 不同`);
  process.exit(fails.length ? 1 : 0);
}

let pw; try { pw = require("playwright"); } catch { pw = createRequire("/opt/node-tools/")("playwright"); }

const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "verify-"));
fs.writeFileSync(path.join(tmp, "index.html"), git("show", `${BASE}:index.html`));
for (const d of ["vendor", "samples", "piano", "drums"]) fs.symlinkSync(path.join(ROOT, d), path.join(tmp, d));

async function serve(root) {
  const MIME = { ".html": "text/html", ".js": "text/javascript", ".json": "application/json" };
  const srv = http.createServer((q, r) => {
    const p = path.join(root, decodeURIComponent(q.url.split("?")[0]));
    if (!p.startsWith(root) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) { r.writeHead(404); return r.end(); }
    r.writeHead(200, { "content-type": MIME[path.extname(p)] || "application/octet-stream" }); fs.createReadStream(p).pipe(r);
  });
  await new Promise(r => srv.listen(0, "127.0.0.1", r));
  return srv;
}
const servers = { base: await serve(tmp), now: await serve(ROOT) };
const browser = await pw.chromium.launch();
const errors = [];

async function open(which, score, { throttle = 0 } = {}) {
  const page = await browser.newPage();
  page.on("pageerror", e => errors.push(`${which} ${path.basename(score)}: ${e.message}`));
  await page.addInitScript(() => { let s = 12345; Math.random = () => (s = (s * 16807) % 2147483647) / 2147483647; });
  await page.route(u => u.hostname !== "127.0.0.1", r => r.abort());
  await page.route(/\.flac$/, r => r.abort());
  await page.goto(`http://127.0.0.1:${servers[which].address().port}/index.html`);
  await page.waitForFunction(() => typeof loadScoreFile === "function");
  if (throttle) { const c = await page.context().newCDPSession(page); await c.send("Emulation.setCPUThrottlingRate", { rate: throttle }); }
  const t0 = Date.now();
  await page.setInputFiles("#fileInput", score);
  await page.waitForFunction(() => typeof events !== "undefined" && events.length > 0 && document.querySelector("#score svg")
    && events.some(e => e.notes.some(n => n.drum || n.pvel != null)), null, { timeout: 180000, polling: 50 });
  const load = (Date.now() - t0) / 1000;
  await page.waitForTimeout(500);
  return { page, load };
}

// 演奏結果:每個音的所有簡單欄位 + 它的時間。聲音設定:全域參數物件。
const dump = page => page.evaluate(() => {
  const flat = (o, pre, out) => {
    for (const [k, v] of Object.entries(o)) {
      if (v == null) continue;
      if (typeof v === "number") out[pre + k] = +v.toFixed(7);
      else if (typeof v === "string" || typeof v === "boolean") out[pre + k] = v;
      else if ((k === "perf" || k === "artic") && typeof v === "object") flat(v, pre + k + ".", out);
    }
    return out;
  };
  const hasDrum = events.some(e => e.notes.some(n => n.drum));
  if (hasDrum) { computeDrumSongDynamics(); computeDrumPerformance(); }
  const notes = [];
  for (const e of events) for (const n of e.notes) {
    const o = flat(n, "", {}); if (n.drum) Object.assign(o, flat(humanizeDrumHit(e, n), "hit.", {}));   // 鼓:實際打出去的力度與時間
    o["@t"] = +e.tWhole.toFixed(7); o["@sec"] = +posToSec(e.tWhole).toFixed(5); notes.push(o);
  }
  const conf = {};
  for (const k of ["MASTER", "PIANO_MASTER", "DRUM_BUS", "DRUM_MASTER", "PIANO_TONE", "PIANO_EQ", "PIANO_WIDTH", "PIANO_HALL", "PIANO_HALL_POP",
    "PIANO_ROOM", "PIANO_SYMPA", "PIANO_VEL_CURVE", "PIANO_LOUD_LIFT", "PIANO_XFADE", "PIANO_GAIN", "REVERB_DEFAULT", "DRUM_XFADE", "BASS_MONO"]) {
    try { conf[k] = JSON.stringify(eval(k)); } catch { conf[k] = "(沒有)"; }
  }
  return { p: classicalProbInfo().p, drum: hasDrum, notes, conf,
    pedal: JSON.stringify([pedalRanges, typeof autoPedalRanges !== "undefined" ? autoPedalRanges : null]) };
});

// 快慢指標(非古典鋼琴、4/4)
const tempo = page => page.evaluate(() => {
  const last = events[events.length - 1].tWhole, end = Math.floor((last - 2) * 4) / 4;   // 曲尾兩小節的漸慢不算
  const beat = [], count = [];
  for (let t = 0; t + 0.25 <= end + 1e-9; t += 0.25) {
    beat.push(posToSec(t + 0.25) - posToSec(t));
    count.push(events.filter(e => e.tWhole >= t - 1e-6 && e.tWhole < t + 0.25 - 1e-6).length);
  }
  let flips = 0, moves = 0, prev = 0, speedup = 0;
  for (let i = 1; i < beat.length; i++) {
    const d = Math.log(beat[i] / beat[i - 1]);
    speedup = Math.max(speedup, beat[i - 1] / beat[i] - 1);
    if (Math.abs(d) < 0.001) continue;
    if (prev) { moves++; if (Math.sign(d) !== prev) flips++; }
    prev = Math.sign(d);
  }
  const med = [...beat].sort((a, b) => a - b)[beat.length >> 1];
  const dense = beat.filter((_, i) => count[i] >= 4);
  const denseFast = dense.length ? med / Math.min(...dense) - 1 : 0;
  // 快速音:右手(音高 ≥ 中央 C)相鄰十六分音符的實際間隔
  const on = events.map(e => { const n = e.notes.filter(n => n.freq >= 261).sort((a, b) => b.freq - a.freq)[0]; return n && { t: e.tWhole, s: posToSec(e.tWhole) + (n.pdt || 0) }; }).filter(Boolean);
  const r = [];
  for (let i = 2; i < on.length; i++) {
    const a = on[i - 2], b = on[i - 1], c = on[i];
    if (Math.abs(b.t - a.t - 0.0625) < 1e-4 && Math.abs(c.t - b.t - 0.0625) < 1e-4) r.push(Math.abs(Math.log((c.s - b.s) / (b.s - a.s))));
  }
  r.sort((a, b) => a - b);
  return { reversal: moves ? flips / moves : 0, speedup, denseFast, fastP90: r.length ? r[Math.floor(r.length * 0.9)] : 0, fastN: r.length, beats: beat.length };
});

const fixtures = [path.join(HERE, "classical.musicxml"), path.join(HERE, "pop.musicxml"),
  ...["ode-to-joy", "drums-rock", "drums-funk"].map(n => path.join(ROOT, "samples", n + ".musicxml"))];
args.forEach((a, i) => { if (a === "--score") fixtures.push(path.resolve(args[i + 1])); });

const changed = git("diff", "--name-only", BASE, "--", "piano", "drums").toString().trim();
check(!changed, "取樣檔沒變(piano/、drums/)", changed.split("\n").slice(0, 5).join(" "));

let confDone = false, frozenSeen = 0, popSeen = 0;
for (const f of fixtures) {
  const name = path.basename(f);
  const a = await open("base", f), b = await open("now", f);
  const [x, y] = [await dump(a.page), await dump(b.page)];
  if (!confDone) {
    const diff = Object.keys(x.conf).filter(k => x.conf[k] !== y.conf[k]);
    check(!diff.length, "聲音設定沒變", diff.join(" "));
    confDone = true;
  }
  if (x.drum || x.p >= 0.5) {
    frozenSeen++;
    let bad = 0; const keys = new Set();
    for (let i = 0; i < Math.max(x.notes.length, y.notes.length); i++) {
      const m = x.notes[i] || {}, n = y.notes[i] || {};
      const d = Object.keys(m).filter(k => m[k] !== n[k]);
      if (d.length) { bad++; d.forEach(k => keys.add(k)); }
    }
    const ped = x.pedal !== y.pedal;
    check(!bad && !ped, `${x.drum ? "鼓" : "古典"}演奏沒變:${name}`, bad || ped ? `${bad} 個音不同(${[...keys].slice(0, 6).join(" ")})${ped ? ",踏板不同" : ""}` : `${x.notes.length} 個音`);
  } else {
    popSeen++;
    const t = await tempo(b.page), t0 = await tempo(a.page);
    const pct = v => (v * 100).toFixed(1) + "%";
    const line = (k, label) => `${label} ${pct(t[k])}(基準 ${pct(t0[k])})`;
    check(t.reversal <= Math.max(LIMIT.reversal, t0.reversal + 0.02), `快慢平滑:${name}`, line("reversal", "反向"));
    check(t.speedup <= Math.max(LIMIT.speedup, t0.speedup + 0.005), `沒有忽然加快:${name}`, line("speedup", "相鄰兩拍最多加快"));
    check(t.denseFast <= Math.max(LIMIT.denseFast, t0.denseFast + 0.005), `密的地方不趕:${name}`, line("denseFast", "比中位數快"));
    if (t.fastN) check(t.fastP90 <= Math.max(LIMIT.fastP90, t0.fastP90 + 0.005), `快速音平均:${name}`, line("fastP90", "相鄰差 p90"));
  }
  await a.page.close(); await b.page.close();
}
check(frozenSeen >= 3 && popSeen >= 1, "驗收樂譜分類正確", `古典/鼓 ${frozenSeen}、非古典 ${popSeen}`);

if (!args.includes("--skip-load")) {
  // CPU 放慢 4 倍的雲端模擬,不是 iPhone 實機;只跟基準版本比相對快慢。
  const f = path.join(HERE, "pop.musicxml"), times = { base: [], now: [] };
  for (let i = 0; i < 3; i++) for (const w of ["base", "now"]) { const o = await open(w, f, { throttle: 4 }); times[w].push(o.load); await o.page.close(); }
  const med = v => [...v].sort((a, b) => a - b)[1], b = med(times.base), n = med(times.now);
  check(n <= b * LIMIT.loadRatio + LIMIT.loadSlack, "載入沒有變慢", `${n.toFixed(1)} 秒(基準 ${b.toFixed(1)} 秒;雲端 CPU 放慢 4 倍,不是 iPhone 實測)`);
}
check(!errors.length, "沒有頁面錯誤", errors.slice(0, 3).join(" | "));

await browser.close(); servers.base.close(); servers.now.close();
fs.rmSync(tmp, { recursive: true, force: true });
console.log(fails.length ? `\n${fails.length} 項失敗` : "\n全部通過");
process.exit(fails.length ? 1 : 0);
