"""sample decoders on validation songs and ask the critic (no App in between). usage: smp.py tag:tau ..."""
import sys;sys.path[:0]=['/home/user/work/vel','/home/user/work/vel/r2','/home/user/work/vel/r3']
import dec,gen3,gen2,torch,numpy as np,pickle,math,json,time
from common import *
from multiprocessing import Pool
torch.set_num_threads(1)
D=[{**d,'L':48} for d in dec.HD['val']];dec.HD=D[0]['H'].shape[1]
def net(tag):
    c=torch.load(f'r3/{tag}.pt');n=dec.Dec(**c['cfg']);n.load_state_dict(c['sd']);n.eval();return n
def sample(n,r,tau,seed,clip=2.5):
    g=np.random.default_rng(seed);H=torch.tensor(r['H']);st=[None];K=n.K
    def step(x,i):
        o,st[0]=n(torch.tensor(x)[None,None],H[i][None,None],st[0]);o=o[0,0].numpy().astype(float);w=np.exp(o[:K]-o[:K].max());w/=w.sum();m=o[K:2*K];s=np.exp(o[2*K:].clip(-3.5,1.5));k=g.choice(K,p=w)
        e=(w*m).sum();return min(3.5,max(-3.5,e+tau*(m[k]-e+s[k]*np.clip(g.standard_normal(),-clip,clip))))
    with torch.no_grad():_,u=gen3.ctx(r,r['mu'],r['sd'],None,step)
    return u
def job(a):
    t,ta,i=a;return sample(NET[t],D[i],ta,i)
if __name__=='__main__':
    V=[x.split(':') for x in sys.argv[1:]];NET={t:net(t) for t,_ in V};I=range(len(D))
    with Pool(4) as p:
        for t,ta in V:
            t0=time.time();U=p.map(job,[(t,float(ta),i) for i in I],chunksize=2);pickle.dump(U,open(f'r3/u_{t}_{ta}.pkl','wb'));print(t,ta,'sd',np.concatenate(U).std().round(3),round(time.time()-t0),flush=True)
