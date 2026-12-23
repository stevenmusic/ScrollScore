# which judge features give the App away: single-feature AUC, and judge AUC without that group
import sys;sys.argv=['appj','vs','A']
from appj import *
from sklearn.metrics import roc_auc_score as ra
names=open('/home/user/work/vs.txt').read().split();import ong;O={o['i']:ong.prep(o) for o in pickle.load(open('o.pkl','rb')) if o['split']=='vs'};D={o['i']:o for o in pickle.load(open('d.pkl','rb'))};K={k['i']:k for k in pickle.load(open('k.pkl','rb'))};I=[i for i in O if NM[i] in names and i in K]
L[:]=['A']
with mp.Pool(4) as P:R=[r[0] for r in P.map(work,[(O[i],D[i],K[i],j) for j,i in enumerate(I)]) if r[0]]
pickle.dump(R,open('tell.pkl','wb'))
TN='sd min max absd dmax dmin absd2 ac1 ac2 ac4 ptpbar dbarmax dbarmin nup ndown halfdiff'.split()+['c%d'%j for j in judge.SC]+['cd%d'%j for j in judge.SC]
ON='sd absm max min big skew kurt ac1 ac2 ac3 ac4 down_m down_s b3_m b3_s b24_m b24_s e8_m e8_s s2_m s2_s s4_m s4_s eq50 eq90 rrsd rep'.split()+['x%d'%c for c in OR.SC]+['v0','v1','v2','tsd','tabs','tmax','tmin']
for q,N,t in((1,TN,'half-bar'),(0,ON,'onset')):
    h=np.concatenate([r['human'][q] for r in R]);a=np.concatenate([r['A'][q] for r in R]);l=[]
    for j,n in enumerate(N):
        g,f=~np.isnan(h[:,j]),~np.isnan(a[:,j]);l.append((ra(np.r_[np.zeros(g.sum()),np.ones(f.sum())],np.r_[h[g,j],a[f,j]]),n,np.median(h[g,j]),np.median(a[f,j])))
    print(t);[print('  %-8s AUC %.2f human %.3f app %.3f'%(n,u,x,y)) for u,n,x,y in sorted(l,key=lambda z:-abs(z[0]-.5))[:14]]
