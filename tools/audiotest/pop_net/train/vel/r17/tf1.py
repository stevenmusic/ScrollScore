"""exact repeats: humans vs one-step samples given the HUMAN past vs free samples (all without the judges' processing)"""
import sys;sys.argv=['x','xa'];exec(open('r17/smp.py').read().split("if __name__")[0]);import att
NET=net17('r17/B6');NET.z=None;K=NET.K;torch.set_num_threads(1)
def free(i):
    g=np.random.default_rng(77+i);NET.z=torch.tensor(g.standard_normal((1,NET.zd))).float();return samp_att(NET,DV[i],i+555)
def go(i):
    d=dict(DV[i],L=48);n=len(d['y']);no=np.asarray(d['no']);o=np.lexsort((-np.arange(n),no));att.prepP([d]);att.dec.prep([d]);g=np.random.default_rng(i)
    uh=d['tu'].numpy().astype(float);NET.z=None
    with torch.no_grad():
        N,f=NET.keys(d['tH'][None],d['tP'][None]);I=d['tI'][None].long();M=NET.mem(f,d['tP'][None],d['tu'][None],I.clamp(min=0),(I>=0).float())
        Z=[None,'fit'];q=NET.head(d['tX'][None],N,M)[0][0].numpy().astype(float)
    w=np.exp(q[:,:K]-q[:,:K].max(1,keepdims=True));w/=w.sum(1,keepdims=True);s=np.exp(q[:,2*K:].clip(-3.5,1.5));c=(w.cumsum(1)<g.random((n,1))).sum(1).clip(max=K-1);r=np.arange(n);ut=np.clip(q[r,K+c]+s[r,c]*g.standard_normal(n).clip(-2.5,2.5),-3.5,3.5)
    uf=free(i)[o];mu,sd=np.asarray(d['mu'])[o],np.asarray(d['sd'])[o];P=d['tP'].numpy();t=P[:,3].astype(int);p=P[:,0].astype(int);ro=P[:,2].astype(int);y=[8.5*(mu+sd*u) for u in(uh,ut,uf)]
    h={};lb=np.full(n,-1);sp=np.full(n,-1);h2={}
    for k in range(n):lb[k]=h.get((t[k]-48,p[k]),-1);h[t[k],p[k]]=k;sp[k]=h2.get(p[k],-1);h2[p[k]]=k
    R=[]
    for J in(lb,sp):
        m=J>=0;b=J[m]
        for w_ in(.75,1.5,3,6,12):R+=[(abs(y[0][m]-y[0][b])<=w_).mean(),(abs(y[1][m]-y[0][b])<=w_).mean(),(abs(y[2][m]-y[2][b])<=w_).mean()]
    return R
with Pool(3) as p:R=np.array(p.map(go,range(88),chunksize=2)).reshape(88,2,5,3)
for j,nm in enumerate(('same place last bar','same key before')):
    for w,k in zip((.75,1.5,3,6,12),range(5)):
        a=R[:,j,k];d1=a[:,1]-a[:,0];d2=a[:,2]-a[:,0];se=lambda x:x.mean()/x.std()*88**.5;print(f'{nm:20s} |d|<={w:<4} human {a[:,0].mean():.3f}  one step {a[:,1].mean():.3f} (t {se(d1):+.1f})  free {a[:,2].mean():.3f} (t {se(d2):+.1f})')
