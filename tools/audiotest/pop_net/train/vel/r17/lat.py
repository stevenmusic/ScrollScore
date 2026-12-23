"""decoder with a per-song style vector (variational: free posterior per training song, prior N(0,1); at generation one random draw per song).
lat.py tag hid K ep ZD beta ; env HO=held-out fold (cross-fit) or -1, DROP, SEED"""
import sys,os,hashlib,pickle,time,math,numpy as np,torch,torch.nn as nn,types
torch.set_num_threads(int(os.environ.get('TH',1)));torch.manual_seed(int(os.environ.get('SEED',0)))
dec=types.ModuleType('dec');exec(open('/home/user/work/vel/r3/dec.py').read().replace("HD=pickle.load(open('/home/user/work/vel/r3/dec32.pkl','rb'))",'HD=96').replace('NX=32','NX=44').split('def main')[0],dec.__dict__)
class LDec(dec.Dec):
    def __init__(s,zd=8,**k):
        super().__init__(**k);s.cfg['zd']=zd;s.zd=zd;h=k['h'];s.zi=nn.Linear(zd,h,bias=False);s.zo=nn.Linear(zd,h,bias=False);nn.init.normal_(s.zi.weight,0,.02);nn.init.normal_(s.zo.weight,0,.02);s.z=None
    def forward(s,X,H,st=None):
        e=((X-s.xm)/s.xs).clamp(-6,6);e=torch.cat([e,torch.tanh(s.ph(s.dr((H-s.hm)/s.hs)))],-1);z=s.z if s.z is not None else X.new_zeros(X.shape[0],s.zd)
        e=torch.tanh(s.inp(e)+s.zi(z)[:,None]);g,st=s.g(s.dr(e),st)
        return s.o2(torch.relu(s.o1(s.dr(torch.cat([e,g],-1)))+s.zo(z)[:,None])),st
if __name__=='__main__':
    tag,h,K,ep,zd=sys.argv[1],*map(int,sys.argv[2:6]);beta=float(sys.argv[6]);HO=int(os.environ.get('HO',0));FO=lambda n:int(hashlib.md5(('x15'+n).encode()).hexdigest(),16)%4
    D=pickle.load(open('r15/dec.pkl','rb'));T=[d for d in D['train'] if FO(d['name'])!=HO];V=D['val'];del D;dec.prep(T);dec.prep(V)
    net=LDec(zd,h=h,K=K,hh=32,drop=float(os.environ.get('DROP',.2)));X=np.concatenate([d['X'][::5] for d in T]);H=np.concatenate([d['H'][::5] for d in T])
    net.xm.copy_(torch.tensor(X.mean(0)));net.xs.copy_(torch.tensor(X.std(0).clip(.05)));net.hm.copy_(torch.tensor(H.mean(0)));net.hs.copy_(torch.tensor(H.std(0).clip(.05)))
    G={};[G.setdefault(d['name'],[]).append(d) for d in T];GL=list(G.values());NS=len(GL);LN=torch.tensor([float(len(g[0]['y'])) for g in GL]);w=LN.numpy()/LN.sum().item();print(tag,'songs',NS,flush=True)
    qm=nn.Parameter(torch.zeros(NS,zd));ql=nn.Parameter(torch.full((NS,zd),-.5));C=192;BS=24;rng=np.random.default_rng(int(os.environ.get('SEED',0)));N=int(LN.sum())//(C*BS)
    opt=torch.optim.AdamW([dict(params=net.parameters()),dict(params=[qm,ql],lr=.03,weight_decay=0)],3e-3,weight_decay=1e-2);sch=torch.optim.lr_scheduler.OneCycleLR(opt,[4e-3,.03],total_steps=N*ep+1,pct_start=.15);t0=time.time();best=9
    pad=nn.utils.rnn.pad_sequence
    def vlat(D,steps=40):   # validation: fit each song's posterior on its first half, score the second half (how much the style vector carries over), and plain prior mean
        net.eval();r=[]
        for d in D[::3]:
            n=len(d['y']);k=n//2;m=torch.zeros(1,zd,requires_grad=True);l=torch.full((1,zd),-1.,requires_grad=True);o=torch.optim.Adam([m,l],.15)
            i=slice(max(0,k-600),k)
            for _ in range(steps):
                net.z=m+l.exp()*torch.randn_like(m);y,_=net(d['tX'][None,i],d['tH'][None,i]);kl=(.5*(m*m+(2*l).exp()-1)-l).sum();L=dec.nll(y[0],d['tu'][i],K).sum()+kl;o.zero_grad();L.backward();o.step()
            with torch.no_grad():
                a=[]
                for z in(torch.zeros(1,zd),m):net.z=z;y,_=net(d['tX'][None],d['tH'][None]);a.append(dec.nll(y[0,k:],d['tu'][k:],K).mean().item())
            r.append(a)
        net.zero_grad();net.z=None;net.train();return np.mean(r,0)
    for e in range(ep):
        L=[];KL=[];bt=beta*min(1,(e+1)/5)
        for _ in range(N):
            ix=rng.choice(NS,BS,p=w);b=[]
            for i in ix:
                g=GL[i];d=g[rng.integers(len(g))] if rng.random()<.5 else g[0];n=len(d['y']);a=int(rng.integers(0,max(1,n-C-32)));b.append((d,max(0,min(a,n-C-32))))
            f=lambda k:pad([d[k][a:a+C+32] for d,a in b],batch_first=True);u=f('tu');mk=pad([torch.ones(min(C+32,len(d['y'])-a)) for d,a in b],batch_first=True);mk[:,:32]=0
            m=qm[ix];l=ql[ix].clamp(-4,1);net.z=m+l.exp()*torch.randn_like(m);o,_=net(f('tX'),f('tH'));nl=(dec.nll(o,u,K)*mk).sum()/mk.sum();kl=((.5*(m*m+(2*l).exp()-1)-l).sum(1)/LN[ix]).mean()
            opt.zero_grad();(nl+bt*kl).backward();nn.utils.clip_grad_norm_(net.parameters(),1.);opt.step();sch.step();L.append(nl.item());KL.append(kl.item())
        net.z=None;v=dec.ev(net,V).mean();x=vlat(V) if e%3==2 or e==ep-1 else [0,0];print(tag,e,'%.4f kl/note %.4f val(z=0) %.4f | half: z=0 %.4f fitted %.4f'%(np.mean(L),np.mean(KL),v,*x),'postsd %.2f mean-sd %.2f'%(ql.exp().mean().item(),qm.std().item()),round(time.time()-t0),flush=True)
        torch.save(dict(cfg=net.cfg,sd=net.state_dict(),qm=qm.detach(),ql=ql.detach()),f'r17/{tag}.pt')
