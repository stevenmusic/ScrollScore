import {createRequire} from "node:module";import http from "node:http";import fs from "node:fs";import path from "node:path";
const pw=createRequire("/opt/node-tools/")("playwright");
const ROOT=process.env.ROOT||"/home/user/ScrollScore",Q=process.env.Q||"";const [dir,out,part,np]=process.argv.slice(2);
const sv=http.createServer((q,r)=>{const p=path.join(ROOT,decodeURIComponent(q.url.split("?")[0]));if(!fs.existsSync(p)||fs.statSync(p).isDirectory()){r.writeHead(404);return r.end();}r.writeHead(200,{"content-type":p.endsWith(".html")?"text/html":p.endsWith(".js")?"text/javascript":"application/octet-stream"});fs.createReadStream(p).pipe(r);});
await new Promise(r=>sv.listen(0,"127.0.0.1",r));fs.mkdirSync(out,{recursive:true});
const b=await pw.chromium.launch();let pg;
async function fresh(){if(pg)await pg.close();pg=await b.newPage();await pg.route(/fonts\.googleapis|fonts\.gstatic|jsdelivr|githubusercontent|\.flac/,r=>r.abort());if(process.env.INIT)await pg.addInitScript(process.env.INIT);await pg.goto(`http://127.0.0.1:${sv.address().port}/index.html${Q}`);await pg.waitForFunction(()=>typeof loadScoreFile==="function");}
await fresh();let k=0;
for(const f of fs.readdirSync(dir).filter(f=>f.endsWith(".musicxml")).sort().filter((f,i)=>i%+np===+part)){
 const o=path.join(out,f.replace(".musicxml",".json"));if(fs.existsSync(o))continue;if(++k%12===0)await fresh();
 try{await pg.evaluate(()=>{window.__prev=events;});await pg.setInputFiles("#fileInput",path.join(dir,f));
 await pg.waitForFunction(()=>events!==window.__prev&&events.length>0&&events.some(e=>e.notes.some(n=>n.pvel!=null)),null,{timeout:120000});await pg.waitForTimeout(200);
 const r=await pg.evaluate(()=>{const N=[];let cur;const sp=playPianoNote,sn=scheduleNote;
  // [起音秒,音高,力度,放鍵秒,制音器秒,半踏板?,十六分位置,譜表,寫的長度(全音符)]
  scheduleNote=function(freq,when,dur,leg,ped,anch,hEnd,art,tech,staff,vel,gn){const m=Math.round(freqToMidi(freq));
   const ku=when+Math.max(0.04,dur);const da=hEnd!=null?Math.max(hEnd,ku):ku;N.push([+when.toFixed(4),m,+(+vel).toFixed(1),+ku.toFixed(4),+da.toFixed(4),!ped&&m<89&&da>ku+.02?1:0,Math.round(cur.tWhole*16),staff||1]);};
  for(const e of events){cur=e;scheduleEventNotes(e,posToSec(e.tWhole),0,null,false,false,{errCount:0});}
  scheduleNote=sn;return{N,p:classicalProbInfo().p,auto:autoPedalRanges.map(r=>[posToSec(r.start),posToSec(r.end)]),ped:pedalRanges.length};});
 fs.writeFileSync(o,JSON.stringify(r));}catch(e){console.log("失敗",f,String(e).split("\n")[0]);await fresh();}}
await b.close();sv.close();
