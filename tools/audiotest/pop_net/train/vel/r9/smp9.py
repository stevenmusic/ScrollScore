"""sample decoders (or an ensemble a+b+c) on the validation songs and run the critics. smp9.py g|o dir/tag[+dir/tag] ...   g = Gaussianised targets"""
import sys;mode,*SP=sys.argv[1:];sys.argv=['x']
import warnings;warnings.filterwarnings('ignore')
import base,types,torch,math
from base import *
torch.set_num_threads(1);NXN=44 if mode=='p' else 32
if mode=='p':import gen9 as gen3
else:import gen3
s=open('r3/dec.py').read().replace('NX=32',f'NX={NXN}').replace("HD=pickle.load(open('/home/user/work/vel/r3/dec32.pkl','rb'))",'HD=None');dec=types.ModuleType('dec');exec(s,dec.__dict__)
DV=[{**d,'L':48} for d in pickle.load(open({'g':'r9/dvalg.pkl','p':'r9/dvalp.pkl'}[mode] if mode in 'gp' else 'r9/dval.pkl','rb'))];dec.HD=DV[0]['H'].shape[1]
def net(t):
    c=torch.load(t+'.pt');n=dec.Dec(**c['cfg']);n.load_state_dict(c['sd']);n.eval();return n
NET={t:net(t) for sp in SP for t in sp.split('+')}
def sample(ns,r,seed,tau=1.,clip=2.5):
    g=np.random.default_rng(seed);H=torch.tensor(r['H']);st=[None]*len(ns)
    def step(x,i):
        k=g.integers(len(ns));xx=torch.tensor(x)[None,None]
        for j,n in enumerate(ns):
            o,st[j]=n(xx,H[i][None,None],st[j])
            if j==k:q=o[0,0].numpy().astype(float);K=n.K
        w=np.exp(q[:K]-q[:K].max());w/=w.sum();m=q[K:2*K];s=np.exp(q[2*K:].clip(-3.5,1.5));c=g.choice(K,p=w);return min(3.5,max(-3.5,m[c]+s[c]*np.clip(g.standard_normal(),-clip,clip)))
    with torch.no_grad():return gen3.ctx(r,r['mu'],r['sd'],None,step)[1]
def job(a):return sample([NET[t] for t in a[0].split('+')],DV[a[1]],a[1])
if __name__=='__main__':
    P={}
    with Pool(4) as p:
        for sp in SP:
            U=p.map(job,[(sp,i) for i in range(len(DV))],chunksize=2);pickle.dump(U,open('r9/u_'+sp.replace('/','_')+'.pkl','wb'));P[sp[-40:]]=[gz(64+8.5*(d['mu']+d['sd']*u)) for d,u in zip(DV,U)]
    import e9;e9.go(P,[gz(h) for h in e9.H0])
