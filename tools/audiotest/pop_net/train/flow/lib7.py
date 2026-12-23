import torch,pickle,numpy as np,roll as LA
from gen import data
def M(nets,k):
    n=len(k['y']);X=torch.from_numpy(np.c_[k['X'],k['V'],np.ones((n,1),np.float32)].T[None].astype(np.float32))
    with torch.no_grad():return np.mean([a.enc(X)[1][0].numpy() for a in nets],0)*.03
if __name__=='__main__':
    dv=data(0)[1];N=[LA.load(x) for x in('b','d')];L=[]
    for k in dv:
        m=M(N,k);y=k['y'];ok=k['ok'];c=np.corrcoef(m[ok],y[ok])[0,1];a,b=np.flatnonzero(ok)[[0,-1]];L.append(dict(r=(y-m)[a:b+1],ok=ok[a:b+1],a=a+k['ix'][0]//2,c=c,f=np.r_[k['X'].mean(0),k['X'].std(0)],rep=(k['mj']>=0).mean()))
    print(len(L),'corr mean/human',np.median([l['c'] for l in L]),'sd r',np.percentile([l['r'][l['ok']].std() for l in L],[10,50,90]),'ok',np.mean([l['ok'].mean() for l in L]))
    pickle.dump(L,open('lib7.pkl','wb'))
