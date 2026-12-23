// 新舊網頁排出來的每個音(時間、力度、放鍵、制音器、踏板)與踏板聲逐一比對
import {createRequire} from "node:module";import http from "node:http";import fs from "node:fs";import path from "node:path";
const pw=createRequire("/opt/node-tools/")("playwright"),R={old:"/root/work/old",new:"/home/user/ScrollScore"},st={},[part,np]=process.argv.slice(2);const b=await pw.chromium.launch();
for(const k in R){const s=http.createServer((q,r)=>{const p=path.join(R[k],decodeURIComponent(q.url.split("?")[0]));if(!fs.existsSync(p)||fs.statSync(p).isDirectory()){r.writeHead(404);return r.end()}r.writeHead(200,{"content-type":p.endsWith(".html")?"text/html":p.endsWith(".js")?"text/javascript":"application/octet-stream"});fs.createReadStream(p).pipe(r)});await new Promise(r=>s.listen(0,"127.0.0.1",r));st[k]=s}
async function run(k,q,f){const pg=await b.newPage(),errs=[];pg.on("pageerror",e=>errs.push(String(e).slice(0,200)));pg.on("console",m=>{if(m.type()==="error"&&/排程音符失敗/.test(m.text()))errs.push(m.text().slice(0,200))});await pg.route(/fonts\.googleapis|fonts\.gstatic|jsdelivr|githubusercontent|\.flac/,r=>r.abort());await pg.goto(`http://127.0.0.1:${st[k].address().port}/index.html${q}`);await pg.waitForFunction(()=>typeof loadScoreFile==="function");
 await pg.evaluate(()=>{window.__p=events});await pg.setInputFiles("#fileInput",f);await pg.waitForFunction(()=>events!==window.__p&&events.length>0,null,{timeout:100000});await pg.waitForTimeout(500);
 const r=await pg.evaluate(async q=>{
  const dump=()=>{const N=[],sn=scheduleNote,sd=scheduleDrum;scheduleNote=function(...a){N.push([a[0],a[1],a[2],a[3],a[4],a[6],a[7]&&JSON.stringify(a[7]),a[10],a[11]&&a[11].autoPedal])};scheduleDrum=function(k,w){N.push([k,w])};
   for(const e of events)scheduleEventNotes(e,posToSec(e.tWhole),0,null,false,false,{errCount:0});scheduleNote=sn;scheduleDrum=sd;return JSON.stringify([N,pianoRangesAll])};
  const o={a:dump(),p:classicalProbInfo().p,n:events.reduce((s,e)=>s+e.notes.length,0),r:autoPedalRanges.map(r=>[+r.start.toFixed(3),+r.end.toFixed(3)]),ped:pedalRanges.length,mk:pedalRanges.map(r=>[+r.start.toFixed(3),+r.end.toFixed(3)])};
  if(typeof NN_PEDAL!=="undefined"&&NN_PEDAL.on){o.nn=events.filter(e=>e.nnPedal).length;const t0=performance.now();nnPedalRanges();o.ms=Math.round(performance.now()-t0);
   // 音不會跨過換踏板(手按著的除外);NaN;順序
   o.bad=0;for(const e of events)if(!(e.harmonyEndWhole==null||e.harmonyEndWhole>e.tWhole))o.bad++;for(let i=1;i<autoPedalRanges.length;i++)if(autoPedalRanges[i].start<autoPedalRanges[i-1].end-1e-6)o.bad++;
   const t=document.querySelector("#tempo"),v=t.value,r0=JSON.stringify(autoPedalRanges);t.value=+v*1.5;t.dispatchEvent(new Event("input"));t.value=v;t.dispatchEvent(new Event("input"));o.tempo=r0===JSON.stringify(autoPedalRanges)&&dump()===o.a;}
  return o},q);
 if(r.nn&&k==="new"){await pg.evaluate(()=>{document.querySelector("#transUp").click();document.querySelector("#transUp").click()});await pg.waitForTimeout(1500);r.trans=await pg.evaluate(()=>[transposeSemitones,JSON.stringify(autoPedalRanges.map(r=>[+r.start.toFixed(3),+r.end.toFixed(3)]))]);r.trans=r.trans[0]===2&&r.trans[1]===JSON.stringify(r.r)}
 r.errs=errs;await pg.close();return r}
const F=fs.readdirSync(".").filter(f=>/\.(mxl|musicxml|xml)$/.test(f)).sort().filter((f,i)=>i%np==part);
for(const f of F){try{const [o,n,z]=await Promise.all([run("old","?nn=0",f),run("new","",f),run("new","?nn=1",f)]);
 console.log(f.padEnd(34),"p",n.p.toFixed(2),"音",n.n,"記號",n.ped,"| 預設=舊",o.a===n.a,"| 開=舊",o.a===z.a,"網路",z.nn||0,"換",z.r.length,"原",o.r.length,z.ms+"ms","壞",z.bad,"速度來回",z.tempo,"移調",z.trans??"-",[...o.errs,...n.errs,...z.errs].slice(0,2).join("#"));if(process.env.V)console.log("   ",JSON.stringify(z.r).slice(0,500));}catch(e){console.log(f,"失敗",String(e).split("\n")[0])}}
await b.close();for(const k in st)st[k].close();
