import traina as A
from traina import *
def loss2(o,y,w):
    s=torch.nn.functional.softplus(o[:,2])+.006;e0=y[:,0]-o[:,0];e1=y[:,1]-o[:,1];z=e0.detach()
    m=torch.nn.functional.huber_loss(o[:,0],y[:,0],reduction='none',delta=.12)/.03**2+torch.nn.functional.huber_loss(o[:,1],y[:,1],reduction='none',delta=.1)/.02**2
    return ((m+.3*(2*torch.log1p(z*z/s**2/3)+torch.log(s)))*w).sum()/w.sum()
A.loss=loss2
from strata import end,mid,pe
tr,va=sp['train'],sp['val'];R=pickle.load(open(W+'aval.pkl','rb'))
for nm,ch,dil,dp in(('m16',16,(1,2,4,8,16),.2),('m24',24,(1,2,4,8,16),.3),('m24s',24,(1,2,4,8),.3)):
    P=0
    for seed in(0,1):
        net=TCN(ch,dil,dp);v=A.fit(net,tr,va,ep=50,lr=2e-3,seed=seed,log=nm,crop=256);torch.save((net.state_dict(),ch,dil),W+f'a_{nm}_{seed}.pt');Q=pred(net,va);R[f'{nm}_{seed}']=Q
        for t,m in(('all',None),('last16',end),('mid',mid)):print(nm,seed,round(v,4),sum(p.numel() for p in net.parameters()),t,[metr(Q,va,j,m)['EV'] for j in(0,1)],[metr(Q,va,j,m)['r'] for j in(0,1)],flush=True)
        P=[a+b/2 for a,b in zip(P,Q)] if seed else [q/2 for q in Q]
    print(nm,'ens',metr(P,va,0),metr(P,va,1),flush=True)
pickle.dump(R,open(W+'aval2.pkl','wb'))
