// 每個鍵換力度層時音量會不會跳(不讀錄音,只讀 samples-fix.tsv)。用法:node layers.mjs <輸出資料夾>
// 層內音量照 compactVelocity(各八度的層差)平滑,某個鍵自己的層差跟表不同時,跨過那個力度就會跳「實際 − 表」dB
import fs from "node:fs"; import path from "node:path"; import { fileURLToPath } from "node:url";
const dir = path.resolve(process.argv[2]), html = fs.readFileSync(path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../../../index.html"), "utf8");
const table = Function("return " + /const compactVelocity = (\[[\s\S]*?\n\]);/.exec(html)[1])();
const [h, ...t] = fs.readFileSync(path.join(dir, "samples-fix.tsv"), "utf8").trim().split("\n").map(l => l.split("\t")), S = t.map(l => Object.fromEntries(l.map((v, i) => [h[i], +v])));
const at = new Map(S.map(s => [s.key + "," + s.ped + "," + s.hi, s])), med = a => { a = [...a].sort((x, y) => x - y); return a.length ? a[a.length >> 1] : NaN; }, out = ["key\tped\tlayer\tr1\tkl\tbright"];
table.forEach((T, p) => {
  const J = [];
  for (let k = 21; k <= 108; k++) for (let i = 0; i + 1 < T.hi.length; i++) {
    const a = at.get([k, p, T.hi[i]].join()), b = at.get([k, p, T.hi[i + 1]].join()); if (!a || !b) continue;
    const o = Math.max(0, (k - 24) / 12), q = Math.floor(o), st = T.steps[q][i] + (T.steps[Math.ceil(o)][i] - T.steps[q][i]) * (o - q);
    const near = []; for (let d = -9; d <= 9; d++) { const x = at.get([k + d, p, T.hi[i]].join()), y = at.get([k + d, p, T.hi[i + 1]].join()); if (x && y) near.push(y.bright - x.bright); }
    J.push({ k, i, r1: b.r1 - a.r1 - st, kl: b.kl - a.kl - st, br: b.bright - a.bright - med(near) }); out.push([k, p, i, ...[J.at(-1).r1, J.at(-1).kl, J.at(-1).br].map(x => x.toFixed(2))].join("\t"));
  }
  const cnt = (f, l) => J.filter(j => Math.abs(j[f]) > l).length, sd = f => Math.sqrt(J.reduce((s, j) => s + j[f] ** 2, 0) / J.length).toFixed(2);
  console.log(`\n[${p ? "踩" : "不踩"}踏板] ${J.length} 個交界:音量跳 rms ${sd("r1")} dB,> 1.5:${cnt("r1", 1.5)}、> 3:${cnt("r1", 3)};K 加權 rms ${sd("kl")},> 1.5:${cnt("kl", 1.5)}、> 3:${cnt("kl", 3)};亮度跳 rms ${sd("br")},> 3:${cnt("br", 3)}、> 6:${cnt("br", 6)}`);
  console.log("  各交界(層 i→i+1)音量跳 rms:" + T.hi.slice(0, -1).map((v, i) => { const q = J.filter(j => j.i === i); return `${v}:${Math.sqrt(q.reduce((s, j) => s + j.r1 ** 2, 0) / q.length).toFixed(1)}`; }).join(" "));
  console.log("  最大 30 個(鍵/力度:音量跳、K 加權跳):" + J.sort((a, b) => Math.abs(b.r1) - Math.abs(a.r1)).slice(0, 30).map(j => `${j.k}/${T.hi[j.i]}:${j.r1.toFixed(1)},${j.kl.toFixed(1)}`).join("  "));
});
fs.writeFileSync(path.join(dir, "layers.tsv"), out.join("\n"));
