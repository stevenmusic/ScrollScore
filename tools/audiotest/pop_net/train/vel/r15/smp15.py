"""sample decoders (dir/tag or a+b ensemble) on the 75 unseen songs; judges against humans without the transcriber's key error and ceiling. smp13.py tag... ; env SC=scale of the variation, SEQ=1 adds the sequence judge"""
import sys,os;SP=sys.argv[1:];sys.argv=['x'];sys.path[:0]=['/home/user/work/vel/r9','/home/user/work/vel/r13']
import warnings;warnings.filterwarnings('ignore')
import base,types,torch;from base import *
torch.set_num_threads(1);s=open('r3/dec.py').read().replace("HD=pickle.load(open('/home/user/work/vel/r3/dec32.pkl','rb'))",'HD=None');dec=types.ModuleType('dec');exec(s,dec.__dict__);import gen9
DV=pickle.load(open(os.environ.get('RD','r13')+'/dval.pkl','rb'));dec.HD=DV[0]['H'].shape[1];HV=pickle.load(open('r13/hv.pkl','rb'))
def gz2(v):v=np.asarray(v,float);v=v+np.random.default_rng(len(v)).random(len(v))-.5;return 64+8.5*norm.ppf((rankdata(v)-.5)/len(v))
HU=[gz2(HV[r['name']]) for r in R]
def net(t):
    c=torch.load(t+'.pt');dec.NX=len(c['sd']['xm']);n=dec.Dec(**c['cfg']);n.load_state_dict(c['sd']);n.eval();n.NI=dec.NX;return n
def sample(ns,r,seed,tau=1.,clip=2.5):
    g=np.random.default_rng(seed);H=torch.tensor(r['H']);st=[None]*len(ns)
    def step(x,i):
        k=g.integers(len(ns))
        for j,n in enumerate(ns):
            o,st[j]=n(torch.tensor(x[:n.NI])[None,None],H[i][None,None],st[j])
            if j==k:q=o[0,0].numpy().astype(float);K=n.K
        w=np.exp(q[:K]-q[:K].max());w/=w.sum();m=q[K:2*K];s=np.exp(q[2*K:].clip(-3.5,1.5));c=g.choice(K,p=w);return min(3.5,max(-3.5,m[c]+tau*s[c]*np.clip(g.standard_normal(),-clip,clip)))
    r=dict(r,L=48)
    with torch.no_grad():return gen9.ctx(r,r['mu'],r['sd'],None,step)[1]
def job(a):return sample([NET[t] for t in a[0].split('+')],DV[a[1]],a[1])
if __name__=='__main__':
    NET={t:net(t) for sp in SP for t in sp.split('+')};P={}
    with Pool(4) as p:
        for sp in SP:
            U=p.map(job,[(sp,i) for i in range(75)],chunksize=2);pickle.dump(U,open(os.environ.get('RD','r13')+'/u_'+sp.replace('/','_')+'.pkl','wb'))
            for sc in map(float,os.environ.get('SC','1').split()):P[f'{sp[-22:]} x{sc:g}']=[gz(64+8.5*(d['mu']+d['sd']*u*sc)) for d,u in zip(DV,U)]
    import e9;e9.go(P,HU)
