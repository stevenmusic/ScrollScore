"""Pure numpy reference (float64 features, float32 net). No training code needed. See RUNTIME.md.
score: q = onset in 1/12 of a felt beat (ascending, may be fractional), p = MIDI pitch (ascending inside equal q), v = velocity 1..127
meter: beats_per_bar (felt beats: 4/4->4, 3/4->3, 6/8->2, 12/8->4), bpm = felt beats per minute"""
import json,base64,math,os,numpy as np
H=os.path.dirname(os.path.abspath(__file__))
def load(n):
    J=json.load(open(os.path.join(H,n)))
    def t(d):
        a=np.frombuffer(base64.b64decode(d['b64']),np.int8).reshape(d['shape']).astype(np.float32);return a*np.array(d['scale'],np.float32).reshape([-1]+[1]*(a.ndim-1))
    return J,[{k:(t(x) if isinstance(x,dict) else np.array(x,np.float32)) for k,x in net.items()} for net in J['nets']]
gelu=lambda x:.5*x*(1+np.tanh(math.sqrt(2/math.pi)*(x+.044715*x**3)))
softplus=lambda x:np.log1p(np.exp(-np.abs(x)))+np.maximum(x,0)
# ---------------------------------------------------------------- tempo
def tempo_features(q,p,bpm,bpb=4,nb=None):
    q=np.asarray(q,float);p=np.asarray(p,float);b0=int(q[0]//12);x=q-b0*12;nb=nb or max(1,int(math.ceil(x[-1]/12+1e-9)))
    u,i=np.unique(x,return_index=True);b=np.minimum(x//12,nb-1).astype(int);bu=np.minimum(u//12,nb-1).astype(int)
    ng=np.bincount(bu,minlength=nb).astype(float);nn=np.bincount(b,minlength=nb).astype(float)
    on=np.zeros(nb);on[bu[u%12<=1]]=1;off=np.zeros(nb);off[bu[u%12>1]]=1;has=nn>0
    top=np.full(nb,-1.);np.maximum.at(top,b,p);bot=np.full(nb,200.);np.minimum.at(bot,b,p);mean=np.bincount(b,p,nb)/np.maximum(nn,1)
    def ff(a):
        l=a[has][0]
        for j in range(nb):
            if has[j]:l=a[j]
            a[j]=l
        return a
    top,bot,mean=ff(top),ff(bot),ff(mean)
    mel=np.maximum.reduceat(p,i);km=mel>=60;um=u[km]/12;hastop=np.zeros(nb);hastop[np.minimum(um.astype(int),nb-1)]=1;lhn=np.bincount(b[p<60],minlength=nb).astype(float)
    ga,gb,mi,ms=np.zeros((4,nb));uu=u/12
    for k in range(nb):
        j=np.searchsorted(uu,k+1)-1
        if j<0:ga[k]=gb[k]=4
        else:ga[k]=min((uu[j+1] if j+1<len(uu) else k+5)-uu[j],4);gb[k]=min(k+1-uu[j],4)
        j=np.searchsorted(um,k+1)-1
        if j<0:mi[k]=ms[k]=8
        else:mi[k]=min((um[j+1] if j+1<len(um) else k+9)-um[j],8);ms[k]=min(k+1-um[j],8)
    pi=p.astype(int);k=np.arange(nb);pc=np.zeros((nb,12));np.add.at(pc,(b,pi%12),1);cs=np.r_[np.zeros((1,12)),np.cumsum(pc,0)]
    A=cs[k]-cs[np.maximum(k-4,0)];B=cs[np.minimum(k+4,nb)]-cs[k];nz=lambda a:a/np.maximum(np.linalg.norm(a,axis=1,keepdims=True),1);pcc=1-(nz(A)*nz(B)).sum(1)
    def nov(a,w=8):
        C=np.r_[0,np.cumsum(a)];l=np.maximum(np.minimum(k,w),1);r=np.minimum(nb-k,w);return (C[np.minimum(k+w,nb)]-C[k])/r-(C[k]-C[np.maximum(k-w,0)])/l
    ch=np.zeros((nb,24));ch[b,pi%12+12*(p<60)]=1;nc=ch.sum(1)
    def rep(l):
        o=np.zeros(nb);m=k-l>=0;o[m]=(ch[k[m]]*ch[k[m]-l]).sum(1)/np.maximum(np.maximum(nc[k[m]],nc[k[m]-l]),1);C=np.r_[0,np.cumsum(o)];return (C[np.minimum(k+4,nb)]-C[k])/4
    sm=lambda a,w=4:np.convolve(np.pad(a,w,'edge'),np.ones(2*w+1)/(2*w+1),'valid')
    L=bpb if bpb>=3 else 2*bpb                                   # beats of the repetition unit; 4 in training
    dl=np.log2(1+ng);ts=(top-top.mean())/12;bp=(k+b0)%bpb;slot={4:[0,1,2,3],3:[0,1,3],2:[0,2]}.get(bpb);ph=np.array([slot[a] if slot else a%4 for a in bp])
    X=[dl/2,np.log2(1+nn)/3,on,off,ts,(bot-bot.mean())/12,(mean-mean.mean())/12,hastop,np.log2(1+lhn)/2,ga/2-.5,gb-.5,np.log2(1+mi)/2,np.log2(1+ms)/2,pcc,nov(dl),nov(mean)/12,nov(top)/12,rep(L),rep(2*L),rep(4*L),rep(8*L)]
    X+=[(ph==j)*1. for j in range(4)]+[np.exp(-(nb-1-k)/4),np.exp(-(nb-1-k)/16),np.exp(-k/4),np.exp(-k/16),k/nb,np.full(nb,np.log2(bpm/90)),np.clip(np.r_[0,np.diff(top)]/12,-2,2),sm(dl-dl.mean()),sm(ts)]
    return np.stack(X,0).astype(np.float32),b0
def conv(x,w,b,d):
    C,n=x.shape;K=w.shape[2];pad=d*(K//2);y=np.zeros((w.shape[0],n),np.float32);z=np.pad(x,((0,0),(pad,pad)))
    for j in range(K):y+=w[:,:,j]@z[:,j*d:j*d+n]
    return y+b[:,None]
def tempo_net(X,J,nets):
    """mean over nets of [log tempo vs song median, log tempo vs 33-beat trend (diagnostic), sigma]"""
    O=0
    for N in nets:
        h=conv(X,N['i.w'],N['i.b'],1)
        for l,d in enumerate(J['dilations']):h=h+conv(gelu(conv(h,N[f'c{l}.w'],N[f'c{l}.b'],d)),N[f'p{l}.w'],N[f'p{l}.b'],1)
        o=conv(h,N['o.w'],N['o.b'],1);O=O+np.stack([o[0],o[1],softplus(o[2])+.006])/len(nets)
    return O
def tempo_post(O,strength=1.,lo=-.10,hi=.012,rise=.025):
    n=O.shape[1];y=O[0].astype(float);s=O[2].astype(float);y=np.convolve(np.pad(y,2,'edge'),np.array([1,2,3,2,1])/9,'valid')
    ref=np.median(y[:max(1,n-16)] if n>24 else y);y=np.clip(strength*(y-ref),lo,hi)
    for j in range(1,n):y[j]=min(y[j],y[j-1]+rise)                # recovery after slowing: at most +2.5 % per beat
    for j in range(n-2,-1,-1):y[j]=min(y[j],y[j+1]+.04)           # slowing down: at most 4 % per beat (starts earlier instead)
    return y,s
def tempo(q,p,bpm,bpb=4,strength=1.,M=None):
    J,nets=M or load('tempo.json');X,b0=tempo_features(q,p,bpm,bpb);O=tempo_net(X,J,nets);y,s=tempo_post(O,strength)
    return dict(first_beat=b0,log_tempo=y,sigma=s,confidence=np.abs(O[0])/(np.abs(O[0])+s),song_confidence=float((O[0]**2).mean()/((O[0]**2).mean()+(s**2).mean())),X=X,raw=O)
# ---------------------------------------------------------------- asynchrony
def hand_split(p):
    n=len(p)
    if n>1:
        g=np.diff(p);j=int(np.argmax(g))
        if p[-1]-p[0]>12 and g[j]>=5:return (np.arange(n)>j).astype(int)
        if p[-1]-p[0]>14:return (np.asarray(p)>=60).astype(int) if p[0]<60<=p[-1] else (np.arange(n)>j).astype(int)
    return np.full(n,int(np.mean(p)>=60))
def async_features(q,p,v,bpm):
    """list of groups with >=2 notes: (start index, n, hands, X[n,32])"""
    q=np.asarray(q,float);p=np.asarray(p,float);v=np.asarray(v,float);u,i,c=np.unique(q,return_index=True,return_counts=True);G=len(u);Hh=[hand_split(p[a:a+n]) for a,n in zip(i,c)]
    prv=np.full((G,2),-1);nxt=np.full((G,2),-1)
    for h in(0,1):
        l=-1
        for g in range(G):
            prv[g,h]=l
            if (Hh[g]==h).any():l=g
        l=-1
        for g in range(G-1,-1,-1):
            nxt[g,h]=l
            if (Hh[g]==h).any():l=g
    cen=lambda g,h:p[i[g]:i[g]+c[g]][Hh[g]==h].mean();T=lambda d:math.log2(1+min(max(d,0),48)/3);out=[]
    for g in range(G):
        a,n=i[g],c[g]
        if n<2:continue
        P,V,h=p[a:a+n],v[a:a+n],Hh[g];prev=set(p[i[g-1]:i[g-1]+c[g-1]].tolist()) if g>0 and u[g]-u[g-1]<=6 else ();ph=(u[g]%12)/12*2*math.pi;X=[]
        for j in range(n):
            x=h[j];S=P[h==x];o=V[h!=x];r=(S<P[j]).sum();d=lambda a,b:T(u[a]-u[b]) if a>=0 and b>=0 else T(48)
            X.append([V[j]/64-1,(V[j]-V.max())/20,(V[j]-V[-1])/20,(V[j]-V.mean())/20,(P[j]-60)/24,(P[-1]-P[j])/24,(P[j]-P[0])/24,j==n-1,j==0,min(n,10)/5-.6,(P[-1]-P[0])/36,min(P[j+1]-P[j],24)/12 if j<n-1 else 0,min(P[j]-P[j-1],24)/12 if j else 0,x,x==h[-1],len(S)/3-.7,(S[-1]-S[0])/12,P[j]==S[-1],P[j]==S[0],r/max(1,len(S)-1),
              d(g,g-1),d(g+1,g) if g<G-1 else T(48),d(g,prv[g,x]),d(nxt[g,x],g),P[j] in prev,np.clip((cen(g,x)-cen(prv[g,x],x))/12,-2,2) if prv[g,x]>=0 else 0,math.sin(ph),math.cos(ph),u[g]%48==0,u[g]%12!=0,math.log2(bpm/90),(V[j]-o.mean())/20 if len(o) else 0])
        out.append((a,n,h,np.array(X,np.float32),u[g]))
    return out
def async_net(X,N):
    """X [n,32] of one group -> mu (ms, arbitrary common offset), s (ms sd per note), hsd (ms sd per hand)"""
    h=gelu(X@N['a.w'].T+N['a.b']);g=np.broadcast_to(h.mean(0),h.shape);o=gelu(np.concatenate([h,g],1)@N['b.w'].T+N['b.b'])@N['c.w'].T+N['c.b']
    return o[:,0]*32,(softplus(o[:,1])+.02)*32,float(softplus(o[:,2].mean()))*32
class Rng:                                                          # mulberry32, same as the common JS snippet
    def __init__(s,a):s.a=a&0xffffffff
    def __call__(s):
        im=lambda a,b:(a*b)&0xffffffff
        s.a=(s.a+0x6D2B79F5)&0xffffffff;t=s.a;t=im(t^(t>>15),t|1);t^=(t+im(t^(t>>7),t|61))&0xffffffff;return ((t^(t>>14))&0xffffffff)/4294967296
    def n(s):return math.sqrt(-2*math.log(1-s()))*math.cos(2*math.pi*s())
def asynchrony(q,p,v,bpm,mean=1.,spread=1.,cap=25.,seed=1,M=None):
    """ms offset per note, highest note of each group stays at 0 (on the grid); positive = later. Skip groups with a written arpeggio."""
    J,(N,)=M or load('async.json');q=np.asarray(q,float);out=np.zeros(len(q));u=np.unique(q);R=Rng(seed);ar=[0.,0.]
    for a,n,h,X,uq in async_features(q,p,v,bpm):
        mu,s,hs=async_net(X,N);y=mean*mu
        for k in(0,1):ar[k]=.85*ar[k]+math.sqrt(1-.85**2)*R.n()
        zh=[.5*ar[k]+math.sqrt(.75)*R.n() for k in(0,1)]
        y=y+spread*(s*np.array([max(-2,min(2,R.n())) for _ in range(n)])+hs*np.array([zh[k] for k in h]))
        y=y-y[-1];j=np.searchsorted(u,uq);gap=(u[j+1]-uq)*5000/bpm if j+1<len(u) else 1e9;m=min(cap,.25*gap);out[a:a+n]=np.clip(y,-m,m)
    return out
