"""honest check of the bias correction: learn it on one half of the validation songs, judge only the other half (critic trained inside that half)"""
from base import *;import warnings;warnings.filterwarnings('ignore')
from sklearn.ensemble import HistGradientBoostingRegressor as HR
DV=pickle.load(open('r9/dvalg.pkl','rb'));C=[NM.index(x) for x in['itv','itvnext','gap','pos','role','nch','rank','pitch','dens','fast','downbeat']]
V=[gz(64+8.5*(d['mu']+d['sd']*u)) for d,u in zip(DV,pickle.load(open('r9/u_r9_H80.pkl','rb')))];A=[mk(r,v)[0] for r,v in zip(R,V)];H=[gz(r['v']) for r in R];FH=[mk(r,h) for r,h in zip(R,H)]
def job(a):
    sd,s=a;P=np.random.default_rng(sd+10).permutation(75);tr,te=(P[:38],P[38:])[::1 if s else -1];m=HR(max_iter=120,max_depth=5,learning_rate=.05,min_samples_leaf=300,l2_regularization=20).fit(np.concatenate([A[i][:,C] for i in tr]),np.concatenate([FH[i][0][:,0]-A[i][:,0] for i in tr]));o=[]
    for g in(0,1):
        X=[]
        for i in te:
            v=V[i].copy();v[np.lexsort((np.asarray(R[i]['p']),np.round(np.asarray(R[i]['q'])/3).astype(int)))]+=g*m.predict(A[i][:,C]);X.append(mk(R[i],v))
        o.append(strict(X,[FH[i] for i in te],seeds=2)[1])
    return o
with Pool(4) as p:Z=np.array(p.map(job,[(a,b) for a in(0,1) for b in(0,1)]));print(Z.round(3),'\nmean',Z.mean(0).round(3))
