import pickle,sys,numpy as np,torch,torch.nn as nn,torch.nn.functional as F,time,json
from met import *
from data import NF
tag=sys.argv[1];H=int(sys.argv[2]);seed=int(sys.argv[3]);EP=int(sys.argv[4]);dr=float(sys.argv[5]);torch.manual_seed(seed);np.random.seed(seed);torch.set_num_threads(1)
class Net(nn.Module):
    def __init__(s,h=48,dr=.2,dil=(1,2,4,8,16,1)):
        super().__init__();s.i=nn.Conv1d(NF,h,5,padding=2);s.dil=dil
        s.a=nn.ModuleList(nn.Conv1d(h,2*h,3,padding=d,dilation=d) for d in dil);s.b=nn.ModuleList(nn.Conv1d(h,h,1) for d in dil)
        s.o=nn.Conv1d(h,2,1);s.d=nn.Dropout(dr)
    def forward(s,x):
        h=F.relu(s.i(x))
        for a,b in zip(s.a,s.b):
            u,v=a(s.d(h)).chunk(2,1);h=h+b(torch.tanh(u)*torch.sigmoid(v))
        return s.o(F.relu(h))
if __name__=='__main__':
    D=pickle.load(open('/root/work/pd/d.pkl','rb'));VN=set(json.load(open('/root/work/pd/val.json')))
    tr=[r for r in D if r['fold']>1];va=[r for r in D if r['name'] in VN]
    net=Net(H,dr);opt=torch.optim.AdamW(net.parameters(),3e-3,weight_decay=.02);L=512;BS=24
    # 事先把特徵排成 torch
    for r in D:r['Xt']=torch.tensor(r['X'].T)
    N=sum(r['n'] for r in tr)//(L*BS)*2;sch=torch.optim.lr_scheduler.OneCycleLR(opt,4e-3,total_steps=EP*N)
    pw=np.array([r['n'] for r in tr],float);pw/=pw.sum();best=9;t0=time.time()
    def ev(ch):
        net.eval();ls=[];P=[]
        with torch.no_grad():
            for r in va:
                x=r['Xt'].clone()
                if not ch:x[63:65]=0
                o=net(x[None])[0].numpy();P.append(1/(1+np.exp(-o[0])));y,w=r['y'],r['w'];q=np.clip(P[-1],1e-5,1-1e-5);ls.append(-(w*(y*np.log(q)+(1-y)*np.log(1-q))).sum()/w.sum())
        return np.mean(ls),P
    for ep in range(EP):
        net.train()
        for _ in range(N):
            X=torch.zeros(BS,NF,L);Y=torch.zeros(BS,L);W=torch.zeros(BS,L);Dl=torch.full((BS,L),float('nan'))
            for j,i in enumerate(np.random.choice(len(tr),BS,p=pw)):
                r=tr[i];R=r
                if np.random.rand()<.2:
                    # 拿掉每小節第 4 拍(或第 3 拍)當 3/4
                    k3=np.random.choice([2,3]);kp=np.where((np.arange(r['n'])//4)%4!=k3)[0]
                    X3=r['Xt'][:,kp].clone()
                    if k3==2:X3[36:52]=0;X3[36+np.arange(len(kp))%12,np.arange(len(kp))]=1
                    r=dict(n=len(kp),Xt=X3,y=r['y'][kp],w=r['w'][kp],d=r['d'][kp])
                a=16*np.random.randint(0,max(1,(r['n']-L)//16+1));m=min(L,r['n']-a);x=r['Xt'][:,a:a+m].clone();k=np.random.randint(12)
                for g in(0,12,24):x[g:g+12]=x[g:g+12].roll(k,0)
                if np.random.rand()<.5:x[63:65]=0
                X[j,:,:m]=x;Y[j,:m]=torch.tensor(r['y'][a:a+m]);W[j,:m]=torch.tensor(r['w'][a:a+m]);Dl[j,:m]=torch.tensor(r['d'][a:a+m])
            o=net(X);l=(F.binary_cross_entropy_with_logits(o[:,0],Y,reduction='none')*W).sum()/W.sum()
            k=(Y>0)&torch.isfinite(Dl);l2=(o[:,1][k]-Dl[k]*10).abs().mean()
            (l+.05*l2).backward();nn.utils.clip_grad_norm_(net.parameters(),1.);opt.step();opt.zero_grad();sch.step()
        a,P=ev(1);b,P0=ev(0)
        if (a+b)/2<best:best=(a+b)/2;torch.save(net.state_dict(),f'/root/work/pd/{tag}.pt');BP=(P,P0)
        if ep%3==2 or ep==EP-1:print(tag,ep,'%.4f %.4f best %.4f %ds'%(a,b,best,time.time()-t0),flush=True)
    pickle.dump(BP,open(f'/root/work/pd/{tag}.val','wb'))
    for nm,P in zip(('有和弦標記','沒有'),BP):
        for th in(.35,.4):rep(f'{tag} {nm} {th}',[score(r,p>th) for r,p in zip(va,P)])
