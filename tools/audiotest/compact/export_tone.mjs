// samples-fix.tsv → 每個鍵 × 踏板一行:亮度、左右差、響度、1~2 秒音量(12 層中位,×10)。只有數字。用法:node export_tone.mjs <輸出資料夾>
import fs from "node:fs"; import path from "node:path";
const [h, ...t] = fs.readFileSync(path.join(path.resolve(process.argv[2]), "samples-fix.tsv"), "utf8").trim().split("\n").map(l => l.split("\t"));
const S = t.map(l => Object.fromEntries(l.map((v, i) => [h[i], v === "" ? NaN : +v]))), F = ["bright", "side", "r1", "r2", "kl"];
const med = a => { a = a.filter(Number.isFinite).sort((x, y) => x - y); return a.length ? a[a.length >> 1] : NaN; };
console.log("T ped key " + F.join(","));
for (const p of [0, 1]) for (let k = 21; k <= 108; k++) { const q = S.filter(s => s.key === k && s.ped === p); if (q.length) console.log(`T${p} ${k} ` + F.map(f => { const m = med(q.map(s => s[f])); return Number.isFinite(m) ? Math.round(m * 10) : ""; }).join(",")); }
