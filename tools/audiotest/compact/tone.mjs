// 每個鍵的音色(照 App 實際播放:左右對齊 + 逐鍵修正之後量)。只印數字,不存聲音。用法:node tone.mjs <音源資料夾> <輸出資料夾> [--raw 不套逐鍵音色修正] [--nofix 只關掉 compactBright;重算 fit_tone.py 要用這個]
// 高頻的界線跟著音高連續移動(1.5 kHz 或 3.5 倍基音),不用半八度頻帶——用頻帶時每 6 個鍵跳一格,會誤判成某些鍵特別暗
// H<踏板> 鍵 12 層的高頻比例;M<踏板> 鍵 12 層中位:高頻, 左右差(250~2500Hz side−mid), 前四泛音對整個音, 1~2 秒與 3~4 秒對前半秒(全部 dB ×10)
import fs from "node:fs"; import path from "node:path"; import { boot } from "./boot.mjs";
const raw = process.argv.includes("--raw"), nofix = raw || process.argv.includes("--nofix"), [dir, out] = process.argv.slice(2).filter(x => !x.startsWith("--")).map(x => path.resolve(x));
fs.mkdirSync(out, { recursive: true });
const { pg, close } = await boot(dir), t0 = Date.now();
const n = await pg.evaluate(() => {
  const seen = new Set();
  window.__r = __regs.filter(r => r.trig === "attack" && !r.onCC && !r.onOther && r.amp > 1e-3 && !r.offset && r.lokey === r.hikey && r.lokey >= 21 && r.lokey <= 108 && userPianoCCMatch(r, { ccDefault: __regs.ccDefault }) && !seen.has([r.lokey, r.locc64, r.lovel].join()) && seen.add([r.lokey, r.locc64, r.lovel].join()));
  return __r.length;
});
const rows = [];
for (let o = 0; o < n; o += 24) {
  rows.push(...await pg.evaluate(async ([o, raw, nofix]) => {
    const C = new OfflineAudioContext(2, 1, 44100), res = [], N = 32768;
    for (const r of __r.slice(o, o + 24)) {
      const f = __f.get(r.path); if (!f) continue;
      const b = await C.decodeAudioData(await f.arrayBuffer()), sr = b.sampleRate, ped = r.locc64 >= 64 ? 1 : 0;
      userBufAlign(b, 1, null); if (!raw) compactKeyTone(b, r.lokey, ped); if (!nofix && typeof compactBright === "function") compactBright(b, r.lokey, ped);
      const L = b.getChannelData(0), R = b.getChannelData(Math.min(1, b.numberOfChannels - 1));
      let pk = 0; for (let i = 0; i < L.length; i++) pk = Math.max(pk, Math.abs(L[i]), Math.abs(R[i]));
      let on = 0; while (on < L.length && Math.abs(L[on]) < .05 * pk && Math.abs(R[on]) < .05 * pk) on++;
      const rms = (a, z) => { let s = 0, c = 0; for (let i = on + Math.round(a * sr); i < Math.min(L.length, on + Math.round(z * sr)); i++) { s += L[i] ** 2 + R[i] ** 2; c++; } return c ? 10 * Math.log10(s / c + 1e-20) : NaN; };
      const spec = g => { const re = new Float64Array(N), im = new Float64Array(N), at = on + Math.round(.02 * sr); for (let i = 0; i < N; i++) re[i] = g(L[at + i] || 0, R[at + i] || 0) * (.5 - .5 * Math.cos(2 * Math.PI * i / N)); toneFFT(re, im); return re.subarray(0, N / 2).map((x, i) => x * x + im[i] * im[i]); };
      const M = spec((a, b) => (a + b) / 2), S = spec((a, b) => (a - b) / 2), f0 = 440 * 2 ** ((r.lokey - 69) / 12), bw = sr / N, fc = Math.max(1500, 3.5 * f0);
      const sum = (P, a, z) => { let s = 0; for (let i = Math.max(1, Math.ceil(a / bw)); i <= z / bw && i < N / 2; i++) s += P[i]; return s; }, d = x => 10 * Math.log10(x + 1e-20);
      const all = sum(M, 20, 2e4) + sum(S, 20, 2e4), a0 = rms(0, .5);
      res.push({ key: r.lokey, ped, hiv: r.hivel, hi: d(sum(M, fc, 2e4) + sum(S, fc, 2e4)) - d(all), side: d(sum(S, 250, 2500)) - d(sum(M, 250, 2500)),
        ...Object.fromEntries([1, 2, 3, 4].map(q => { const w = Math.max(3 * bw, .025 * q * f0); return ["h" + q, d(sum(M, q * f0 - w, q * f0 + w) + sum(S, q * f0 - w, q * f0 + w)) - d(all)]; })), d1: rms(1, 2) - a0, d3: rms(3, 4) - a0 });
    } return res; }, [o, raw, nofix]));
  if (o % 240 === 0) console.error(o + "/" + n, ((Date.now() - t0) / 1000).toFixed(0) + "s");
}
await close();
const K = Object.keys(rows[0]), x10 = v => Number.isFinite(v) ? Math.round(v * 10) : "", med = a => { a = a.filter(Number.isFinite).sort((x, y) => x - y); return a.length ? a[a.length >> 1] : NaN; };
fs.writeFileSync(path.join(out, raw ? "tone-raw.tsv" : nofix ? "tone-nofix.tsv" : "tone.tsv"), [K.join("\t"), ...rows.map(r => K.map(k => +(+r[k]).toFixed(2)).join("\t"))].join("\n"));
for (const p of [0, 1]) for (let k = 21; k <= 108; k++) { const q = rows.filter(r => r.key === k && r.ped === p).sort((a, b) => a.hiv - b.hiv); if (!q.length) continue;
  console.log(`H${p} ${k} ` + q.map(r => x10(r.hi)).join(",")); console.log(`M${p} ${k} ` + ["hi", "side", "h1", "h2", "h3", "h4", "d1", "d3"].map(f => x10(med(q.map(r => r[f])))).join(",")); }
