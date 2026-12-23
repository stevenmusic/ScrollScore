from d3 import *;from d3c import cap;import d3b,roll as LA;d3b.F=[OR.load('F')];import sys,abl4 as _a
from abl4 import pick,caps
sh=lambda y,a:y+a*(y-(np.r_[y[0],y[:-1]]+y+np.r_[y[1:],y[-1]])/3)
A=[LA.load(x) for x in('fb','fd')];K={k['i']:k for k in pickle.load(open('k.pkl','rb'))}
def ap(y):   # app: linear between half-bar centres, centres pre-corrected
    b=y.copy();g=lambda v:np.r_[v[0],v,v[-1]]
    for _ in range(4):e=g(b);b=b+y-(e[:-2]+6*b+e[2:])/8
    return b
def tm(o,k,y):   # per beat log tempo
    n=2*len(o['B'])-2;off=o['b0']%2;b=ap(y);x=np.arange(n*12)/12+1/24-off;v=np.interp(x,k['ix']*1.+1,b) if 0 else np.interp(x,k["ix"]+1.,b);med=np.median(np.diff(o['B']))
    return np.r_[0,np.cumsum(np.exp(-(v-np.median(v))))]*med/24
CF={}
def cfg(nm,tau=1.,S=16,blend=.8,sharp=.7,g=1.,song=0.,jit=0.):CF[nm]=(tau,S,blend,sharp,g,song,jit)
cfg('App now')
MW={}
CL={}
for sh_ in(0.,.35):
    for g in(.8,.9,1.):
        for c in(1.,1.5):n='sh%s g%s c%s'%(sh_,g,c);cfg(n,sharp=sh_,g=g,song=.8);CL[n]=c
LB=[l for l in pickle.load(open('lib7.pkl','rb')) if l['ok'].mean()>.9 and len(l['r'])>60];LF=np.array([l['f'] for l in LB]);LM,LS=LF.mean(0),LF.std(0)+1e-6
def libr(k,M,a,rp,nn,sd):
    g=np.random.default_rng(sd+5);n=len(M);f=np.r_[k['X'].mean(0),k['X'].std(0)];o=np.argsort(((LF-f)/LS).clip(-3,3).__pow__(2).sum(1));R=[];
    l=LB[o[g.integers(nn)]];r=l['r'][2:-4];ph=l['a']+2
    p0=k['ix'][0]//2;s=((p0-ph)%4)+4*g.integers(0,3);out=[]
    while len(out)<n:
        seg=r[s:];out+=list(seg);p=p0+len(out);s=((p-ph)%4)+4*g.integers(0,4)
    r=np.array(out[:n])
    for t in range(n):
        j=k['mj'][t]
        if j>=0 and rp:w=rp*k['ms'][t];r[t]=w*r[j]+np.sqrt(1-w*w)*r[t]
    return a*M+r
import os;SD0=int(os.environ.get('SD','0'))
def ridge():
    I=list(K);x=np.array([np.r_[K[i]['X'].mean(0),K[i]['X'].std(0),np.log(len(K[i]['y']))] for i in I]);t=np.array([np.log(np.median(np.abs(K[i]['y']-np.median(K[i]['y'])))+.002) for i in I]);tr=np.array([K[i]['split']=='train' for i in I]);m,d=x[tr].mean(0),x[tr].std(0)+1e-6;x=((x-m)/d).clip(-3,3);tm=t[tr].mean();best=None
    for l in(30,100,300,1000):
        w=np.linalg.solve(x[tr].T@x[tr]+l*np.eye(x.shape[1]),x[tr].T@(t[tr]-tm));p=x@w;q=np.isin(np.arange(len(I)),np.where(~tr)[0]);c=np.corrcoef(p[q],t[q])[0,1]
        if __name__=='__main__':print('ridge',l,'r held-out %.2f'%c,'sd t %.2f p %.2f'%(t[tr].std(),p[q].std()))
        if l==300:best=p
    return dict(zip(I,best))
PR=ridge()
def f7(a):
    torch.set_num_threads(1);sd,o=a;k=K[o['i']];off=o['b0']%2;hs=sd;sd=sd+1000*SD0;ky=lambda y:np.interp(k['ix']+1,np.arange(len(y))*2-off+1,y)
    e,yh,_=OR.refit(o,o['k']);out={'human':(judge.feats(ky(yh),k),)};rs=np.random.default_rng(sd).random();z=np.random.default_rng(sd+7).normal(size=3000);he=cap(o,o['e'].clip(-.09,.09),.05);C={}
    out['sd']={'human':judge.shape(ky(yh),k)}
    def ob(n,t,x):E,Y,Q=OR.refit(o,np.floor((t+x+rs*F)/F));out[n]=(judge.feats(ky(Y),k),np.zeros(3));out['sd'][n]=judge.shape(ky(Y),k)
    ob('human,even',np.interp(o['xg'],np.arange(len(o['B'])),o['B']),he)
    for n,(tau,S,bl,shp,g,so,ji) in CF.items():
        if (S,tau) not in C:C[S,tau]=LA.roll(A,k,tau,S,sd)
        y=pick(C[S,tau][0],C[S,tau][1],bl) if S>1 else C[S,tau][0][0];y=(y+(MW[n][0]+MW[n][1]*z[-1]-1)*C[S,tau][1]) if n in MW and len(MW[n])==2 else y;y=libr(k,C[S,tau][1],*MW[n],sd) if n[:3]=='lib' else y;y=sh(y,shp);y=y-np.median(y);y=y*g*np.exp(so*min(z[0],CL.get(n,9)) if so>=0 else PR[o['i']]-so*z[0])+ji*z[1:len(y)+1];y=caps(y,.05)
        T=tm(o,k,y);ob(n,np.interp(o['xg']*24,np.arange(len(T)),T),he)
    return out
if __name__=='__main__':
    L=[o for o in load() if o['i'] in K]
    with mp.Pool(4) as P:
        R=P.map(f7,list(enumerate(L)),chunksize=2);H=[r['human'][0] for r in R];J=[l for l in R[0] if l not in('human','sd')];U=P.starmap(judge.auc,[(H,[r[l][0] for r in R],5) for l in J])
    print('%-24s'%'',judge.SN)
    for l,u in zip(['human']+J,[.5]+U):s=np.array([r['sd'][l] for r in R]);print('%-24s %.3f'%(l,u),np.median(s,0).round(2),'song spread',np.log(s[:,1]).std().round(2))
    N1='sd min max absd dmax dmin absd2 ac1 ac2 ac4 bptp bup bdn n>3 n<-3 alt'.split()+['c%d'%c for c in judge.SC]+['dc%d'%c for c in judge.SC];H=np.concatenate(H)
    for l in J[:2]+J[-1:]:
        a=np.concatenate([r[l][0] for r in R]);s=sorted([(RA(np.r_[np.zeros(len(H)),np.ones(len(a))],np.nan_to_num(np.r_[H[:,j],a[:,j]])),n,np.median(H[:,j]),np.median(a[:,j])) for j,n in enumerate(N1)],key=lambda z:-abs(z[0]-.5));print(l,' '.join('%s %.2f(%.3f>%.3f)'%(n,v,x,y) for v,n,x,y in s[:12]))
