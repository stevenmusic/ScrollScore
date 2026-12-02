// 用法:node pop_bar_dump.mjs <pop_cover_to_xml 的輸出目錄> <輸出目錄> <第幾份> <分幾份>:讓 App 彈每份譜,存每小節的樂譜特徵(popBarRaw)與每個音的力度,給 pop_bar_model.py 訓練
import { chromium } from "playwright";
import http from "node:http"; import fs from "node:fs"; import path from "node:path";
const ROOT=process.env.ROOT||path.resolve(path.dirname(new URL(import.meta.url).pathname),"../..");
const server=http.createServer((q,r)=>{const p=path.join(ROOT,decodeURIComponent(q.url.split("?")[0]));if(!fs.existsSync(p)||fs.statSync(p).isDirectory()){r.writeHead(404);return r.end();}r.writeHead(200,{"content-type":p.endsWith(".html")?"text/html":"application/octet-stream"});fs.createReadStream(p).pipe(r);});
await new Promise(r=>server.listen(0,"127.0.0.1",r));
const [dir,outDir,part,nparts]=process.argv.slice(2); fs.mkdirSync(outDir,{recursive:true});

const files=fs.readdirSync(dir).filter(f=>f.endsWith(".musicxml")).sort().filter((f,i)=>i%+nparts===+part);
const b=await chromium.launch(); let pg=null;
async function fresh(){ if(pg) await pg.close(); pg=await b.newPage(); await pg.route(/fonts\.googleapis|fonts\.gstatic|jsdelivr|githubusercontent|\.flac/,r=>r.abort()); await pg.goto(`http://127.0.0.1:${server.address().port}/index.html`); await pg.waitForFunction(()=>typeof loadScoreFile==="function");  }
await fresh(); let k=0;
for (const f of files){
  const out=path.join(outDir,f.replace(".musicxml",".json")); if(fs.existsSync(out)) continue;
  if(++k%15===0) await fresh();
  await pg.evaluate(()=>{window.__prev=typeof events!=="undefined"?events:null;});
  await pg.setInputFiles("#fileInput", path.join(dir,f));
  try { await pg.waitForFunction(()=>events!==window.__prev && events.length>0 && events.some(e=>e.notes.some(n=>n.pvel!=null)),null,{timeout:180000}); } catch(e){ console.log("timeout",f); await fresh(); continue; }
  await pg.waitForTimeout(300);
  const r=await pg.evaluate(()=>{
    const grab=()=>{const o=[];for(const e of events)for(const n of e.notes){if(!n.freq||n.pvel==null)continue;o.push([Math.round(e.tWhole*16),Math.round(freqToMidi(n.freq)),+n.pvel.toFixed(2),n.pmel?1:0]);}return o;};
    return { p: classicalProbInfo().p, notes: grab(), F: popBarRaw() };
  });
  fs.writeFileSync(out,JSON.stringify(r)); console.log("ok",f,r.p.toFixed(2));
}
await b.close(); server.close();
