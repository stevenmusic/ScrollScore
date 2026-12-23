// 放鍵聲(制音器落下、機械聲)跟琴音比多大聲、拖多長(說明見 README.md)。只寫數字,不存任何聲音。
// 用法:node releases.mjs <音源資料夾> <輸出資料夾>(輸出資料夾要先有 samples-fix.tsv 或 samples.tsv)
import fs from "node:fs"; import path from "node:path"; import { boot } from "./boot.mjs";
const [dir, outDir] = process.argv.slice(2).map(x => path.resolve(x));
const { pg, close } = await boot(dir);
const n = await pg.evaluate(() => {
  const U = { ccDefault: __regs.ccDefault }, seen = new Set();
  window.__r = __regs.filter(r => r.trig === "release" && r.swDown == null && !r.onOther && r.amp > 1e-3 && userPianoCCMatch(r, U) && !seen.has(r.path + r.lokey + "," + r.lovel) && seen.add(r.path + r.lokey + "," + r.lovel));
  return __r.length;
});
console.error("放鍵聲區域", n);
const rows = [];
for (let o = 0; o < n; o += 24) rows.push(...await pg.evaluate(async o => {
  const C = new OfflineAudioContext(2, 1, 44100), out = [], d = x => 10 * Math.log10(x + 1e-20);
  for (const r of __r.slice(o, o + 24)) {
    const f = __f.get(r.path); if (!f) { out.push({ miss: r.path }); continue; }
    const b = await C.decodeAudioData(await f.arrayBuffer()), sr = b.sampleRate, L = b.getChannelData(0), R = b.getChannelData(Math.min(1, b.numberOfChannels - 1)), s0 = r.offset | 0;
    const rms = (a, z) => { let s = 0, c = 0; for (let i = s0 + Math.round(a * sr); i < Math.min(L.length, s0 + Math.round(z * sr)); i++) { s += L[i] * L[i] + R[i] * R[i]; c += 2; } return d(s / Math.max(1, c)) + 20 * Math.log10(r.amp); };
    const W = 0.02, env = []; for (let t = 0; t < (L.length - s0) / sr; t += W) env.push(rms(t, t + W));
    const top = Math.max(...env), ti = env.indexOf(top), fall = x => { let i = env.length - 1; while (i > ti && env[i] < top - x) i--; return (i - ti) * W; };
    out.push({ lokey: r.lokey, hikey: r.hikey, lovel: r.lovel, hivel: r.hivel, lo64: r.locc64, hi64: r.hicc64, relKey: r.relKey ? 1 : 0, rt: r.rtDecay, rel: r.release, poly: r.notePoly, vt: r.veltrack, amp: d(r.amp * r.amp), top, tTop: ti * W, r100: rms(0, .1), r500: rms(0, .5), t20: fall(20), t40: fall(40), dur: (L.length - s0) / sr });
  }
  return out; }, o));
await close();
const ok = rows.filter(r => !r.miss), K = Object.keys(ok[0] || {}), num = x => typeof x === "number" ? +x.toFixed(3) : x;
fs.writeFileSync(path.join(outDir, "releases.tsv"), [K.join("\t"), ...ok.map(r => K.map(k => num(r[k])).join("\t"))].join("\n"));
const med = a => { a = a.filter(Number.isFinite).sort((x, y) => x - y); return a.length ? a[a.length >> 1] : NaN; }, F = (x, n = 1) => x.toFixed(n).padStart(6);
const read = f => { const [h, ...t] = fs.readFileSync(f, "utf8").trim().split("\n").map(l => l.split("\t")); return t.map(l => Object.fromEntries(l.map((v, i) => [h[i], +v]))); };
const sf = ["samples-fix.tsv", "samples.tsv"].map(f => path.join(outDir, f)).find(f => fs.existsSync(f)), S = read(sf);
const note = (k, v, p) => S.find(s => s.key === k && s.ped === p && v <= s.hi);
console.log(`放鍵聲 ${ok.length} 個,缺 ${rows.length - ok.length} 個`);
for (const g of [0, 1]) for (const v of [40, 70, 100]) {
  const T = ok.filter(r => r.relKey === g && v >= r.lovel && v <= r.hivel); if (!T.length) continue;
  console.log(`\n${g ? "機械聲" : "制音器聲"} 力度 ${v}:八度  個數  最大音量−琴音前 1 秒  前 0.5 秒−琴音  掉 20dB 秒  掉 40dB 秒(中位)`);
  const all = T.map(r => { const k = Math.round((r.lokey + r.hikey) / 2), s = note(k, v, 0); return s && { k, r, a: r.top - s.r1, b: r.r500 - s.r1 }; }).filter(Boolean);
  for (let o = 24; o <= 108; o += 12) { const q = all.filter(x => x.k >= o - 6 && x.k < o + 6); if (q.length) console.log([o, q.length].map(x => String(x).padStart(4)).join(" ") + F(med(q.map(x => x.a))) + F(med(q.map(x => x.b))) + F(med(q.map(x => x.r.t20)), 2) + F(med(q.map(x => x.r.t40)), 2)); }
  const bad = all.map(x => [x.k, x.a - med(all.filter(y => y !== x && Math.abs(y.k - x.k) <= 4).map(y => y.a))]).filter(x => Math.abs(x[1]) > 4).sort((a, b) => Math.abs(b[1]) - Math.abs(a[1]));
  console.log(`  跟鄰鍵差 > 4 dB:${bad.length} 個 ` + bad.slice(0, 25).map(x => `${x[0]}:${x[1].toFixed(1)}`).join(" "));
}
console.log("\n設定組合(rt_decay / release / note_polyphony / veltrack / CC64 範圍):個數"); { const c = {}; for (const r of ok) { const k = [r.relKey ? "機械" : "制音", r.rt, r.rel, r.poly, r.vt, r.lo64 + "-" + r.hi64].join(" / "); c[k] = (c[k] || 0) + 1; } for (const k in c) console.log(k + ":" + c[k]); }
