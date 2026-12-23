// 伴奏會不會蓋過旋律:每個同時起音比「旋律 − 伴奏總和」,想要的(照力度)和錄音實際的(說明見 README.md)。只印數字。
// 用法:node balance.mjs <音源資料夾> [樂譜]
import { spawnSync } from "node:child_process"; import path from "node:path"; import { fileURLToPath } from "node:url";
const HERE = path.dirname(fileURLToPath(import.meta.url)), [dir, score = path.join(HERE, "ballad.musicxml")] = process.argv.slice(2);
const r = spawnSync(process.execPath, [path.join(HERE, "../render.mjs"), path.resolve(score), "-", "--sfzdir", path.resolve(dir), "--sfz", "300 grand compact.sfz", "--ls", JSON.stringify({ ss_userPianoSpace: "0", ss_userPianoMem: "1" })], { encoding: "utf8", maxBuffer: 1 << 28, env: { ...process.env, PROBE: path.join(HERE, "balance_probe.js") } });
if (r.status) { console.error((r.stderr || "").slice(-2000)); process.exit(1); }
const E = JSON.parse(r.stdout), sum = v => 10 * Math.log10(v.reduce((a, x) => a + 10 ** (x / 10), 0));
for (const e of E) { const M = e.L.filter(x => x[0]), A = e.L.filter(x => !x[0]); e.want = sum(M.map(x => x[4])) - sum(A.map(x => x[4])); e.raw = sum(M.map(x => x[3])) - sum(A.map(x => x[3])); e.now = sum(M.map(x => x[3])) - sum(A.map(x => x[3] + x[5]));
  e.top = Math.max(...M.map(x => x[3])) - Math.max(...A.map(x => x[3] + x[5])); }
const q = (k, p) => { const v = E.map(e => typeof k === "function" ? k(e) : e[k]).sort((a, b) => a - b); return v[Math.min(v.length - 1, Math.floor(v.length * p))].toFixed(1).padStart(6); };
const row = (t, k) => console.log(t.padEnd(26) + [.05, .25, .5, .75, .95].map(p => q(k, p)).join(""));
console.log(`同時起音 ${E.length} 個\n旋律 − 伴奏總和(dB)          p5   p25   p50   p75   p95`);
row("想要的(照力度)", "want"); row("錄音實際,沒有伴奏修正", "raw"); row("錄音實際,現在", "now"); row("現在 − 想要的", e => e.now - e.want); row("旋律 − 最大聲的伴奏音,現在", "top");
console.log("伴奏音比旋律大聲:", E.filter(e => e.top < 0).length, " 大 3 dB 以上:", E.filter(e => e.top < -3).length);
for (const e of [...E].sort((a, b) => (a.now - a.want) - (b.now - b.want)).slice(0, 12)) console.log(`第 ${e.m} 小節 想要 ${e.want.toFixed(1)} 實際 ${e.now.toFixed(1)} | ` + e.L.map(x => `${x[0] ? "旋律" : ""}${x[1]}@${x[2]} ${x[3].toFixed(1)}`).join(" · "));
const by = {}; for (const e of E) for (const x of e.L) (by[x[1]] ??= []).push(x[3] + x[5] - x[4]); const all = Object.values(by).flat().sort((a, b) => a - b), md = all[all.length >> 1], m = v => v.sort((a, b) => a - b)[v.length >> 1] - md;
console.log("每個鍵 實際 − 想要(中位,dB):" + Object.keys(by).map(k => `${k}:${m(by[k]).toFixed(1)}(${by[k].length})`).join(" "));
