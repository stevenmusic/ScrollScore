import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier as H
from sklearn.metrics import roc_auc_score
sm=lambda a,w:np.convolve(np.pad(a,w,'edge'),np.ones(2*w+1)/(2*w+1),'valid')
SC=[0,2,4,6,9,12,13,14,15,17,21,23]
def feats(y,k,W=16,hop=6):
    """windows of 16 half-bars, away from ends; includes score context so that badly placed changes are visible"""
    n=len(y);ok=k['ok'];O=[];X=k['X']
    for a in range(4,n-W-8,hop):
        if ok[a:a+W].mean()<.95:continue
        w=y[a:a+W];w=(w-np.median(w)).clip(-.2,.2);d=np.diff(w);d2=np.diff(d);x=X[a:a+W];b=w.reshape(-1,4).mean(1);z=w-w.mean();nz=z.std()+2e-3
        co=[(z*(x[:,j]-x[:,j].mean())).mean()/nz/(x[:,j].std()+1e-2) for j in SC];cd=[(d*(np.diff(x[:,j]))).mean()/(d.std()+2e-3)/(np.diff(x[:,j]).std()+1e-2) for j in SC]
        O.append([w.std(),w.min(),w.max(),np.abs(d).mean(),d.max(),d.min(),np.abs(d2).mean(),(z[1:]*z[:-1]).mean()/nz**2,(z[2:]*z[:-2]).mean()/nz**2,(z[4:]*z[:-4]).mean()/nz**2,np.ptp(b),np.diff(b).max(),np.diff(b).min(),(d>.03).sum(),(d<-.03).sum(),np.abs(w[::2]-w[1::2]).mean()]+co+cd)
    return np.array(O,float).reshape(-1,16+2*len(SC))
def auc(Hu,A,reps=3,nf=6,cols=None):
    """Hu, A: lists of feature arrays per song"""
    if cols is not None:Hu=[h[:,cols] for h in Hu];A=[h[:,cols] for h in A]
    R=[]
    for s in range(reps):
        f=np.random.default_rng(s).permutation(len(Hu))%nf;P=[];Y=[]
        for j in range(nf):
            X=np.concatenate([q[i] for q in(A,Hu) for i in range(len(f)) if f[i]!=j]);l=np.r_[np.ones(sum(len(A[i]) for i in range(len(f)) if f[i]!=j)),np.zeros(sum(len(Hu[i]) for i in range(len(f)) if f[i]!=j))]
            m=H(max_iter=80,max_depth=3,learning_rate=.06,random_state=0).fit(X,l)
            for q,v in((A,1),(Hu,0)):
                z=np.concatenate([q[i] for i in range(len(f)) if f[i]==j]);P+=list(m.predict_proba(z)[:,1]);Y+=[v]*len(z)
        R.append(roc_auc_score(Y,P))
    return np.mean(R)
def corr(y,k):
    g=k['ok'].copy();g[:4]=0;g[-8:]=0;f=lambda x:sm(np.where(k['ok'],x,0),1);h=lambda x:x-sm(x,8);a,b=f(y),f(k['y']);c=lambda a,b:np.corrcoef(a[g],b[g])[0,1] if a[g].std()>1e-6 else np.nan;return c(a,b),c(h(a),h(b))
def shape(y,k):
    y=y[4:-8];y=y-np.median(y);b=y[:len(y)//2*2].reshape(-1,2).mean(1);d=np.diff(b);b2=sm(y,2);r=b2[4:]-b2[:-4]
    return [100*x for x in(b.std(),(y-sm(y,8)).std(),np.percentile(d,95),np.percentile(d,99),np.percentile(r,99),np.percentile(d,1),(np.abs(d)>.05).mean())]
SN='小節sd 局部sd 升p95 升p99 2小節升p99 降p1 跳>5%'.split()
