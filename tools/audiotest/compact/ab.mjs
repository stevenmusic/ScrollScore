// 不同 git 版本用 300 Grand Compact 彈同一份樂譜,比較聲音(說明見 README.md)
import { spawnSync } from "node:child_process"; import fs from "node:fs"; import path from "node:path"; import { fileURLToPath } from "node:url";
const HERE = path.dirname(fileURLToPath(import.meta.url)), ROOT = path.resolve(HERE, "../../..");
const a = process.argv.slice(2), opt = (k, d) => { const i = a.indexOf("--" + k); return i < 0 ? d : a.splice(i, 2)[1]; };
const sec = opt("sec", "80"), space = opt("space", "0"), [dir, out, revs, score = path.join(HERE, "ballad.musicxml")] = a; fs.mkdirSync(out, { recursive: true });
const git = (...x) => { const r = spawnSync("git", ["-C", ROOT, ...x], { maxBuffer: 1 << 28 }); if (r.status) throw new Error(String(r.stderr)); return r.stdout; };
function wav(f) { const b = fs.readFileSync(f), n = b.readUInt16LE(22), c = [], N = (b.length - 44) / 4 / n; for (let k = 0; k < n; k++) { c[k] = new Float64Array(N); for (let i = 0; i < N; i++) c[k][i] = b.readFloatLE(44 + (i * n + k) * 4); } return c; }
const biq = (x, b0, b1, b2, a1, a2) => { const y = new Float64Array(x.length); let p = 0, q = 0; for (let i = 0; i < x.length; i++) { const v = x[i], o = b0 * v + p; p = b1 * v - a1 * o + q; q = b2 * v - a2 * o; y[i] = o; } return y; };
const kw = x => biq(biq(x, 1.53512485958697, -2.69169618940638, 1.19839281085285, -1.69065929318241, 0.73248077421585), 1, -2, 1, -1.99004745483398, 0.99007225036621);
const bp = (x, f) => { const w = 2 * Math.PI * f / 48000, al = Math.sin(w) / (2 * Math.SQRT2), A = 1 + al, c = -2 * Math.cos(w) / A, d = (1 - al) / A; return biq(biq(x, al / A, 0, -al / A, c, d), al / A, 0, -al / A, c, d); };
const pw = x => { let s = 0; for (const v of x) s += v * v; return s / x.length; }, dB = x => 10 * Math.log10(x + 1e-20), F = [63, 125, 250, 500, 1000, 2000, 4000, 8000];
function stat([L, R]) { const kl = kw(L), kr = kw(R), B = [], H = 4800; for (let i = 0; i + 19200 <= L.length; i += H) { let s = 0; for (let j = i; j < i + 19200; j++) s += kl[j] ** 2 + kr[j] ** 2; B.push(s / 19200); }
  const l = p => -0.691 + dB(p), mean = v => v.reduce((x, y) => x + y, 0) / v.length; let g = B.filter(p => l(p) > -70); g = g.filter(p => l(p) > l(mean(g)) - 10);
  const st = []; for (let i = 0; i + 30 <= B.length; i += 10) st.push(l(mean(B.slice(i, i + 30)))); st.sort((x, y) => x - y);
  const M = L.map((v, i) => (v + R[i]) / 2), S = L.map((v, i) => (v - R[i]) / 2); let pk = 0; for (let i = 0; i < L.length; i++) pk = Math.max(pk, Math.abs(L[i]), Math.abs(R[i]));
  const m = F.map(f => dB(pw(bp(M, f)))), s = F.map(f => dB(pw(bp(S, f)))), tot = dB(pw(M) + pw(S)); return { lufs: l(mean(g)), p10: st[Math.floor(st.length * .1)], p95: st[Math.floor(st.length * .95)], pk: dB(pk * pk), oct: m.map((v, i) => dB(10 ** (v / 10) + 10 ** (s[i] / 10)) - tot), sm: s.map((v, i) => v - m[i]) }; }
const f1 = v => v.map(x => x.toFixed(1).padStart(6)).join(""); let prev = null; const all = {};
console.log("版本      LUFS   p10    p95   峰值 | 各八度相對整體 " + F.join(" ") + " | 左右差/中間 | 跟前一版的差(dB)");
for (const rev of revs.split(",")) {
  const root = path.join(out, "src-" + rev.replace(/\W/g, "_")), w = path.join(out, `${rev.replace(/\W/g, "_")}-s${space}.wav`); fs.mkdirSync(root, { recursive: true });
  for (const f of ["vendor", "piano", "samples"]) if (!fs.existsSync(path.join(root, f))) fs.symlinkSync(path.join(ROOT, f), path.join(root, f), "junction");
  fs.writeFileSync(path.join(root, "index.html"), git("show", rev + ":index.html"));
  const r = spawnSync(process.execPath, [path.join(HERE, "../render.mjs"), path.resolve(score), w, "--root", root, "--sfzdir", dir, "--sfz", "300 grand compact.sfz", "--sec", sec, "--ls", JSON.stringify({ ss_userPianoSpace: space, ss_userPianoMem: "1" })], { encoding: "utf8", maxBuffer: 1 << 28 });
  fs.writeFileSync(w + ".log", r.stderr || ""); if (r.status) { console.log(rev, "失敗\n" + (r.stderr || "").slice(-1500)); continue; }
  const x = wav(w), s = stat(x); let d = ""; if (prev) { const n = Math.min(x[0].length, prev[0].length); let e = 0, p = 0; for (let c = 0; c < 2; c++) for (let i = 0; i < n; i++) { e += (x[c][i] - prev[c][i]) ** 2; p += prev[c][i] ** 2; } d = (dB(e) - dB(p)).toFixed(1); }
  console.log(rev.slice(0, 8).padEnd(9) + f1([s.lufs, s.p10, s.p95, s.pk]) + " |" + f1(s.oct) + " |" + f1(s.sm) + " | " + d); all[rev] = s; prev = x; }
fs.writeFileSync(path.join(out, `ab-s${space}.json`), JSON.stringify(all, null, 1));
