// 用法:node pop_cover_run.mjs <pop_cover_to_xml 的輸出目錄> <輸出目錄> <第幾份> <分幾份>:讓 App 彈每份譜,存每個音的力度(全部規則、一次關一條)與每拍秒數
import { chromium } from "playwright";
import http from "node:http"; import fs from "node:fs"; import path from "node:path";
const ROOT=process.env.ROOT||path.resolve(path.dirname(new URL(import.meta.url).pathname),"../..");
const server=http.createServer((q,r)=>{const p=path.join(ROOT,decodeURIComponent(q.url.split("?")[0]));if(!fs.existsSync(p)||fs.statSync(p).isDirectory()){r.writeHead(404);return r.end();}r.writeHead(200,{"content-type":p.endsWith(".html")?"text/html":"application/octet-stream"});fs.createReadStream(p).pipe(r);});
await new Promise(r=>server.listen(0,"127.0.0.1",r));
const [dir,outDir,part,nparts]=process.argv.slice(2); fs.mkdirSync(outDir,{recursive:true});
const files=fs.readdirSync(dir).filter(f=>f.endsWith(".musicxml")).sort().filter((f,i)=>i%+nparts===+part);
const b=await chromium.launch(); let pg=null;
async function fresh(){ if(pg) await pg.close(); pg=await b.newPage(); await pg.route(/fonts\.googleapis|fonts\.gstatic|jsdelivr|githubusercontent|\.flac/,r=>r.abort()); await pg.goto(`http://127.0.0.1:${server.address().port}/index.html`); await pg.waitForFunction(()=>typeof loadScoreFile==="function"); }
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
    const V={}; const p=classicalProbInfo().p;
    V.full=grab();
    const stub=(names,fn)=>{const sv={};for(const nm of names){sv[nm]=window[nm];window[nm]=fn||function(){};} computePianoDynamics(); const g=grab(); for(const nm of names) window[nm]=sv[nm]; return g;};
    const ab=window.pianoAutoMacro;
    window.pianoAutoMacro=h=>{const r=ab(h);r.macro=r.macro.map(()=>0);return r;}; computePianoDynamics(); V.noTex=grab(); window.pianoAutoMacro=ab;
    V.noHarm=stub(["buildHarmonyPlan"],()=>null);
    {const s=[POP_CLIMAX.lift,POP_CLIMAX.drop];POP_CLIMAX.lift=0;POP_CLIMAX.drop=0;computePianoDynamics();V.noClimax=grab();POP_CLIMAX.lift=s[0];POP_CLIMAX.drop=s[1];}
    V.noCal=stub(["popDynamicsCalibrate"]);
    window.POP_CAL={bar:1,inBar:1}; computePianoDynamics(); V.calBar1=grab(); window.POP_CAL={contour:0.3}; computePianoDynamics(); V.contour03=grab(); window.POP_CAL={contour:1}; computePianoDynamics(); V.contour1=grab(); delete window.POP_CAL;
    for(const nm of ["popBeatProfile","popExposeAccomp","popChordShape","popTouchVariety","popLoudGlide","popAccompSteady","pianoLineNuance","popEndFade","popHandBalance","popRunBeatHeads","popSingleBalance","pianoHandBalance","pianoBassNotHeavy","popMelodyOnTop"]) V["no_"+nm]=stub([nm], nm==="popEndFade"?()=>null:undefined);
    {BAR_GLIDE.on=false;computePianoDynamics();V.noGlide=grab();BAR_GLIDE.on=true;}
    computePianoDynamics();
    const beats=[];const L=events[events.length-1].tWhole+1; for(let t=0;t<=L+1e-9;t+=0.25) beats.push(+posToSec(t).toFixed(4));
    return {p,V,beats};
  });
  fs.writeFileSync(out,JSON.stringify(r)); console.log("ok",f,r.p.toFixed(2));
}
await b.close(); server.close();
