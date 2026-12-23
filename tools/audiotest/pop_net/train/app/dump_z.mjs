// node dump_nn.mjs <list> <variants.json {label:{NN_PERF fields}}> [shard k/n] ; out: nn/<label>/<song>.json
import { chromium } from "playwright";import http from "node:http";import fs from "node:fs";import path from "node:path";
const APP="/home/user/work/app",ROOT=process.env.ROOT||"/home/user/ScrollScore";const [list,vf,sh="0/1"]=process.argv.slice(2),[sk,sn]=sh.split("/").map(Number),VAR=JSON.parse(fs.readFileSync(vf));
const server=http.createServer((q,r)=>{const p=path.join(ROOT,decodeURIComponent(q.url.split("?")[0]));if(!fs.existsSync(p)||fs.statSync(p).isDirectory()){r.writeHead(404);return r.end()}r.writeHead(200,{"content-type":p.endsWith(".html")?"text/html":"application/octet-stream"});fs.createReadStream(p).pipe(r)});
await new Promise(r=>server.listen(0,"127.0.0.1",r));const names=fs.readFileSync(list,"utf8").split("\n").filter(Boolean).filter((_,i)=>i%sn===sk);
for(const l in VAR)fs.mkdirSync(`${APP}/nn/${l}`,{recursive:true});
const b=await chromium.launch();let pg=null,errs=[];
async function fresh(){if(pg)await pg.close();pg=await b.newPage();pg.on("pageerror",e=>errs.push(String(e.stack||e)));await pg.route(/fonts\.googleapis|fonts\.gstatic|jsdelivr|githubusercontent|\.flac/,r=>r.abort());await pg.goto(`http://127.0.0.1:${server.address().port}/index.html`);await pg.waitForFunction(()=>typeof loadScoreFile==="function")}
await fresh();let k=0;
for(const name of names){if(Object.keys(VAR).every(l=>fs.existsSync(`${APP}/nn/${l}/${name}.json`)))continue;if(++k%10===0)await fresh();errs=[];
  await pg.evaluate(()=>{window.__prev=typeof events!=="undefined"?events:null});await pg.setInputFiles("#fileInput",`${APP}/xml/${name}.musicxml`);
  try{await pg.waitForFunction(()=>events!==window.__prev&&events.length>0&&events.some(e=>e.notes.some(n=>n.pvel!=null)),null,{timeout:180000})}catch(e){console.log("timeout",name,errs.join("|").slice(0,400));await fresh();continue}
  await pg.waitForTimeout(150);
  const r=await pg.evaluate(VAR=>{const VAR2=[],D={...NN_PERF},out={},grab=()=>{const o=[];for(const e of events)for(const n of e.notes){if(!n.freq||n.drum||n.pvel==null)continue;o.push([+e.tWhole.toFixed(6),Math.round(freqToMidi(n.freq)),+n.pvel.toFixed(3),n.pmel?1:0,+((n.pdt||0)).toFixed(5)])}return o};
    for(const l in VAR){const {_g={},...nv}=VAR[l],undo=[];for(const k in _g){const o=(0,eval)(k);undo.push([o,{...o}]);Object.assign(o,_g[k])}Object.assign(NN_PERF,D,nv);nnCache=null;const t0=performance.now();buildRubatoMap();const SN={};window.__S=k=>{SN[k]=grab()};computePianoDynamics();window.__S=null;if(nnCache&&nnCache.z){const m=new Map();nnCache.notes.forEach((x,i)=>x.refs.forEach(n=>m.set(n,64+8.5*nnCache.z[i])));SN.z=[];for(const e of events)for(const n of e.notes){if(!n.freq||n.drum||n.pvel==null)continue;SN.z.push([+e.tWhole.toFixed(6),Math.round(freqToMidi(n.freq)),+(m.get(n)??64).toFixed(3),n.pmel?1:0,0])}}const ms=performance.now()-t0,a=grab();computePianoDynamics();const beats=[],L=events[events.length-1].tWhole+1;for(let t=0;t<=L+1e-9;t+=.25)beats.push(+posToSec(t).toFixed(4));out[l]={p:classicalProbInfo().p,ms,det:JSON.stringify(a)===JSON.stringify(grab()),bad:a.filter(x=>!isFinite(x[2])||!isFinite(x[4])).length,bpm:bpm(),nn:!!(nnCache&&nnCache.ok),notes:a,beats};for(const k in SN){VAR2.push(l+'_'+k);out[l+'_'+k]={...out[l],notes:SN[k]}}for(const[o,p]of undo)Object.assign(o,p)}
    Object.assign(NN_PERF,D);nnCache=null;return out},VAR);
  for(const l in r)fs.mkdirSync(`${APP}/nn/${l}`,{recursive:true}),fs.writeFileSync(`${APP}/nn/${l}/${name}.json`,JSON.stringify({name,...r[l]}));
  console.log(name,Object.entries(r).map(([l,x])=>`${l}:p${x.p.toFixed(2)} ${x.ms.toFixed(0)}ms det${+x.det} bad${x.bad} nn${+x.nn}`).join(" | "),errs.length?"ERR "+errs[0].slice(0,300):"")}
await b.close();server.close();
