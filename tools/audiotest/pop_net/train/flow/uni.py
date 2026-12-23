import sys;L=sys.argv[2:];sys.argv=['x',sys.argv[1]]+L;from appj import *
import ong;L=sys.argv[2:]
from sklearn.metrics import roc_auc_score as A
O={o['i']:ong.prep(o) for o in pickle.load(open('o.pkl','rb')) if o['split']==SETN};D={o['i']:o for o in pickle.load(open('d.pkl','rb'))};K={k['i']:k for k in pickle.load(open('k.pkl','rb'))}
with mp.Pool(4) as P:R=P.map(work,[(O[i],D[i],K[i],j) for j,i in enumerate(O)],chunksize=1)
R=[r[0] for r in R if r[0]]
N='sd absmean max min n>4 skew kurt ac1 ac2 ac3 ac4'.split()+[a+b for a in('b1','b3','b24','and','e','a') for b in('.m','.sd')]+['adj50','adj90','ratsd','memdiff']+['X%d'%c for c in SC]+['V0','V1','V2','ysd','ydabs','ydmax','ydmin']
B='sd min max dabs dmax dmin d2 ac1 ac2 ac4 ptpbar upbar dnbar nup ndn altern'.split()+['co%d'%c for c in judge.SC]+['cd%d'%c for c in judge.SC]
for j,NN in((0,N),(1,B)):
    h=np.concatenate([r['human'][j] for r in R])
    for l in L:
        a=np.concatenate([r[l][j] for r in R]);S=[]
        for f in range(h.shape[1]):
            x,y=h[:,f],a[:,f];x=x[~np.isnan(x)];y=y[~np.isnan(y)];S.append((A(np.r_[np.zeros(len(x)),np.ones(len(y))],np.r_[x,y]),NN[f],np.median(x),np.median(y)))
        S.sort(key=lambda s:-abs(s[0]-.5));print(['onset','half-bar'][j],l,' '.join('%s %.2f(%.2f→%.2f)'%s[1:2]+s[:1]+s[2:] if 0 else '%s %.2f(%.2f→%.2f)'%(s[1],s[0],s[2],s[3]) for s in S[:9]))
