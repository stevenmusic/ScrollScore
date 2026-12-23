"""like r2/gen2.py plus what the same role did 1/4, 1/2, 1 bar and 2 bars ago (figures repeat inside a bar and transposed to other chords)"""
import numpy as np,math
from gen import ARNet as _A
NC=44
def role(r):
    no=r['no'];p=r['p'];n=len(p);top=np.r_[no[1:]!=no[:-1],True];bot=np.r_[True,no[1:]!=no[:-1]];return np.where(top&(p>=60),0,np.where(bot&(p<60),1,np.where(p>=60,2,3)))
def ctx(r,mu,sd,u=None,step=None):
    q=r['q'];p=r['p'];no=r['no'];ob=r['ob'];n=len(q);gen=u is None;L=r['L']
    if gen:u=np.zeros(n)
    X=np.zeros((n,NC),np.float32);ro=role(r);bar=ob[no];pos=q-bar*L
    sets={};[sets.setdefault(int(b),set()).add(int(a)*128+int(c)) for b,a,c in zip(bar,pos,p)];J={}
    lag={};pit={};pcm={};mem={};hist={};pr={};rm=[[0.,0.] for _ in range(4)]
    st=np.r_[0,np.where(np.diff(no))[0]+1];en=np.r_[st[1:],n];lastT=lastR=lastB=0.;E=[[0.,0.,24.],[0.,0.,96.],[0.,0.,384.]];tl=int(q[0]);cb=int(bar[0]);b0=0
    for o in range(len(st)):
        a,z=st[o],en[o];t=int(q[a]);dt=t-tl;tl=t;b=int(bar[a])
        if b!=cb:                                   # finished bar -> memory (deviation from the bar's own mean)
            m=u[b0:a].mean() if a-b0>2 else 0.
            for i in range(b0,a):
                v=u[i]-m;hist.setdefault(int(pos[i])*128+int(p[i]),[]).append((cb,v));k=int(pos[i])*4+int(ro[i]);x=pr.setdefault(k,[0.,0.]);x[0]+=v;x[1]+=1;x=rm[ro[i]];x[0]+=v;x[1]+=1
            cb=b;b0=a
        for e in E:k=math.exp(-dt/e[2]);e[0]*=k;e[1]*=k
        sm=0.;c=z-a;up=0.
        for j in range(c):
            i=z-1-j;P=int(p[i]);x=X[i];K=int(pos[i])*128+P
            x[0]=E[0][0]/(E[0][1]+1);x[1]=E[1][0]/(E[1][1]+2);x[2]=E[2][0]/(E[2][1]+4);x[3]=lastT;x[4]=lastR;x[5]=lastB
            x[6]=up;x[7]=sm/j if j else 0.;x[8]=j==0;x[9]=j==c-1 and c>1
            m=mem.get(P)
            if m:d=math.exp(-(t-m[0])/48.);x[10]=m[1]*d;x[11]=d
            x[12]=mu[i];x[13]=math.log(sd[i])
            h=hist.get(K)
            if h:
                bj=0.;bv=0.;sw=0.;sv=0.
                for B,v in h[-24:]:
                    s=J.get((B,b))
                    if s is None:
                        A,C=sets[B],sets[b];k=len(A&C);s=J[(B,b)]=k/(len(A)+len(C)-k)
                    if s>=bj:bj=s;bv=v
                    w=s*s+.02;sw+=w;sv+=w*v
                x[14]=bv*bj;x[15]=bj;x[16]=sv/(sw+.05);x[17]=sw/(sw+.05);x[18]=bv*bj**4;x[19]=bj**4
            y=pr.get(int(pos[i])*4+int(ro[i]))
            if y:x[20]=y[0]/(y[1]+3);x[21]=y[1]/(y[1]+3)
            y=rm[ro[i]];x[22]=y[0]/(y[1]+20);x[23]=ro[i]==0
            R0=int(ro[i])
            for k,D in enumerate((L//4,L//2,L,2*L)):
                h=lag.get((t-D)*4+R0)
                if h:x[24+2*k]=h[0]/h[1];x[25+2*k]=1.
            for k,D in enumerate((3,L//8,4*L,8*L)):      # previous sixteenth / eighth, 4 and 8 bars ago
                h=lag.get((t-D)*4+R0)
                if h:x[32+2*k]=h[0]/h[1];x[33+2*k]=1.
            y=pit.get(P)                                  # how this key / this pitch class came out so far in the whole song
            if y:x[40]=y[0]/(y[1]+3);x[41]=y[1]/(y[1]+3)
            y=pcm.get(P%12)
            if y:x[42]=y[0]/(y[1]+6);x[43]=y[1]/(y[1]+6)
            if gen:u[i]=step(x,i)
            v=u[i];up=v;sm+=v
        for i in range(a,z):
            mem[int(p[i])]=(t,u[i]);y=pit.setdefault(int(p[i]),[0.,0]);y[0]+=u[i];y[1]+=1;y=pcm.setdefault(int(p[i])%12,[0.,0]);y[0]+=u[i];y[1]+=1;y=lag.setdefault(t*4+int(ro[i]),[0.,0]);y[0]+=u[i];y[1]+=1
        lastT=u[z-1]
        if c>1:lastB=u[a]
        if c>2:lastR=(sm-u[a]-u[z-1])/(c-2)
        for e in E:e[0]+=sm/math.sqrt(c);e[1]+=math.sqrt(c)
    return X,u
def fit(XY,hid=32,ep=25,seed=0):
    import gen;o=gen.NC;gen.NC=NC
    try:return _A().fit(XY,ep=ep,hid=hid,seed=seed)
    finally:gen.NC=o
def sample(r,mu,sd,ar,tau=1.,seed=0,clipz=2.2):
    g=np.random.default_rng(seed).standard_normal(len(mu)).clip(-clipz,clipz)
    def step(x,i):f=ar(x);return f[0]+math.exp(f[1])*tau*g[i]
    _,u=ctx(r,mu,sd,None,step);return mu+sd*u
