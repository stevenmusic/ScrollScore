// 量測工具共用:開一個只連本機的瀏覽器頁面,載入 App 與 300 Grand Compact 的 .sfz(window.__f 檔案、window.__regs 區域)
import { chromium } from "playwright";
import http from "node:http"; import fs from "node:fs"; import path from "node:path"; import { fileURLToPath } from "node:url";
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../../..");
export async function boot(dir){
  const MIME = { ".html": "text/html", ".js": "text/javascript", ".json": "application/json" };
  const srv = http.createServer((q, r) => { const u = decodeURIComponent(q.url.split("?")[0]), base = u.startsWith("/__sfz/") ? dir : ROOT, p = path.join(base, u.startsWith("/__sfz/") ? u.slice(7) : u);
    if (!p.startsWith(base) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) { r.writeHead(404); return r.end(); }
    r.writeHead(200, { "content-type": MIME[path.extname(p)] || "application/octet-stream" }); fs.createReadStream(p).pipe(r); });
  await new Promise(r => srv.listen(0, "127.0.0.1", r));
  const br = await chromium.launch({ executablePath: process.env.CHROME || undefined }), pg = await br.newPage();
  pg.on("pageerror", e => console.error("[pageerror]", e.message));
  await pg.route(u => u.hostname !== "127.0.0.1", r => r.abort());
  await pg.goto(`http://127.0.0.1:${srv.address().port}/index.html?pro`); await pg.waitForFunction(() => typeof sfzParse === "function");
  const list = [], walk = d => { for (const e of fs.readdirSync(d, { withFileTypes: true })) { const f = path.join(d, e.name); e.isDirectory() ? walk(f) : list.push(path.relative(dir, f).split(path.sep).join("/")); } }; walk(dir);
  await pg.evaluate(async list => {
    const url = p => "/__sfz/" + p.split("/").map(encodeURIComponent).join("/");
    const files = window.__f = new Map(list.map(p => [sfzNormPath(p), { text: () => fetch(url(p)).then(r => r.text()), arrayBuffer: () => fetch(url(p)).then(r => r.arrayBuffer()) }]));
    const main = [...files.keys()].find(k => /300[ _-]?grand[ _-]?compact\.sfz$/.test(k)); if (!main) throw new Error("找不到 300 Grand Compact.sfz");
    const sd = main.split("/").slice(0, -1).join("/"); window.__regs = sfzParse(await sfzLoadText(files.get(main), sd, files), sd);
  }, list);
  return { pg, close: async () => { await br.close(); srv.close(); } };
}
