// node dump_nn.mjs <list> <variants.json {label:{NN_PERF fields}}> [shard k/n] ; out: nn/<label>/<song>.json
import { chromium } from "playwright";import http from "node:http";import fs from "node:fs";import path from "node:path";
const APP="/home/user/work/app",ROOT=process.env.ROOT||"/home/user/ScrollScore";const [list,vf,sh="0/1"]=process.argv.slice(2),[sk,sn]=sh.split("/").map(Number),VAR=JSON.parse(fs.readFileSync(vf));
const server=http.createServer((q,r)=>{const p=path.join(ROOT,decodeURIComponent(q.url.split("?")[0]));if(!fs.existsSync(p)||fs.statSync(p).isDirectory()){r.writeHead(404);return r.end()}r.writeHead(200,{"content-type":p.endsWith(".html")?"text/html":"application/octet-stream"});fs.createReadStream(p).pipe(r)});
await new Promise(r=>server.listen(0,"127.0.0.1",r));const names=fs.readFileSync(list,"utf8").split("\n").filter(Boolean).filter((_,i)=>i%sn===sk);
const ST=['nnApplyVelocity','popRunBeatHeads','popHandBalance','popMelodyOnTop','popBuildRise','popSectionJoin','popRepeatFloor','popOpenFloor','popQuietFloor','popAccompSteady','popBassTame','applyEnd'];for(const s of ST)fs.mkdirSync(`${APP}/nn/S_${s}`,{recursive:true});
const b=await chromium.launch();let pg=null,errs=[];
async function fresh(){if(pg)await pg.close();pg=await b.newPage();pg.on("pageerror",e=>errs.push(String(e.stack||e)));await pg.route(/fonts\.googleapis|fonts\.gstatic|jsdelivr|githubusercontent|\.flac/,r=>r.abort());await pg.goto(`http://127.0.0.1:${server.address().port}/index.html`);await pg.waitForFunction(()=>typeof loadScoreFile==="function")}
await fresh();let k=0;
for(const name of names){if(++k%10===0)await fresh();errs=[];
  await pg.evaluate(()=>{window.__prev=typeof events!=="undefined"?events:null});await pg.setInputFiles("#fileInput",`${APP}/xml/${name}.musicxml`);
  try{await pg.waitForFunction(()=>events!==window.__prev&&events.length>0&&events.some(e=>e.notes.some(n=>n.pvel!=null)),null,{timeout:180000})}catch(e){console.log("timeout",name,errs.join("|").slice(0,400));await fresh();continue}
  await pg.waitForTimeout(150);
  const r=await pg.evaluate(([VAR,ST])=>{const out={},grab=()=>{const o=[];for(const e of events)for(const n of e.notes){if(!n.freq||n.drum||n.pvel==null)continue;o.push([+e.tWhole.toFixed(6),Math.round(freqToMidi(n.freq)),+n.pvel.toFixed(3),n.pmel?1:0,0])}return o};
    Object.assign(NN_PERF,Object.values(VAR)[0]);nnCache=null;const O={};for(const f of ST){if(!window[f])continue;O[f]=window[f];window[f]=function(...a){const r=O[f].apply(this,a);out['S_'+f]={notes:grab(),beats:[]};return r}}
    computePianoDynamics();out.S_applyEnd={notes:grab(),beats:[]};for(const f in O)window[f]=O[f];return out},[VAR,ST]);
  for(const l in r)fs.writeFileSync(`${APP}/nn/${l}/${name}.json`,JSON.stringify({name,...r[l]}));
}
await b.close();server.close();
