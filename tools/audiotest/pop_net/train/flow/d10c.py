import sys;sys.argv=['x','vs']
from d10b import *
from d1 import FN
from sklearn.metrics import roc_auc_score as RA
if __name__=='__main__':
    m0=crit(0,'even','gb');S=[np.array([lo(m0,t[0])[0] for t in r['T']]) for r in R];Z=[np.array([np.random.default_rng(i*100+j).normal(size=2) for j in range(16)]) for i in range(len(R))]
    print('score~tempo z %.2f  score~loose z %.2f |loose z| %.2f'%tuple(np.nanmean([np.corrcoef(s,q)[0,1] for s,q in zip(S,Q)]) for Q in([z[:,0].clip(-2,1) for z in Z],[z[:,1] for z in Z],[abs(z[:,1]) for z in Z])))
    b=[r['T'][int(np.argmax(s))][0] for s,r in zip(S,R)];w=[t[0] for r in R for t in r['T']];B,W,H=np.concatenate(b),np.concatenate(w),np.concatenate([r['even'][0] for r in R]);f=lambda X,Y,j:RA(np.r_[np.zeros(np.isfinite(X[:,j]).sum()),np.ones(np.isfinite(Y[:,j]).sum())],np.r_[X[np.isfinite(X[:,j]),j],Y[np.isfinite(Y[:,j]),j]])
    q=sorted([(f(H,W,j),f(H,B,j),FN[j],np.nanmedian(H[:,j]),np.nanmedian(W[:,j]),np.nanmedian(B[:,j])) for j in range(42)],key=lambda z:-abs(z[0]-.5))
    for a in q[:22]:print('%-8s all %.2f picked %.2f | human %.3f all %.3f picked %.3f'%(a[2],a[0],a[1],*a[3:]))
