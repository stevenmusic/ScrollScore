// 逐一量 300 Grand Compact 的琴音錄音(說明見 README.md)。只寫數字,不存任何聲音。
import { chromium } from "playwright";
import http from "node:http"; import fs from "node:fs"; import path from "node:path"; import { fileURLToPath } from "node:url";
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../../..");
const [dir, outDir] = process.argv.slice(2).map(x => path.resolve(x)); fs.mkdirSync(outDir, { recursive: true });
const MIME = { ".html": "text/html", ".js": "text/javascript", ".json": "application/json" };
const srv = http.createServer((q, r) => { const u = decodeURIComponent(q.url.split("?")[0]), base = u.startsWith("/__sfz/") ? dir : ROOT, p = path.join(base, u.startsWith("/__sfz/") ? u.slice(7) : u);
  if (!p.startsWith(base) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) { r.writeHead(404); return r.end(); }
  r.writeHead(200, { "content-type": MIME[path.extname(p)] || "application/octet-stream" }); fs.createReadStream(p).pipe(r); });
await new Promise(r => srv.listen(0, "127.0.0.1", r));
const br = await chromium.launch({ executablePath: process.env.CHROME || undefined }), pg = await br.newPage();
pg.on("pageerror", e => console.error("[pageerror]", e.message));
await pg.route(u => u.hostname !== "127.0.0.1", r => r.abort());
await pg.goto(`http://127.0.0.1:${srv.address().port}/index.html?pro`); await pg.waitForFunction(() => typeof sfzParse === "function");
const list = []; const walk = d => { for (const e of fs.readdirSync(d, { withFileTypes: true })) { const f = path.join(d, e.name); e.isDirectory() ? walk(f) : list.push(path.relative(dir, f).split(path.sep).join("/")); } }; walk(dir);
const n = await pg.evaluate(async list => {
  const url = p => "/__sfz/" + p.split("/").map(encodeURIComponent).join("/");
  const files = new Map(list.map(p => [sfzNormPath(p), { text: () => fetch(url(p)).then(r => r.text()), arrayBuffer: () => fetch(url(p)).then(r => r.arrayBuffer()) }]));
  const main = [...files.keys()].find(k => /300[ _-]?grand[ _-]?compact\.sfz$/.test(k)); if (!main) throw new Error("找不到 300 Grand Compact.sfz");
  const sd = main.split("/").slice(0, -1).join("/"), regs = sfzParse(await sfzLoadText(files.get(main), sd, files), sd), seen = new Set();
  window.__f = files; window.__cc = regs.ccDefault;
  window.__r = regs.filter(r => r.trig === "attack" && !r.onCC && !r.onOther && r.amp > 1e-3 && !r.offset && r.lokey === r.hikey && r.lokey >= 21 && r.lokey <= 108 && userPianoCCMatch(r, { ccDefault: regs.ccDefault }) && !seen.has(r.lokey + "," + r.locc64 + "," + r.lovel) && seen.add(r.lokey + "," + r.locc64 + "," + r.lovel));
  return __r.length;
}, list);
console.error("琴音區域", n);
const rows = []; const t0 = Date.now();
for (let o = 0; o < n; o += 24) {
  rows.push(...await pg.evaluate(async o => {
    const C = new OfflineAudioContext(2, 1, 44100), out = [];
    for (const r of __r.slice(o, o + 24)) {
      const f = __f.get(r.path); if (!f) { out.push({ miss: r.path }); continue; }
      const b = await C.decodeAudioData(await f.arrayBuffer()), sr = b.sampleRate, L = b.getChannelData(0), R = b.getChannelData(Math.min(1, b.numberOfChannels - 1));
      let pk = 0; for (let i = 0; i < L.length; i++) pk = Math.max(pk, Math.abs(L[i]), Math.abs(R[i]));
      let on = 0; while (on < L.length && Math.abs(L[on]) < 0.05 * pk && Math.abs(R[on]) < 0.05 * pk) on++;
      const rms = (a, z) => { let s = 0, c = 0; for (let i = on + Math.round(a * sr); i < Math.min(L.length, on + Math.round(z * sr)); i++) { s += L[i] * L[i] + R[i] * R[i]; c += 2; } return 10 * Math.log10(s / Math.max(1, c) + 1e-20) + 20 * Math.log10(r.amp); };
      const e = toneBands(L, R, sr, Math.max(0, on - 200), 1, 1), f0 = 440 * 2 ** ((r.lokey - 69) / 12), B = USER_PIANO_TONE.bands;
      let hi = 0, all = 0, m = 0, s = 0; B.forEach((q, j) => { const p = e.m[j] + e.s[j]; all += p; if (q > Math.max(1500, 3 * f0)) hi += p; if (q > 200 && q < 3000) { m += e.m[j]; s += e.s[j]; } });
      const d = x => 10 * Math.log10(x + 1e-20);
      out.push({ key: r.lokey, ped: r.locc64 >= 64 ? 1 : 0, lo: r.lovel, hi: r.hivel, center: r.center, tune: r.tune, dur: b.duration, on: on / sr * 1000, pk: d(pk * pk), r25: rms(0, .25), r1: rms(0, 1), r2: rms(1, 2), bright: d(hi) - d(all), side: d(s) - d(m) });
    } return out; }, o));
  if (o % 240 === 0) console.error(o, ((Date.now() - t0) / 1000).toFixed(0) + "s");
}
const table = await pg.evaluate(() => compactVelocity); await br.close(); srv.close();
const miss = rows.filter(r => r.miss), R = rows.filter(r => !r.miss), K = Object.keys(R[0]);
fs.writeFileSync(path.join(outDir, "samples.tsv"), [K.join("\t"), ...R.map(r => K.map(k => typeof r[k] === "number" ? +r[k].toFixed(3) : r[k]).join("\t"))].join("\n"));
const med = a => { a = a.filter(Number.isFinite).sort((x, y) => x - y); return a.length ? (a.length % 2 ? a[a.length >> 1] : (a[a.length / 2 - 1] + a[a.length / 2]) / 2) : NaN; };
const at = new Map(R.map(r => [r.key + "," + r.ped + "," + r.hi, r])), get = (k, p, h) => at.get(k + "," + p + "," + h);
const say = s => console.log(s); say(`量到 ${R.length} 個,缺 ${miss.length} 個`);
table.forEach((T, p) => { say(`\n[${p ? "踩" : "不踩"}踏板] 相鄰層差:實測 − 表(列 = 鍵 24…108)`);
  T.steps.forEach((st, o) => say(String(24 + 12 * o).padStart(4) + " " + st.map((v, i) => { const d = []; for (let k = 24 + 12 * o - 9; k <= 24 + 12 * o + 9; k++) { const a = get(k, p, T.hi[i]), b = get(k, p, T.hi[i + 1]); if (a && b) d.push(b.r1 - a.r1); } return (med(d) - v).toFixed(1).padStart(5); }).join(" "))); });
const outl = (f, lim, name) => { const o = []; for (const r of R) { const nb = []; for (let d = -4; d <= 4; d++) if (d) { const x = get(r.key + d, r.ped, r.hi); if (x) nb.push(x[f]); } const v = r[f] - med(nb); if (nb.length > 3 && Math.abs(v) > lim) o.push([v, r]); }
  o.sort((a, b) => Math.abs(b[0]) - Math.abs(a[0])); say(`\n${name}:跟左右 4 鍵中位數差 > ${lim} 有 ${o.length} 個(最多列 40;鍵/踏板/層上限:差)`); say(o.slice(0, 40).map(([v, r]) => `${r.key}/${r.ped}/${r.hi}:${v.toFixed(1)}`).join("  "));
  const by = {}; for (const [v, r] of o) (by[r.key] ||= []).push(v); say("  同一鍵 6 個以上:" + Object.entries(by).filter(e => e[1].length >= 6).map(([k, a]) => `${k}(${a.length} 個,中位 ${med(a).toFixed(1)})`).join(" ")); };
outl("r1", 3, "音量(前 1 秒 dB)"); outl("r25", 3, "起音音量(前 0.25 秒 dB)"); outl("bright", 4, "亮度(dB)"); outl("on", 8, "起音位置(ms)"); outl("side", 5, "左右差(dB)");
say("\n換層倒退(大力度層反而小聲 > 0.5dB):"); const bad = []; for (const r of R) { const T = table[r.ped].hi, n = T[T.indexOf(r.hi) + 1], b = n && get(r.key, r.ped, n); if (b && b.r1 < r.r1 - .5) bad.push(`${r.key}/${r.ped}/${r.hi}:${(b.r1 - r.r1).toFixed(1)}`); } say(bad.length + " 個 " + bad.slice(0, 40).join("  "));
say("\n踩 − 不踩(各八度中位數):音量 / 亮度 / 1~2 秒"); for (let o = 24; o <= 108; o += 12) { const d = { r1: [], bright: [], r2: [] }; for (let k = o - 6; k < o + 6; k++) for (let i = 0; i < 12; i++) { const a = get(k, 0, table[0].hi[i]), b = get(k, 1, table[1].hi[i]); if (a && b) for (const q in d) d[q].push(b[q] - a[q]); } say(`${o}: ${med(d.r1).toFixed(1)} / ${med(d.bright).toFixed(1)} / ${med(d.r2).toFixed(1)}`); }
say("\n起音位置 ms 中位/最大:" + med(R.map(r => r.on)).toFixed(1) + " / " + Math.max(...R.map(r => r.on)).toFixed(1));
