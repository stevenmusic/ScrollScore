from base import *;import warnings;warnings.filterwarnings('ignore')
D9=pickle.load(open('r9/decp.pkl','rb'));B={r['name']:0 for r in R}
def wb(x,b):m=np.bincount(b,x)/np.maximum(1,np.bincount(b));return x-m[b],m
for f in('train','val'):
    S=[];T=[];Q=[]
    for d in D9[f]:
        if d['kind']!='base':continue
        b=np.asarray(d['q'])//48;a,am=wb(d['mu'],b);y,ym=wb(d['y'],b);S.append((a@y)/(a@a));Q.append(y.std()/a.std());k=np.bincount(b)>0;c=am[k]-am[k].mean();T.append(c@(ym[k]-ym[k].mean())/(c@c))
    print(f,'within-bar slope',np.mean(S).round(3),'bar slope',np.mean(T).round(3),'sd y/mu',np.mean(Q).round(2),len(S))
DV=pickle.load(open('r9/dvalg.pkl','rb'));U=pickle.load(open('r9/u_r9_H80.pkl','rb'))
V=[gz(64+8.5*(d['mu']+d['sd']*u)) for d,u in zip(DV,U)];FA=[mk(r,v)[0] for r,v in zip(R,V)];FH=[mk(r,gz(r['v']))[0] for r in R]
from sklearn.ensemble import HistGradientBoostingRegressor as HR
C=[NM.index(x) for x in['itv','itvnext','gap','pos','role','nch','rank','pitch','dens','fast','downbeat']];f=np.random.default_rng(0).permutation(75)%5;P=[None]*75
def ft(k):
    tr=np.nonzero(f!=k)[0];m=HR(max_iter=150,max_depth=5,learning_rate=.05,min_samples_leaf=300,l2_regularization=20).fit(np.concatenate([FA[i][:,C] for i in tr]),np.concatenate([FH[i][:,0]-FA[i][:,0] for i in tr]));return[(i,m.predict(FA[i][:,C])) for i in np.nonzero(f==k)[0]]
with Pool(4) as p:
    for z in p.map(ft,range(5)):
        for i,q in z:P[i]=q
d=np.concatenate([a[:,0]-b[:,0] for a,b in zip(FH,FA)]);q=np.concatenate(P);X=np.concatenate(FA);print('oof bias r',np.corrcoef(d,q)[0,1],'sd bias',q.std())
for n,g in(('role',X[:,NM.index('role')]),('rank-from-bottom',X[:,NM.index('rank')]),('nch',X[:,NM.index('nch')]),('pitch',X[:,NM.index('pitch')]//6*6),('pos',X[:,NM.index('pos')]),('dens',X[:,NM.index('dens')]//6*6),('fast',X[:,NM.index('fast')]),('itv',X[:,NM.index('itv')]//4*4)):
    print(n,' '.join('%g:%+.2f'%(u,d[g==u].mean()) for u in np.unique(g[~np.isnan(g)]) if (g==u).sum()>1500))
