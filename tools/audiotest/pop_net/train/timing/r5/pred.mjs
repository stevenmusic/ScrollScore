import fs from 'fs';import{loadTiming,tempoCurve}from'/home/user/ScrollScore/tools/audiotest/pop_net/timing.mjs';
const M=loadTiming(JSON.parse(fs.readFileSync('/home/user/work/timing/export/tempo.json'))),S=JSON.parse(fs.readFileSync('/home/user/work/timing/r5/s.json'));
fs.writeFileSync('/home/user/work/timing/r5/p.json',JSON.stringify(S.map(s=>{const r=tempoCurve(M,s.q,s.p,s.bpm,4,1,-1,1,1,1);return{b0:r.firstBeat,y:Array.from(r.logTempo),s:Array.from(r.sigma)}})))
