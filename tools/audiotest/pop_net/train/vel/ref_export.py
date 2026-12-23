"""Pure numpy reference of the velocity model runtime. Reads model.json only. See RUNTIME.md.  python ref.py  -> checks golden.json"""
import json,base64,math,os,numpy as np
from features import song_features
from rng import mulberry32,normal
HERE=os.path.dirname(os.path.abspath(__file__))
class Model:
    def __init__(s,path=os.path.join(HERE,'model.json')):
        J=s.J=json.load(open(path));q=np.frombuffer(base64.b64decode(J['int8']),np.int8);f=np.frombuffer(base64.b64decode(J['float32']),'<f4');s.W={}
        for l in J['tensors']:
            n=int(np.prod(l['shape']))
            if l['dtype']=='int8': # row r (first index) is multiplied by its own scale
                w=q[l['offset']:l['offset']+n].astype(np.float32).reshape(l['shape'][0],-1)*f[l['scale']:l['scale']+l['shape'][0]][:,None];s.W[l['name']]=w.reshape(l['shape'])
            else: s.W[l['name']]=f[l['offset']:l['offset']+n].reshape(l['shape'])
    def lin(s,n,x): return x@s.W[n+'.weight'].T+s.W[n+'.bias']
    def tcn(s,n,x):
        x=s.lin(n+'.inp',x)
        for k,d in enumerate(s.J['dilations'][n]):
            w=s.W[f'{n}.c.{k}.weight'];T=len(x);pad=np.zeros((d,x.shape[1]),np.float32);y=np.concatenate([pad,x,pad])
            c=y[:T]@w[:,:,0].T+y[d:T+d]@w[:,:,1].T+y[2*d:]@w[:,:,2].T+s.W[f'{n}.c.{k}.bias'];x=x+s.lin(f'{n}.m.{k}',np.maximum(c,0))
        return x
    def forward(s,N,O,A,os_,oe,ob):
        r=lambda x:np.maximum(x,0);z=lambda x,k:np.clip((np.asarray(x,np.float32)-s.W[k+'m'])/s.W[k+'s'],-5,5)
        m=len(os_);nb=len(A);ob=np.asarray(ob);no=np.repeat(np.arange(m),np.array(oe)-np.array(os_));oz=z(O,'o')
        e=r(s.lin('n2',r(s.lin('n1',np.concatenate([z(N,'n'),oz[no]],1)))))          # note features + features of its onset
        mean=np.stack([e[a:b].mean(0) for a,b in zip(os_,oe)]);mx=np.stack([e[a:b].max(0) for a,b in zip(os_,oe)])
        x=r(s.lin('o1',np.concatenate([mean,mx,oz],1)));h1=s.tcn('g1',x)
        y=np.zeros((nb,h1.shape[1]),np.float32)
        for b in range(nb):
            k=ob==b
            if k.any(): y[b]=h1[k].mean(0)
        y=s.tcn('gb',r(s.lin('b1',np.concatenate([y,z(A,'b')],1))))
        H,K,R=s.J['att'];Q,Kk,V=(s.lin('att.'+t,y).reshape(nb,H,K) for t in('q','kk','v'));i=np.arange(nb);D=np.clip(i[None]-i[:,None],-R,R)+R;out=np.zeros((nb,H,K),np.float32)
        for h in range(H):
            a=Q[:,h]@Kk[:,h].T/math.sqrt(K)+s.W['att.rel'][h][D];a=np.exp(a-a.max(1,keepdims=True));a/=a.sum(1,keepdims=True);out[:,h]=a@V[:,h]
        y=y+s.lin('att.o',out.reshape(nb,-1))
        h2=s.tcn('g2',r(s.lin('o2',np.concatenate([h1,y[ob]],1))))
        w=s.lin('h2',r(s.lin('h3',r(s.lin('h1',np.concatenate([e,h2[no],h1[no]],1))))));return w[:,0].astype(float),np.clip(w[:,1].astype(float),-3,2)
# ------------------------------------------------ performance: mean -> played velocities
def scales(no,ob,nb,z):
    b=[ob[o] for o in no];n=len(z);c=[0]*nb;s=[0.]*nb;m=no[-1]+1;co=[0]*m;so=[0.]*m
    for i in range(n): c[b[i]]+=1;s[b[i]]+=z[i];co[no[i]]+=1;so[no[i]]+=z[i]
    full=[k for k in range(nb) if c[k]];bm=[s[k]/c[k] if c[k] else 0. for k in range(nb)]
    for k in range(nb):
        if not c[k]:                                   # empty bar: linear interpolation between neighbours, flat at the ends
            l=[j for j in full if j<k];r=[j for j in full if j>k]
            bm[k]=bm[r[0]] if not l else bm[l[-1]] if not r else bm[l[-1]]+(bm[r[0]]-bm[l[-1]])*(k-l[-1])/(r[0]-l[-1])
    ct=[sum(bm[max(0,k-2):k+3])/len(bm[max(0,k-2):k+3]) for k in range(nb)]
    return [ct[k] for k in b],[bm[k]-ct[k] for k in b],[z[i]-bm[b[i]] for i in range(n)]     # contour, bar, rest
def sample(M,q,p,os_,oe,ob,bars,mu,ls,tau,seed):
    """autoregressive residual in units of sigma; walks onsets in time order, top note first"""
    P=M.J['ar'];m0,s0,W1,b1,W2,b2=(np.array(P[k]) for k in('mean','std','W1','b1','W2','b2'));g=mulberry32(seed);n=len(q);u=[0.]*n;mem={};hist={}
    lT=lR=lB=0.;E=[[0.,0.] for _ in range(3)];tl=q[0]
    for o in range(len(os_)):
        a,z=os_[o],oe[o];t=q[a];dt=t-tl;tl=t;c=z-a;bar=ob[o];pos=t-bars[bar][0];sm=0.;up=0.
        for e,tc in zip(E,(24.,96.,384.)): k=math.exp(-dt/tc);e[0]*=k;e[1]*=k
        for j in range(c):
            i=z-1-j;m=mem.get(p[i]);h=hist.get((pos,p[i]));dm=math.exp(-(t-m[0])/48) if m else 0.;dh=.5**((bar-h[0]-1)/4) if h else 0.
            x=[E[0][0]/(E[0][1]+1),E[1][0]/(E[1][1]+2),E[2][0]/(E[2][1]+4),lT,lR,lB,up,sm/j if j else 0.,1. if j==0 else 0.,1. if j==c-1 and c>1 else 0.,m[1]*dm if m else 0.,dm,h[1]*dh if h else 0.,dh,mu[i],ls[i]]
            f=W2@np.tanh(W1@((np.array(x)-m0)/s0)+b1)+b2;u[i]=float(f[0]+math.exp(f[1])*tau*normal(g));up=u[i];sm+=up
        for i in range(a,z): mem[p[i]]=(t,u[i]);hist[(pos,p[i])]=(bar,u[i])
        lT=u[z-1]
        if c>1: lB=u[a]
        if c>2: lR=(sm-u[a]-u[z-1])/(c-2)
        for e in E: e[0]+=sm/math.sqrt(c);e[1]+=math.sqrt(c)
    return u
def perform(M,q,p,bpm,bars,tau=None,seed=1,feats=None):
    """-> mu, logsigma, z (relative loudness of every note, human scale: about mean 0, sd 0.85-1)"""
    N,O,A,os_,oe,ob=feats or song_features(q,p,bpm,bars);mu,ls=M.forward(N,O,A,os_,oe,ob);tau=M.J['tau'] if tau is None else tau;gc,gb=M.J['gain']
    no=[o for o in range(len(os_)) for _ in range(oe[o]-os_[o])];C,B,Rm=scales(no,ob,len(bars),mu)
    if tau>0:
        u=sample(M,q,p,os_,oe,ob,bars,mu,ls,tau,seed);e=[u[i]*math.exp(ls[i]) for i in range(len(u))];Re=scales(no,ob,len(bars),e)[2]
    else: Re=[0.]*len(p)
    return mu,ls,np.array([gc*C[i]+gb*B[i]+Rm[i]+Re[i] for i in range(len(p))])
if __name__=='__main__':
    G=json.load(open(os.path.join(HERE,'golden.json')));M=Model()
    for s in G['songs']:
        F=song_features(s['q'],s['p'],s['bpm'],s['bars']);d=[max(float(np.abs(np.array(x)-np.array(y)).max()) for x,y in((F[0],s['noteFeat']),(F[1],s['onsetFeat']),(F[2],s['barFeat'])))]
        mu,ls,z=perform(M,s['q'],s['p'],s['bpm'],s['bars'],s['tau'],s['seed'],F);print(s['name'],len(s['q']),'notes  max abs diff: features %.1e mu %.1e logsigma %.1e z %.1e'%(d[0],np.abs(mu-s['mu']).max(),np.abs(ls-s['logsigma']).max(),np.abs(z-s['z']).max()))
