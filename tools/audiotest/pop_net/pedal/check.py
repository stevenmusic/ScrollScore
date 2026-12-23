"""python3 check.py model.pt H model.json d.pkl:JS 跟 Python 算出來的機率比(差別只剩 int8 的捨入)"""
import sys,json,pickle,subprocess,numpy as np,torch,os
sys.argv,A=[sys.argv[0],'x',sys.argv[2],'0','0','0'],sys.argv
from train import Net
net=Net(int(A[2]),0);net.load_state_dict(torch.load(A[1]));net.eval()
D=[r for r in pickle.load(open(A[4],'rb')) if r['fold']==1][:4];C=[]
for r in D:
    with torch.no_grad():o=torch.sigmoid(net(torch.tensor(r['X'].T)[None])[0,0]).numpy()
    C.append(dict(q=r['q'].tolist(),p=r['p'].tolist(),n=int(r['n']),sec=float(r['sec']),ch=[int(x) for x in r['ch']],o=o.tolist(),X=float(np.abs(r['X']).sum())))
json.dump(C,open('/tmp/ped.json','w'));H=os.path.dirname(os.path.abspath(__file__))
subprocess.run(['node','--input-type=module','-e',f'''import {{pedalFeatures,loadPedal,pedalRun}} from "{H}/pedal.mjs";import fs from "fs";const M=loadPedal(JSON.parse(fs.readFileSync("{os.path.abspath(A[3])}")));
for(const c of JSON.parse(fs.readFileSync("/tmp/ped.json"))){{const pos=Array.from({{length:c.n}},(_,i)=>i%16),t=Date.now(),X=pedalFeatures(c.q,c.p,c.n,c.sec,pos,c.ch),o=pedalRun(M,X,c.n);let m=0,s=0;o.forEach((v,i)=>m=Math.max(m,Math.abs(v-c.o[i])));X.forEach(v=>s+=Math.abs(v));console.log(c.n+" 格","機率最大差",m.toFixed(4),"特徵總和差",Math.abs(s-c.X).toExponential(1),Date.now()-t+"ms")}}'''])
