import numpy as np,torch,pickle,sys,math,time
from trainb import *
A=np.load(W+'seq.npy');I=A[:,0].astype(int);seq=set(I[(A[:,2]<.006)&(A[:,3]<8.6)]);hum=set(I[(A[:,3]>=9.5)&(A[:,2]<.3)&~((A[:,2]<.006)&(A[:,3]<8.6))])
ix=lambda *n:[FN.index(x) for x in n]
ACOL=ix('v','v_minus_max','v_minus_top','v_minus_mean','pitch','below_top','above_bottom','is_top','is_bottom','n','span','gap_up','gap_dn','rep_prev')
def sub(T,S):
    m=np.isin(T[4],list(S));mt=torch.from_numpy(m);return [z[mt] if torch.is_tensor(z) else z[m] for z in T]
def art(T,net):
    mu,s,h=run(net,T[0],T[2]);return mu,s
def pnll2(d,mu,sg):return pnll(d,mu,sg)
iu_=iu
def lossH(o,T,ix,muA,sA,noh=False):
    mu,s,h=o;i,j=iu;M=T[2][ix];K=T[1][ix];H=T[3][ix];w=M[:,i]*M[:,j];w=w/(M.sum(1,keepdim=True)-1).clamp_min(1)
    m=mu+muA[ix];v=s**2+sA[ix]**2;sg=torch.sqrt(v[:,i]+v[:,j]+(0 if noh else 2*h[:,None]**2*(H[:,i]!=H[:,j])))
    k=w>0;L=pnll((K[:,i]-K[:,j])[k].double(),(m[:,i]-m[:,j])[k].double(),sg[k].double())*w[k];return L.sum()/w[k].sum()
def fitH(net,tr,va,atr,ava,ep,bs=1024,lr=3e-3,log='',noh=False,zero_mu=False):
    opt=torch.optim.AdamW(net.parameters(),lr,weight_decay=1e-3);n=len(tr[0]);sch=torch.optim.lr_scheduler.OneCycleLR(opt,lr,total_steps=ep*(n//bs)+1);best=(9,None);t0=time.time()
    z=(lambda o:(o[0]*0,o[1],o[2])) if zero_mu else (lambda o:o)
    for e in range(ep):
        pm=torch.randperm(n);L=0
        for a in range(0,n-bs,bs):
            q=pm[a:a+bs];l=lossH(z(net(tr[0][q],tr[2][q])),tr,q,*atr,noh);opt.zero_grad();l.backward();torch.nn.utils.clip_grad_norm_(net.parameters(),1.);opt.step();sch.step();L+=l.item()
        with torch.no_grad():v=np.mean([lossH(z(net(va[0][q],va[2][q])),va,q,*ava,noh).item() for q in torch.arange(len(va[0])).split(8000)])
        if v<best[0]:best=(v,{k:x.clone() for k,x in net.state_dict().items()})
        print(log,e,round(L/(n//bs),5),round(v,5),round(time.time()-t0),'s',flush=True)
    net.load_state_dict(best[1]);return best[0]
zero=lambda T:(torch.zeros_like(T[1]),torch.zeros_like(T[1]))
if __name__=='__main__':
    tr,va=pack('train'),pack('val');st,sv,ht,hv=sub(tr,seq),sub(va,seq),sub(tr,hum),sub(va,hum)
    for n,T in(('seq tr',st),('seq va',sv),('hum tr',ht),('hum va',hv)):print(n,len(np.unique(T[4])),'songs',len(T[0]),'groups',flush=True)
    for name,cols,h,ep in(('Aconst',ix('n'),2,4),('A',ACOL,24,20)):
        an=Net(len(FN),h,cols);v=fitH(an,st,sv,zero(st),zero(sv),ep,log=name,noh=True);print('==',name,v,flush=True)
    torch.save((an.state_dict(),ACOL,24),W+'h_A.pt');at,av=art(ht,an),art(hv,an)
    VP=ACOL+ix('hand','same_hand_as_top','n_hand','span_hand','rank_hand','top_of_hand','bot_of_hand','v_other_hand')
    for name,cols,h,ep,zm in(('H0 zero-mean const',ix('n'),2,4,True),('Hpos',ix('is_top','is_bottom','below_top','above_bottom','n','span','hand','same_hand_as_top','rank_hand'),24,8,False),('Hvel',ix('v','v_minus_max','v_minus_top','v_minus_mean','n'),24,8,False),('Hvp',VP,32,12,False),('Hfull zero-mean',None,40,12,True),('Hfull',None,40,14,False),('Hfull80',None,80,14,False)):
        net=Net(len(FN),h,cols);v=fitH(net,ht,hv,at,av,ep,log=name,zero_mu=zm);torch.save((net.state_dict(),cols,h),W+f'h_{name.replace(" ","_")}.pt');print('==',name,round(v,5),sum(p.numel() for p in net.parameters()),flush=True)
