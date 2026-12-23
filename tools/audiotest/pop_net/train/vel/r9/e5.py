from base import *
import warnings;warnings.filterwarnings('ignore')
tr=pickle.load(open('r3/dec32.pkl','rb'))['train'];print('norm resid sd train',np.concatenate([((d['y']-d['mu'])/d['sd'])[::7] for d in tr]).std(),'val',np.concatenate([(d['y']-d['mu'])/d['sd'] for d in D]).std(),{k:np.shape(v) for k,v in tr[0].items() if hasattr(v,'shape')});del tr
U=pickle.load(open('r3/u_N64_1.pkl','rb'));Z=[d['mu']+d['sd']*u for d,u in zip(D,U)]
def V(s,sp=0,sq=0,ss=0,seed=0):
    g=np.random.default_rng(seed);o=[]
    for r,z in zip(R,Z):
        p=r['p'];pos=(r['q']-np.array([b*48 for b in r['ob'][r['no']]]))//6%8;k=np.arange(30,106,9);c=g.standard_normal(len(k));w=np.exp(-.5*((p[:,None]-k)/7)**2);f=(w@c)/np.sqrt((w**2).sum(1));e=g.standard_normal(8)
        o.append(np.clip(np.round(64+s*np.exp(ss*g.standard_normal())*z+sp*f+sq*e[pos]),1,127))
    return o
run({'s8':V(8),'s8.5':V(8.5),'s9':V(9),'p1':V(8.4,1),'p1.5':V(8.2,1.5),'p1q.7':V(8.2,1,.7),'p1q.7s.08':V(8.2,1,.7,.08),'p1.5q1':V(8,1.5,1),'p2':V(8,2)})
