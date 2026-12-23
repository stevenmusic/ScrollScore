// 把 layers.tsv、releases.tsv 縮成幾行數字(×10 取整數),方便貼回來做修正表。只有數字,沒有聲音。用法:node export.mjs <輸出資料夾>
import fs from "node:fs"; import path from "node:path";
const dir = path.resolve(process.argv[2]), rd = f => { const [h, ...t] = fs.readFileSync(path.join(dir, f), "utf8").trim().split("\n").map(l => l.split("\t")); return t.map(l => Object.fromEntries(l.map((v, i) => [h[i], +v]))); };
const L = rd("layers.tsv"), R = rd("releases.tsv"), S = rd("samples-fix.tsv"), n = x => Number.isFinite(x) ? Math.round(x * 10) : "";
for (const p of [0, 1]) for (let k = 21; k <= 108; k++) console.log(`L${p} ${k} ` + Array.from({ length: 11 }, (_, i) => n(L.find(x => x.key === k && x.ped === p && x.layer === i)?.r1)).join(","));
// 放鍵聲:最高力度:最大音量 − 同力度琴音前 1 秒(不踩踏板)
for (const g of [0, 1]) for (let k = 21; k <= 108; k++) {
  const q = R.filter(r => r.relKey === g && k >= r.lokey && k <= r.hikey).sort((a, b) => a.hivel - b.hivel); if (!q.length) continue;
  console.log(`${g ? "K" : "D"} ${k} ` + q.map(r => { const s = S.find(s => s.key === k && s.ped === 0 && r.hivel <= s.hi); return r.hivel + ":" + n(r.top - (s ? s.r1 : NaN)); }).join(" "));
}
