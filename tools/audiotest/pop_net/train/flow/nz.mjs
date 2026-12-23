import fs from 'fs';import{loadModel,perform}from '/home/user/ScrollScore/tools/audiotest/pop_net/velmodel.mjs';
const M=loadModel(JSON.parse(fs.readFileSync('/mnt/project-files/pop_net_train/round9_15/r15/m_N128.json'))),S=JSON.parse(fs.readFileSync('nq.json')),o={},k=+process.argv[2];
S.forEach((s,j)=>{if(j%2!==k)return;const n=Math.floor(s.q[s.q.length-1]/48)+1,bars=Array.from({length:n},(_,i)=>[48*i,48,12]);o[s.i]=Array.from(perform(M,s.q,s.p,s.bpm,bars,1,1).z,x=>+x.toFixed(4))});
fs.writeFileSync(`nz${k}.json`,JSON.stringify(o))
