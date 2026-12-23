"""second stage: from mean mu and uncertainty lsig (z units) to a performance. All variants work on a packed song r and arrays mu, sd (z units)."""
import numpy as np,math
def scales(r,z):
    """split a note array into contour (5-bar smooth of bar means), bar, onset, note parts (sum = z)"""
    no=r['no'];ob=r['ob'];b=ob[no];nb=len(r['A']);c=np.bincount(b,minlength=nb);bm=np.bincount(b,z,minlength=nb)/np.maximum(c,1)
    e=c==0
    if e.any(): bm[e]=np.interp(np.where(e)[0],np.where(~e)[0],bm[~e])
    ct=np.array([bm[max(0,i-2):i+3].mean() for i in range(nb)]);om=np.bincount(no,z)/np.bincount(no)
    return ct[b],(bm-ct)[b],om[no]-bm[b],z-om[no]
def fit_gain(R,MU):
    H=np.zeros(4);M=np.zeros(4)
    for r,m in zip(R,MU):
        H+=[x.var() for x in scales(r,r['y'].astype(float))];M+=[x.var() for x in scales(r,m)]
    return np.sqrt(H/M)
def apply_gain(r,m,g,lim=9): return sum(min(k,lim)*x for k,x in zip(g,scales(r,m)))
# ---- autoregressive residual sampler: context of already sampled residuals (in sigma units)
NC=16
def ctx_song(r,mu,sd,u=None,step=None):
    """walk notes onset by onset, top note first. u: known normalised residuals (teacher forcing) or None with step(x,i)->value to generate.
    returns (X, order, u)"""
    q=r['q'];p=r['p'];no=r['no'];ob=r['ob'];n=len(q);L=r['L'];gen=u is None
    if gen:u=np.zeros(n)
    X=np.zeros((n,NC),np.float32);mem=[{},{}]                       # last residual per pitch: (q,value)
    byp=[None]*n
    st=np.r_[0,np.where(np.diff(no))[0]+1];en=np.r_[st[1:],n]
    lastT=lastR=lastB=0.;E1=[0.,0.];E2=[0.,0.];E3=[0.,0.];tl=int(q[0]);hist={}
    for o in range(len(st)):
        a,z=st[o],en[o];t=int(q[a]);dt=t-tl;tl=t
        for E,tau in((E1,24.),(E2,96.),(E3,384.)):
            k=math.exp(-dt/tau);E[0]*=k;E[1]*=k
        sm=0.;c=z-a;up=0.;bar=int(ob[o])
        for j in range(c):
            i=z-1-j;P=int(p[i]);x=X[i];pos=t-(t//L)*L;h=hist.get(pos*128+P)
            x[0]=E1[0]/(E1[1]+1);x[1]=E2[0]/(E2[1]+2);x[2]=E3[0]/(E3[1]+4)
            x[3]=lastT;x[4]=lastR;x[5]=lastB
            x[6]=up;x[7]=sm/j if j else 0.;x[8]=1. if j==0 else 0.;x[9]=1. if (j==c-1 and c>1) else 0.
            m=mem[0].get(P);x[10]=m[1]*math.exp(-(t-m[0])/48.) if m else 0.;x[11]=math.exp(-(t-m[0])/48.) if m else 0.
            x[12]=h[1]*(0.5**((bar-h[0]-1)/4)) if h else 0.;x[13]=0.5**((bar-h[0]-1)/4) if h else 0.
            x[14]=mu[i];x[15]=math.log(sd[i])
            if gen:u[i]=step(x,i)
            v=u[i];up=v;sm+=v
        for j in range(c):
            i=z-1-j;P=int(p[i]);mem[0][P]=(t,u[i]);hist[(t-(t//L)*L)*128+P]=(bar,u[i])
        lastT=u[z-1]
        if c>1: lastB=u[a]
        if c>2: lastR=(sm-u[a]-u[z-1])/(c-2)
        w=1/math.sqrt(c)*c
        for E in(E1,E2,E3):E[0]+=sm/math.sqrt(c);E[1]+=math.sqrt(c)
    return X,u
class ARNet:
    """16 -> 24 tanh -> 2 (shift, log scale)"""
    def fit(s,XY,ep=25,hid=24,seed=0):
        import torch;torch.manual_seed(seed);X=torch.tensor(np.concatenate([a for a,_ in XY]));Y=torch.tensor(np.concatenate([b for _,b in XY]),dtype=torch.float32)
        s.m,s.s=X.mean(0),X.std(0).clamp(min=.05);X=(X-s.m)/s.s;net=torch.nn.Sequential(torch.nn.Linear(NC,hid),torch.nn.Tanh(),torch.nn.Linear(hid,2));opt=torch.optim.Adam(net.parameters(),3e-3);T=ep*(len(X)//512);sc=torch.optim.lr_scheduler.CosineAnnealingLR(opt,T)
        for e in range(ep):
            for j in torch.randperm(len(X))[:len(X)//512*512].view(-1,512):
                f=net(X[j]);l=(.5*((Y[j]-f[:,0])/f[:,1].exp())**2+f[:,1]).mean();opt.zero_grad();l.backward();opt.step();sc.step()
        s.W=[(l.weight.detach().numpy().astype(float),l.bias.detach().numpy().astype(float)) for l in(net[0],net[2])];s.m=s.m.numpy().astype(float);s.s=s.s.numpy().astype(float);return s
    def __call__(s,x):
        h=np.tanh(s.W[0][0]@((x-s.m)/s.s)+s.W[0][1]);return s.W[1][0]@h+s.W[1][1]
def sample_ar(r,mu,sd,ar,tau=1.,seed=0,clipz=2.2):
    g=np.random.default_rng(seed).standard_normal(len(mu)).clip(-clipz,clipz)
    def step(x,i):
        f=ar(x);return f[0]+math.exp(f[1])*tau*g[i]
    _,u=ctx_song(r,mu,sd,None,step);return mu+sd*u
# ---- structured gaussian residual: slow (bars) + onset AR + role + note
def fit_struct(R,MU,SD):
    """variance components of e/sd at the four scales and lag-1 correlations"""
    V=np.zeros(4);c=[[],[],[]]
    for r,m,s in zip(R,MU,SD):
        z=(r['y']-m)/s;P=scales(r,z);V+=[x.var() for x in P]
        no,ob=r['no'],r['ob'];f=np.r_[True,np.diff(no)>0];bm=(P[0]+P[1])[f];fb=np.r_[True,np.diff(ob)>0];b=bm[fb]
        if len(b)>6:c[0].append(np.corrcoef(b[1:],b[:-1])[0,1])
        o=P[2][f];c[1].append(np.corrcoef(o[1:],o[:-1])[0,1])
    V/=len(R);return dict(bar=V[0]+V[1],ons=V[2],note=V[3],rb=float(np.mean(c[0])),ro=float(np.mean(c[1])))
def sample_struct(r,mu,sd,f,tau=1.,seed=0,clipz=2.2):
    g=np.random.default_rng(seed);nb=len(r['A']);m=len(r['ob']);G=lambda n:g.standard_normal(n).clip(-clipz,clipz)
    def ar(n,rho):
        w=G(n);x=np.zeros(n);x[0]=w[0]
        for i in range(1,n):x[i]=rho*x[i-1]+math.sqrt(1-rho*rho)*w[i]
        return x
    b=ar(nb,max(0,f['rb']))*math.sqrt(f['bar']);o=ar(m,max(0,f['ro']))*math.sqrt(f['ons']);k=G(len(mu))*math.sqrt(f['note']*1.0)
    # note noise is defined around the onset mean; compensate for chords
    c=np.bincount(r['no'])[r['no']];multi=c>1
    return mu+tau*sd*((b[r['ob']]+o)[r['no']]+np.where(multi,k*1.4,0))
