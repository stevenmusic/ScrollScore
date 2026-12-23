"""is the systematic bias from the mean network (mu) or from the note generator? out-of-fold predictable part of human-x given score context"""
from base import *;import warnings;warnings.filterwarnings('ignore')
from sklearn.ensemble import HistGradientBoostingRegressor as HR
DV=pickle.load(open('r9/dvalg.pkl','rb'));C=[NM.index(x) for x in['itv','itvnext','gap','pos','role','nch','rank','pitch','dens','fast','downbeat']];f=np.random.default_rng(0).permutation(75)%5
def mod(t):return[gz(64+8.5*(d['mu']+d['sd']*u)) for d,u in zip(DV,pickle.load(open(f'r9/u_{t}.pkl','rb')))]
E={'mu only':[64+8.5*d['mu'] for d in DV],'G80':mod('r9_G80'),'H80':mod('r9_H80'),'ens':mod('r9_H80+r9_H64+r9_H96')}
Z={k:[mk(r,v)[0] for r,v in zip(R,V)] for k,V in E.items()};FH=[mk(r,gz(r['v']))[0] for r in R]
def ft(a):
    A,B,k=a;A=Z[A];B=FH if B=='H' else Z[B];tr=np.nonzero(f!=k)[0];te=np.nonzero(f==k)[0];h=lambda I:(np.concatenate([A[i][:,C] for i in I]),np.concatenate([B[i][:,0]-A[i][:,0] for i in I]))
    X,y=h(tr);m=HR(max_iter=120,max_depth=5,learning_rate=.05,min_samples_leaf=300,l2_regularization=20).fit(X,y);X,y=h(te);return y,m.predict(X)
with Pool(4) as p:
    for A,B in(('mu only','H'),('G80','H'),('H80','H'),('ens','H'),('mu only','H80'),('G80','H80')):
        o=p.map(ft,[(A,B,k) for k in range(5)]);y,q=map(np.concatenate,zip(*o));print(f'{A:8s} -> {B:4s} r {np.corrcoef(y,q)[0,1]:.3f} predictable sd {np.sqrt(max(0,np.cov(y,q)[0,1])):.2f}  total sd {y.std():.2f}',flush=True)
import e9
V=mod('r9_H80');W=[None]*75
def cor(k):
    tr=np.nonzero(f!=k)[0];A=Z['H80'];m=HR(max_iter=120,max_depth=5,learning_rate=.05,min_samples_leaf=300,l2_regularization=20).fit(np.concatenate([A[i][:,C] for i in tr]),np.concatenate([FH[i][:,0]-A[i][:,0] for i in tr]));return[(i,m.predict(A[i][:,C])) for i in np.nonzero(f==k)[0]]
def order(r):  # F sorts by (step,pitch): map back
    s=np.round(np.asarray(r['q'])/3).astype(int);return np.lexsort((np.asarray(r['p']),s))
P={g:[None]*75 for g in(1.,1.6)}
with Pool(4) as p:
    for z in p.map(cor,range(5)):
        for i,q in z:
            for g in P:v=V[i].copy();v[order(R[i])]+=g*q;P[g][i]=v
e9.go({'fix x%g'%g:x for g,x in P.items()},[gz(r['v']) for r in R])
