import torch,numpy as np,pickle,sys
from gen import *
def load(t):
    s,c=torch.load(f'g_{t}.pt');n=Net(*c);n.load_state_dict(s);n.eval();return n
def roll(nets,k,tau=1.,S=1,seed=0,V=None,clip=2.5):
    """S samples; returns [S,n] log tempo and the mean curve. ensemble = average of mixtures"""
    n=len(k['y']);g=np.random.default_rng(seed);V=k['V'] if V is None else V;X=torch.from_numpy(np.c_[k['X'],V,np.ones((n,1),np.float32)].T[None].astype(np.float32))
    with torch.no_grad():
        E=[a.enc(X) for a in nets];M=np.mean([m[0].numpy() for _,m in E],0)*.03;hs=[e[0].T for e,_ in E];st=[torch.zeros(1,S,a.cfg[2]) for a in nets];Y=np.zeros((S,n),np.float32);C=np.zeros(S,np.float32);mj,ms=k['mj'],k['ms']
        for t in range(n):
            H=np.zeros((S,NH),np.float32)
            for j in range(4):
                if t>j:H[:,j]=Y[:,t-1-j]
            if t:H[:,4]=C/t
            j=mj[t]
            if j>=0:H[:,6]=Y[:,j];H[:,5]=Y[:,j]-(Y[:,j-1] if j>0 else 0)
            H=torch.from_numpy(H/.03);q=torch.full((S,1),float(ms[t]));W=[];MU=[];SG=[]
            for i,a in enumerate(nets):
                z=torch.cat([hs[i][t].expand(S,-1),H,q],-1);r,st[i]=a.g(z[:,None],st[i]);w,mu,s=a.head(torch.cat([r[:,0],z],-1),H[:,0]);W.append(w.exp()/len(nets));MU.append(mu);SG.append(s)
            W,MU,SG=[torch.cat(x,1).numpy() for x in(W,MU,SG)];mean=(W*MU).sum(1);W=W/W.sum(1,keepdims=True)
            c=(W.cumsum(1)<g.random((S,1))).sum(1).clip(0,W.shape[1]-1);e=np.clip(g.standard_t(5,S),-clip*1.3,clip*1.3);y=MU[np.arange(S),c]+SG[np.arange(S),c]*e
            Y[:,t]=np.clip((mean+tau*(y-mean))*.03,-.3,.3);C+=Y[:,t]
    return Y,M
