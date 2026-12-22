// 讓 App 彈一批樂譜,存每個音的力度、先後偏移與速度曲線,給 run.py 跟真人比。不改 index.html。
// 用法:node app_dump.mjs <樂譜目錄> <輸出目錄> <第幾份> <分幾份> [--bar-model 檔] [--variants current,clean,nobar] [--features]
//   current = App 現在的樣子;clean = 換成沒看過測試曲的每小節模型(bar_model_clean.json);nobar = 關掉每小節模型
//   --features 另存 popBarRaw(重訓每小節模型用)
import { createRequire } from "node:module";
import http from "node:http"; import fs from "node:fs"; import path from "node:path";
const require = createRequire(import.meta.url);
let pw; try { pw = require("playwright"); } catch { pw = createRequire("/opt/node-tools/")("playwright"); }
const HERE = path.dirname(new URL(import.meta.url).pathname), ROOT = process.env.ROOT || path.resolve(HERE, "../../..");
const args = process.argv.slice(2), opt = k => { const i = args.indexOf(k); return i < 0 ? null : args[i + 1]; };
const [dir, outDir, part, nparts] = args;
const variants = (opt("--variants") || "current").split(","), features = args.includes("--features");
const clean = opt("--bar-model") ? JSON.parse(fs.readFileSync(opt("--bar-model"), "utf8")) : null;
if (variants.includes("clean") && !clean) throw new Error("clean 需要 --bar-model");
fs.mkdirSync(outDir, { recursive: true });
const server = http.createServer((q, r) => { const p = path.join(ROOT, decodeURIComponent(q.url.split("?")[0])); if (!p.startsWith(ROOT) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) { r.writeHead(404); return r.end(); } r.writeHead(200, { "content-type": p.endsWith(".html") ? "text/html" : p.endsWith(".js") ? "text/javascript" : "application/octet-stream" }); fs.createReadStream(p).pipe(r); });
await new Promise(r => server.listen(0, "127.0.0.1", r));
const files = fs.readdirSync(dir).filter(f => f.endsWith(".musicxml")).sort().filter((f, i) => i % +nparts === +part);
const b = await pw.chromium.launch(); let pg = null, failed = 0, k = 0;
async function fresh() {
  if (pg) await pg.close(); pg = await b.newPage();
  await pg.route(/fonts\.googleapis|fonts\.gstatic|jsdelivr|githubusercontent|\.flac/, r => r.abort());
  await pg.goto(`http://127.0.0.1:${server.address().port}/index.html`);
  await pg.waitForFunction(() => typeof loadScoreFile === "function");
}
await fresh();
for (const f of files) {
  const out = path.join(outDir, f.replace(".musicxml", ".json")); if (fs.existsSync(out)) continue;
  if (++k % 15 === 0) await fresh();
  try {
    await pg.evaluate(() => { window.__prev = typeof events !== "undefined" ? events : null; });
    await pg.setInputFiles("#fileInput", path.join(dir, f));
    await pg.waitForFunction(() => events !== window.__prev && events.length > 0 && events.some(e => e.notes.some(n => n.pvel != null)), null, { timeout: 180000 });
    await pg.waitForTimeout(300);
    const r = await pg.evaluate(({ variants, clean, features }) => {
      // [十六分音符位置, 音高, 力度, 是不是 App 認定的旋律, 先後偏移秒]
      const grab = () => { const o = []; for (const e of events) for (const n of e.notes) { if (!n.freq || n.pvel == null) continue; o.push([Math.round(e.tWhole * 16), Math.round(freqToMidi(n.freq)), +n.pvel.toFixed(2), n.pmel ? 1 : 0, +(n.pdt || 0).toFixed(4)]); } return o; };
      const V = {}, F = features ? popBarRaw() : undefined, M = BAR_MODEL_TREES, saved = { init: M.init, trees: M.trees }, on = BAR_MODEL.on;
      for (const v of variants) {
        if (v === "clean") Object.assign(M, clean);
        if (v === "nobar") BAR_MODEL.on = false;
        computePianoDynamics(); V[v] = grab();
        Object.assign(M, saved); BAR_MODEL.on = on;
      }
      computePianoDynamics();
      const beats = [], L = events[events.length - 1].tWhole + 1;
      for (let t = 0; t <= L + 1e-9; t += 0.25) beats.push(+posToSec(t).toFixed(5));
      return { p: classicalProbInfo().p, V, beats, F };
    }, { variants, clean, features });
    fs.writeFileSync(out + ".tmp", JSON.stringify(r)); fs.renameSync(out + ".tmp", out);
  } catch (e) { failed++; console.log("失敗", f, String(e).split("\n")[0]); await fresh(); }
}
await b.close(); server.close();
if (failed) process.exitCode = 1;
