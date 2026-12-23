"""the mean network knows its training songs too well, so the decoder never saw how large and how persistent the deviations are on a new song. Fine-tune the decoder on the 75 unseen songs (5 folds: tuned on 60, scored on the other 15). ft.py tag lr epochs drop"""
import sys;TG,LR,EP,DR=sys.argv[1],float(sys.argv[2]),int(sys.argv[3]),float(sys.argv[4]);sys.argv=['x'];sys.path[:0]=['/home/user/work/vel/r13'];from smp13 import *;import torch.nn as nn
FO=np.random.default_rng(7).permutation(75)%5
def tens(d):
    d=dict(d);o=np.lexsort((-np.arange(len(d['y'])),d['no']))
    return dict(X=torch.tensor(d['X'][o]),H=torch.tensor(d['H'][o]),u=torch.tensor(((d['y']-d['mu'])/d['sd']).clip(-3.5,3.5)[o],dtype=torch.float32))
def nl(n,d):o,_=n(d['X'][None,:,:n.NI],d['H'][None]);return dec.nll(o[0],d['u'],n.K).mean().item()
def fold(a):
    k,EP=a;torch.set_num_threads(1);torch.manual_seed(k);D=[tens(d) for d in DV];tr=[i for i in range(75) if FO[i]!=k or k==5];te=[i for i in range(75) if FO[i]==k];n=net(TG);n.dr.p=DR;g=np.random.default_rng(k);C=192;BS=16;w=np.array([len(D[i]['u']) for i in tr],float);N=int(w.sum())//(C*BS);w/=w.sum();opt=torch.optim.AdamW(n.parameters(),LR,weight_decay=.02);res=[]
    def ev():
        n.eval()
        with torch.no_grad():r=np.mean([nl(n,D[i]) for i in te]) if te else 0
        n.train();return r
    res.append(ev())
    for e in range(EP):
        for q in opt.param_groups:q['lr']=LR*(1-.8*e/EP)
        for _ in range(N):
            b=[(i,int(g.integers(0,max(1,len(D[i]['u'])-C-32)))) for i in g.choice(tr,BS,p=w)];f=lambda s:nn.utils.rnn.pad_sequence([D[i][s][a:a+C+32] for i,a in b],True);u=f('u');mk=nn.utils.rnn.pad_sequence([torch.ones(min(C+32,len(D[i]['u'])-a)) for i,a in b],True);mk[:,:32]=0
            o,_=n(f('X')[...,:n.NI],f('H'));l=(dec.nll(o,u,n.K)*mk).sum()/mk.sum();opt.zero_grad();l.backward();nn.utils.clip_grad_norm_(n.parameters(),1.);opt.step()
        res.append(ev())
    torch.save(dict(cfg=n.cfg,sd=n.state_dict()),f'r13/ft_{TG[4:]}_{k}.pt');return res
def smpl(i):n=net(f'r13/ft_{TG[4:]}_{FO[i]}');return sample([n],DV[i],i)
if __name__=='__main__':
    with Pool(4) as p:
        r=np.array(p.map(fold,[(k,EP) for k in range(5)],chunksize=1));print(TG,LR,'cv nll by epoch',r.mean(0).round(4),flush=True)
        U=p.map(smpl,range(75),chunksize=2);pickle.dump(U,open(f'r13/u_ft_{TG[4:]}.pkl','wb'))
    def rl(d):no=np.asarray(d['no']);q=np.asarray(d['p']);t=np.r_[no[1:]!=no[:-1],True];return np.where(t&(q>=60),2,(q>=60)*1)
    RL=[rl(d) for d in DV];rr=np.concatenate(RL);h=np.concatenate([(d['y']-d['mu'])/d['sd'] for d in DV]);z=np.concatenate(U);C=np.array([h[rr==k].mean()-z[rr==k].mean() for k in(0,1,2)]);print('role drift',C.round(3),'sd ratio',[(h[rr==k].std()/z[rr==k].std()).round(3) for k in(0,1,2)])
    import e9;e9.go({'ft':[gz(64+8.5*(d['mu']+d['sd']*u)) for d,u in zip(DV,U)],'ft+fix':[gz(64+8.5*(d['mu']+d['sd']*(u+C[k]))) for d,u,k in zip(DV,U,RL)]},HU)
