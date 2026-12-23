import json,numpy as np,pickle,subprocess,sys,torch
from nnv import *;import roll as LA,oroll as OR;from ong import data as od
def deq(net,keep=()):   # same int8 rounding in torch
    with torch.no_grad():
        for n,p in net.named_parameters():
            if 'weight' in n:r=p.reshape(p.shape[0],-1);s=r.abs().max(1).values.clamp(min=1e-9)/127;p.copy_((torch.round(r/s[:,None])*s[:,None]).reshape(p.shape))
    return net
tr,dv,vs=od();K={k['i']:k for k in pickle.load(open('k.pkl','rb'))};S=[];P=[]
A=[deq(LA.load(t)) for t in sys.argv[2].split('+')];O=[deq(OR.load(t)) for t in sys.argv[3].split('+')]
for o in vs[:4]:
    i=o['i'];d=D[i];k=K[i];V=knotV(k);Y,M=LA.roll(A,k,0.,1,0,V);Y1,M1=LA.roll(A,k,1.,40,0,V);oV=onsetV(i);e,_=OR.roll(O,o,o['y'],V=oV,tau=0,lv=0.,noise=False);e1=np.concatenate([OR.roll(O,o,o['y'],V=oV,S=8,lv=0.,seed=1)[0]])
    S.append(dict(q=(d['q']+d['b0']*12).tolist(),p=[int(a) for a in d['p']],z=Z[i].tolist(),bpm=60/o['per'],y=o['y'].tolist(),nb=d['nb'],b0=int(d['b0'])));P.append((k,Y[0],M,Y1,o,e[0],e1,oV))
json.dump(S,open('chk.json','w'))
open('chk.mjs','w').write("""import fs from 'fs';import{loadFlow,flowTempo,flowOnsets}from'/home/user/ScrollScore/tools/audiotest/pop_net/flow.mjs';const M=loadFlow(JSON.parse(fs.readFileSync(process.argv[2]))),o=[];
for(const s of JSON.parse(fs.readFileSync('chk.json'))){const t0=performance.now(),a=flowTempo(M,s.q,s.p,s.z,s.bpm,4,1,1,0),t1=performance.now(),b=flowTempo(M,s.q,s.p,s.z,s.bpm,4,40,.8,1),t2=performance.now(),T={firstBeat:s.b0,start:s.b0-s.b0%2,len:2,nb:s.nb,y:s.y},c=flowOnsets(M,s.q,s.p,s.z,s.bpm,T,48,0,0),t3=performance.now(),d=[1,2,3,4,5,6,7,8].map(r=>Array.from(flowOnsets(M,s.q,s.p,s.z,s.bpm,T,48,0,1,r).dt));
o.push({y:Array.from(a.raw[0]),mean:Array.from(a.mean),ys:b.raw.map(r=>Array.from(r)),e:Array.from(c.dt),X:c.X.map(r=>Array.from(r)),es:d,m:Array.from(c.m),ms:[t1-t0,t2-t1,t3-t2]})}fs.writeFileSync('chko.json',JSON.stringify(o))""")
subprocess.check_call(['node','chk.mjs',sys.argv[1]]);R=json.load(open('chko.json'));a=np.array
for r,(k,Y,M,Y1,o,e,e1,oV) in zip(R,P):
    n=len(Y);print('tempo max diff',np.abs(a(r['y'])[:n]-Y).max(),'mean',np.abs(a(r['mean'])[:n]-M).max(),len(r['y'])-n,'| sample sd js/py',np.std(a(r['ys'])).round(4),np.std(Y1).round(4),'diff sd',np.std(np.diff(a(r['ys'])),).round(4),np.std(np.diff(Y1)).round(4))
    X=np.c_[o['X'],oV,np.ones(len(e)),np.zeros(len(e))];dd=np.abs(X-a(r['X'],float));print('   onset feat max diff',dd.max(),np.nonzero(dd.max(0)>1e-3)[0],'mem same',(a(r['m'])==o['m']).mean(),'e max diff ms',np.abs(a(r['e'])-e).max()*1e3,'sd js/py ms',np.std(a(r['es']))*1e3,np.std(e1)*1e3,'time',np.round(r['ms']))
