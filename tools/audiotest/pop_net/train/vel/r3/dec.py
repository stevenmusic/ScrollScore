# nonlinear autoregressive decoder of the residual (GRU over notes, chord top first, mixture of gaussians). usage dec.py tag hid K ep [use_h] [use_mem]
import torch,torch.nn as nn,pickle,numpy as np,sys,time,math
class Dec(nn.Module):
    def __init__(s,h=64,K=3,hh=32,uh=1,um=1,gru=1,drop=.1):
        super().__init__();s.cfg=dict(h=h,K=K,hh=hh,uh=uh,um=um,gru=gru,drop=drop);s.K=K
        for k,n in(('x',NX),('h',HD)):s.register_buffer(k+'m',torch.zeros(n));s.register_buffer(k+'s',torch.ones(n))
        s.ph=nn.Linear(HD,hh);s.inp=nn.Linear(NX+(hh if uh else 0),h);s.g=nn.GRU(h,h,batch_first=True) if gru else None;s.o1=nn.Linear(h*(2 if gru else 1),h);s.o2=nn.Linear(h,3*K);s.dr=nn.Dropout(drop)
        with torch.no_grad():s.o2.bias[K:2*K]=torch.linspace(-1,1,K);s.o2.bias[2*K:]=-.2
    def feat(s,X,H):
        x=((X-s.xm)/s.xs).clamp(-6,6)
        if not s.cfg['um']:x=torch.cat([x[...,:14],x[...,14:22]*0,x[...,22:]],-1)
        if s.cfg['uh']:x=torch.cat([x,torch.tanh(s.ph(s.dr((H-s.hm)/s.hs)))],-1)
        return torch.tanh(s.inp(x))
    def forward(s,X,H,st=None):
        e=s.feat(X,H)
        if s.g is not None:g,st=s.g(s.dr(e),st);e=torch.cat([e,g],-1)
        return s.o2(torch.relu(s.o1(s.dr(e)))),st
def nll(o,u,K,sc=0.):
    w=o[...,:K].log_softmax(-1);m=o[...,K:2*K];l=o[...,2*K:].clamp(-3.5,1.5)+sc
    return -torch.logsumexp(w-l-.5*((u[...,None]-m)/l.exp())**2,-1)   # without the .5*log(2 pi), like gen2
def ev(net,D,sc=0.):
    net.eval();r=[]
    with torch.no_grad():
        for d in D:o,_=net(d['tX'][None],d['tH'][None]);r.append(nll(o[0],d['tu'],net.K,sc).mean().item())
    net.train();return np.array(r)
def prep(D):
    for d in D:
        o=np.lexsort((-np.arange(len(d['y'])),d['no']))          # generation order: onset by onset, top note first (array order would leak the answer)
        for k in('X','H','y','mu','sd'):d[k]=d[k][o]
        d['tX']=torch.tensor(d['X']);d['tH']=torch.tensor(d['H']);d['tu']=torch.tensor(((d['y']-d['mu'])/d['sd']).clip(-3.5,3.5),dtype=torch.float32)
NX=32
HD=pickle.load(open('/home/user/work/vel/r3/dec32.pkl','rb'))
def main():
    global HD
    tag,h,K,ep,uh,um,gru=sys.argv[1],*map(int,sys.argv[2:8]);torch.set_num_threads(int(sys.argv[8]) if len(sys.argv)>8 else 1);torch.manual_seed(0);D=HD;prep(D['train']);prep(D['val']);T=D['train'];V=D['val'];HD=T[0]['H'].shape[1]
    net=Dec(h,K,uh=uh,um=um,gru=gru);X=np.concatenate([d['X'][::5] for d in T]);H=np.concatenate([d['H'][::5] for d in T])
    net.xm.copy_(torch.tensor(X.mean(0)));net.xs.copy_(torch.tensor(X.std(0).clip(.05)));net.hm.copy_(torch.tensor(H.mean(0)));net.hs.copy_(torch.tensor(H.std(0).clip(.05)))
    G={};[G.setdefault(d['name'],[]).append(d) for d in T];C=192;BS=24;rng=np.random.default_rng(0);N=sum(len(g[0]['y']) for g in G.values())//(C*BS)
    opt=torch.optim.AdamW(net.parameters(),3e-3,weight_decay=1e-2);sch=torch.optim.lr_scheduler.OneCycleLR(opt,4e-3,total_steps=N*ep+1,pct_start=.15);t0=time.time();best=9
    w=np.array([len(g[0]['y']) for g in G.values()],float);w/=w.sum();GL=list(G.values())
    for e in range(ep):
        L=[]
        for _ in range(N):
            b=[]
            for i in rng.choice(len(GL),BS,p=w):
                g=GL[i];d=g[rng.integers(len(g))] if rng.random()<.5 else g[0];n=len(d['y']);a=int(rng.integers(0,max(1,n-C-32)));b.append((d,max(0,min(a,n-C-32))))
            f=lambda k:torch.nn.utils.rnn.pad_sequence([d[k][a:a+C+32] for d,a in b],batch_first=True)
            u=f('tu');X=f('tX');mk=torch.nn.utils.rnn.pad_sequence([torch.ones(min(C+32,len(d['y'])-a)) for d,a in b],batch_first=True);mk[:,:32]=0
            o,_=net(X,f('tH'));l=(nll(o,u,K)*mk).sum()/mk.sum();opt.zero_grad();l.backward();nn.utils.clip_grad_norm_(net.parameters(),1.);opt.step();sch.step();L.append(l.item())
        v=ev(net,V).mean()
        if v<best:best=v;torch.save(dict(cfg=net.cfg,sd=net.state_dict()),f'r3/{tag}.pt')
        print(tag,e,round(np.mean(L),4),'val',round(v,4),round(time.time()-t0),flush=True)
    c=torch.load(f'r3/{tag}.pt');net.load_state_dict(c['sd']);S=[(ev(net,V,s).mean(),s) for s in(0,.04,.08,.12,.16)];print(tag,'BEST',round(best,4),'scale',min(S),'params',sum(p.numel() for p in net.parameters()),flush=True)
if __name__=='__main__':main()
