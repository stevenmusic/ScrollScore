"""critic for bar tempo: 8-bar windows of bar log tempo minus window median"""
import json,sys,numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier as H
from sklearn.metrics import roc_auc_score
L=open(sys.argv[1]).read().split()
def beats(p):
    b=np.array(json.load(open(p))['beats'],float);return b[:,-1] if b.ndim>1 else b
def F(b):
    v=-np.log(np.maximum(np.diff(b),.05));n=len(v)//4;v=v[:4*n].reshape(-1,4).mean(1)[2:-3];O=[]
    for i in range(0,len(v)-7,2):
        w=v[i:i+8];w=(w-np.median(w)).clip(-.2,.2);d=np.diff(w);O.append([w.std(),w.min(),w.max(),np.abs(d).mean(),d.max(),d.min(),(w[1:]*w[:-1]).mean()/(w.var()+1e-6),np.abs(np.diff(d)).mean()])
    return np.array(O).reshape(-1,8)
hu=[F(beats(f'xml/{n}.json')) for n in L]
print('human sd %.2f%% up %.2f%%'%tuple(100*np.median(np.concatenate(hu)[:,[0,4]],0)))
for a in sys.argv[2:]:
    x=[F(beats(f'nn/{a}/{n}.json')) for n in L];A=[]
    for s in range(3):
        f=np.random.default_rng(s).permutation(len(L))%6;P=[];Y=[]
        for k in range(6):
            tr=np.nonzero(f!=k)[0];te=np.nonzero(f==k)[0];X=np.concatenate([x[i] for i in tr]+[hu[i] for i in tr]);y=np.r_[np.ones(sum(len(x[i]) for i in tr)),np.zeros(sum(len(hu[i]) for i in tr))]
            m=H(max_iter=80,max_depth=3,learning_rate=.06,random_state=0).fit(X,y)
            for q,l in((x,1),(hu,0)):
                z=np.concatenate([q[i] for i in te]);P+=list(m.predict_proba(z)[:,1]);Y+=[l]*len(z)
        A.append(roc_auc_score(Y,P))
    print(a,'AUC %.3f'%np.mean(A),'sd %.2f%% up %.2f%%'%tuple(100*np.median(np.concatenate(x)[:,[0,4]],0)))
