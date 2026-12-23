"""critics for App dumps against humans without the transcriber's key error and ceiling; loudness ranks only, App bars moved to the human's bar loudness. crit13.py list label... ; env RAW=1 keeps the App's own bar loudness, SEQ=1 adds the sequence judge"""
import sys,os,json,pickle;sys.path[:0]=['/home/user/work/vel/r9'];LST,*LB=sys.argv[1:];sys.argv=['x']
import warnings;warnings.filterwarnings('ignore')
from base import *;from collections import defaultdict
HV=pickle.load(open('/home/user/work/vel/r13/hv.pkl','rb'));RV={r['name']:r for r in R}
if LST[0]=='x':HV=pickle.load(open('/home/user/work/vel/r17/hvx2.pkl','rb'));RV={r['name']:r for r in pickle.load(open('/home/user/work/vel/r16/valx.pkl','rb'))}   # unseen songs of the cross-fit
L=[n for n in open('/home/user/work/app/'+LST).read().split() if n in HV and n in RV]
g2=lambda v:(lambda v:64+8.5*norm.ppf((rankdata(v)-.5)/len(v)))(np.asarray(v,float)+np.random.default_rng(len(v)).random(len(v))-.5)
KV={n:{(int(round(q/3)),int(p)):float(v) for q,p,v in zip(RV[n]['q'],RV[n]['p'],HV[n])} for n in L}
def ld(a,n):return[(round(q[0]*16),q[1],float(q[2]),q[3]) for q in json.load(open(f'/home/user/work/app/nn/{a}/{n}.json'))['notes']]
def pair(a,n):   # same notes on both sides
    A=ld(a,n);k0=min(s for s,_ in KV[n]);best=max(range(-32,33),key=lambda o:sum((s+o,p) in KV[n] for s,p,_,_ in A[:200]));X=[(s,p,v,r,KV[n][(s+best,p)]) for s,p,v,r in A if (s+best,p) in KV[n]];X=[(s,p,float(round(v)),r,h) for s,p,v,r,h in X]
    if not os.environ.get('RAW'):
        c=defaultdict(list)
        for s,p,v,r,h in X:c[s//16].append((v,h))
        d={b:np.mean([h-v for v,h in x]) for b,x in c.items()};X=[(s,p,v+d[s//16],r,h) for s,p,v,r,h in X]
    f=lambda i:[(x[0],x[1],v,x[3]) for x,v in zip(X,g2([x[i] for x in X]))];return f(2),f(4),len(X)/len(A)
def one(a):
    Z=[pair(a,n) for n in L];A=[z[0] for z in Z];H=[z[1] for z in Z];s=strict([F(x) for x in A],[F(x) for x in H],seeds=3);j=auc([np.array(feats(x,[]),float) for x in A],[np.array(feats(x,[]),float) for x in H]);return a,np.mean([z[2] for z in Z]),*s[:2],j
if __name__=='__main__':
    print(len(L),'songs')
    with Pool(int(os.environ.get('NP',4))) as p:
        for r in p.imap(one,LB):print('%-18s matched %.2f note %.3f strict %.3f judge %.3f'%r,flush=True)
