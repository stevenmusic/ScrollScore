"""independent judge: bidirectional GRU reading the notes themselves (no hand-made features). Songs = lists of (sixteenth, pitch, vel, role). auc over 64-note windows and per song (5 folds by song)."""
import torch,torch.nn as nn,numpy as np
from sklearn.metrics import roc_auc_score as AU
def enc(N):
    N=sorted(N,key=lambda x:(x[0],-x[1]));s=np.array([x[0] for x in N]);p=np.array([x[1] for x in N],float);v=np.array([x[2] for x in N],float);r=np.array([int(x[3]) for x in N])
    b=np.unique(s//16,return_inverse=True)[1];mb=np.bincount(b,v)/np.bincount(b);d=np.r_[0,np.diff(s)].clip(0,16);w=v-mb[b]
    return torch.tensor(np.c_[w/8.5,(mb[b]-v.mean())/8.5,(p-64)/14,np.r_[0,np.diff(p)].clip(-24,24)/10,np.r_[0,np.diff(w)]/8.5,d/4,d==0,r,np.sin(np.pi*s/8),np.cos(np.pi*s/8),s%4==0,s%2==0,p%12==0],dtype=torch.float32)
class J(nn.Module):
    def __init__(s,n,h=40):super().__init__();s.i=nn.Linear(n,h);s.g=nn.GRU(h,h,batch_first=True,bidirectional=True);s.d=nn.Dropout(.3);s.o=nn.Linear(2*h,1)
    def forward(s,x):return s.o(s.d(s.g(s.d(torch.tanh(s.i(x))))[0]))[...,0]
def fold(a):
    XA,XH,sd,k,ep=a;torch.set_num_threads(1);torch.manual_seed(sd*10+k);n=len(XA);f=np.random.default_rng(sd).permutation(n)%5;tr=np.nonzero(f!=k)[0];g=np.random.default_rng(sd);net=J(XA[0].shape[1]);S=64*3;N=max(1,sum(len(XA[i])+len(XH[i]) for i in tr)//(S*16))
    opt=torch.optim.AdamW(net.parameters(),4e-3,weight_decay=.05);sc=torch.optim.lr_scheduler.OneCycleLR(opt,5e-3,total_steps=N*ep+1);w=np.array([len(XA[i]) for i in tr],float);w/=w.sum()
    for _ in range(N*ep):
        B=[];Y=[]
        for i in g.choice(tr,8,p=w):
            a0=g.integers(0,max(1,min(len(XA[i]),len(XH[i]))-S))
            for X,y in((XA[i],1.),(XH[i],0.)):x=X[a0:a0+S].clone();x[:,2]+=.07*float(a0%5-2);B.append(x);Y.append(torch.full((len(x),),y))
        m=nn.utils.rnn.pad_sequence([torch.ones(len(x)) for x in B],True);o=net(nn.utils.rnn.pad_sequence(B,True));l=(nn.functional.binary_cross_entropy_with_logits(o,nn.utils.rnn.pad_sequence(Y,True),reduction='none')*m).sum()/m.sum();opt.zero_grad();l.backward();nn.utils.clip_grad_norm_(net.parameters(),1.);opt.step();sc.step()
    net.eval();P=[];Y=[]
    with torch.no_grad():
        for i in np.nonzero(f==k)[0]:
            for X,y in((XA[i],1),(XH[i],0)):
                q=net(X[None])[0].numpy()
                for c in range(0,len(q)-32,64):P.append(q[c:c+64].mean());Y.append(y)
    return P,Y
def judge(pool,A,H,seeds=2,ep=14):
    XA=[enc(x) for x in A];XH=[enc(x) for x in H];r=pool.map(fold,[(XA,XH,s,k,ep) for s in range(seeds) for k in range(5)],chunksize=1);return np.mean([AU(sum((r[s*5+k][1] for k in range(5)),[]),sum((r[s*5+k][0] for k in range(5)),[])) for s in range(seeds)])
