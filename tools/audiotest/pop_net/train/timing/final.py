import sys;SP=sys.argv[1];sys.path.insert(0,'/home/user/work/timing/export');sys.argv=['x',SP,'Hfull80']
import ref,pickle,numpy as np
print('=================== TEMPO',SP)
import traina as TA
from strata import end,mid,pe,long_,nov
from sklearn.ensemble import HistGradientBoostingRegressor as GB
from sklearn.linear_model import Ridge
tr,L=TA.sp['train'],TA.sp[SP];X=np.concatenate([o['X'][o['ok']] for o in tr]);Y=np.concatenate([o['y'][o['ok']] for o in tr]);Mt=ref.load('tempo.json')
raw=[ref.tempo_net(o['X'].T,*Mt).T for o in L];post=[np.stack([ref.tempo_post(r.T)[0]]*2,1) for r in raw]
P={'net':raw,'net+post':post}
for n,mk in(('gbdt',lambda:GB(max_iter=150,learning_rate=.04,max_leaf_nodes=12,min_samples_leaf=600,l2_regularization=20)),('ridge',lambda:Ridge(30))):
    m=[mk().fit(X,Y[:,j]) for j in(0,1)];P[n]=[np.stack([k.predict(o['X']) for k in m],1) for o in L]
f=lambda d:'EV %.3f [%.3f %.3f] r %s n %d'%(d['EV'],*d['EVci'],('%.3f [%.3f %.3f]'%(d['r'],*d['rci'])) if d['r'] is not None else '-',d['n'])
for nm,m in(('all',None),('last 16 beats',end),('interior',mid),('phrase ends',pe),('long notes',long_),('section change',nov)):
    for k in P:
        print('%-14s %-9s vs median: %s'%(nm,k,f(TA.metr(P[k],L,0,m)))+('' if k=='net+post' else ' | vs trend: '+f(TA.metr(P[k],L,1,m))))
print('human sd per song vs median %',np.percentile([100*o['y'][o['ok'],0].std() for o in L],[25,50,75]).round(2),'net+post',np.percentile([100*p[:,0].std() for p in post],[25,50,75]).round(2))
# paired EV difference net - gbdt
E=np.array([[((o['y'][:,0]-a[:,0]-(o['y'][:,0]-a[:,0])[o['ok']].mean())[o['ok']]**2).sum(),((o['y'][:,0]-b[:,0]-(o['y'][:,0]-b[:,0])[o['ok']].mean())[o['ok']]**2).sum(),((o['y'][:,0]-o['y'][o['ok'],0].mean())[o['ok']]**2).sum()] for o,a,b in zip(L,raw,P['gbdt'])]);g=np.random.default_rng(0).integers(0,len(E),(2000,len(E)));d=(E[g,1].sum(1)-E[g,0].sum(1))/E[g,2].sum(1);print('net minus gbdt EV %.3f [%.3f %.3f]'%((E[:,1]-E[:,0]).sum()/E[:,2].sum(),*np.percentile(d,[2.5,97.5])))
print('=================== ASYNC',SP)
import evalh as EH
from evalh import *
G_=pickle.load(open(W+'gbh.pkl','rb'))
o=rep('h_Hfull80');rep('h_Hpos');rep('h_Hvel');rep('h_Hfull80',diff);rep('h_Hfull80',~diff)
f_=lambda T:T[0][T[2]>0].numpy();mu=torch.zeros_like(K);xm=(T[0]*T[2][...,None]).sum(1,keepdim=True).expand_as(T[0])[T[2]>0].numpy()/T[2].sum(1,keepdim=True).expand_as(T[2])[T[2]>0].numpy()[:,None]
mu[M>0]=torch.from_numpy(G_.predict(np.concatenate([f_(T),xm],1)).astype(np.float32));tot_=(w*(pc(o[0])**2+varH(o)))
def evs(mh,b):q=np.stack([[(w[g_]*(2*r[g_]*mh[g_]-mh[g_]**2)).sum(),tot_[g_].sum()] for g_ in gs]);return q[b,0].sum(1)/q[b,1].sum(1)
b=np.random.default_rng(0).integers(0,len(gs),(1000,len(gs)));e1,e2=evs(pc(o[0]),b),evs(pc(mu),b);al=np.arange(len(gs))[None];print('GBDT latent EV %.3f [%.3f %.3f]; net-GBDT %.3f [%.3f %.3f]'%(evs(pc(mu),al)[0],*np.percentile(e2,[2.5,97.5]),evs(pc(o[0]),al)[0]-evs(pc(mu),al)[0],*np.percentile(e1-e2,[2.5,97.5])))
# distribution: simulate app output on the human songs, add transcriber artefact + frame grid, compare with observation
rn=np.random.default_rng(1);n=M.sum(1).numpy().astype(int);GG_=np.arange(len(n));Hn=H.numpy();Mn=M.numpy()
def sim(mean,spread,art=True):
    s,h_=o[1].numpy()*32,o[2].numpy()*32;t=lambda sh:rn.standard_normal(sh);tail=np.where(rn.random(K.shape)<.035,2.5,1.)
    y=mean*o[0].numpy()*32+spread*(s*np.clip(t(K.shape),-2,2)+h_[:,None]*np.where(Hn>0,t((len(n),1)),t((len(n),1))))
    y=np.clip(y-y[GG_,n-1][:,None],-25,25)
    if not art:return y
    y=y+muA.numpy()*32+sA.numpy()*32*tail*t(K.shape);u=rn.uniform(0,32,(len(n),1));return np.floor((y+u)/32)*32
def stat(k):
    d=np.abs(k[GG_,0]-k[GG_,n-1]);mk=np.where(Mn>0,k,np.nan);c3=n>=3;sd=np.nanstd(mk[c3],axis=1).mean();return [np.mean(d==0).round(3),np.mean(d==32).round(3),np.mean(d>=64).round(3),round(float(sd),2)]
ob=K.numpy()*32;print('P(top-bottom 0/1/2+ frames), mean within-chord sd (n>=3): human',stat(ob),'| model s=1',stat(sim(1,1)),'| mean only',stat(sim(1,0)),'| no asynchrony',stat(sim(0,0)))
y=sim(1,1,False);print('app offsets relative to top note, ms: p5/25/50/75/95',np.percentile(y[(Mn>0)&(np.arange(10)[None]!=(n-1)[:,None])],[5,25,50,75,95]).round(1))
