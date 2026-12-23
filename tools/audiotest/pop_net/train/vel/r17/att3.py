"""att2.py + "as loud as before" components: the mixture can put weight on the exact loudness of an earlier note (same key, same place one bar ago, chord neighbour ...).
LDec + learned memory: kernel regression over the song's own earlier notes (same place / key / role / similar score context -> how did I play it before), heads of learned metric.
att.py tag hid K ep zd beta heads hist ; env HO DROP SEED"""
import sys,os;sys.path[:0]=['/home/user/work/vel/r17'];import lat;from lat import *
LK={'34':36,'68':36,'128':72}
class ADec(nn.Module):
    def __init__(s,zd=16,h=128,K=6,hh=32,hd=6,d=6,drop=.2,**_):
        super().__init__();s.cfg=dict(zd=zd,h=h,K=K,hh=hh,hd=hd,d=d,drop=drop,att=1);s.K=K;s.zd=zd;s.hd=hd;s.d=d
        for k,n in(('x',44),('h',96)):s.register_buffer(k+'m',torch.zeros(n));s.register_buffer(k+'s',torch.ones(n))
        s.ph=nn.Linear(96,hh);s.f=nn.Linear(hh+3,hd*d);s.b=nn.Parameter(torch.randn(hd,4)*.3+torch.tensor([1.,.5,1.,2.]));s.t=nn.Parameter(torch.linspace(-3,0,hd));s.c=nn.Parameter(torch.linspace(-1,2,hd));s.a=nn.Parameter(torch.zeros(hd))
        s.inp=nn.Linear(44+hh+2*hd,h);s.zi=nn.Linear(zd,h,bias=False);s.zo=nn.Linear(zd,h,bias=False);s.g=nn.GRU(h,h,batch_first=True);s.o1=nn.Linear(2*h,h);s.o2=nn.Linear(h,3*K);s.dr=nn.Dropout(drop);s.z=None;s.dm=None;s.Di=nn.Parameter(torch.zeros(h));s.Do=nn.Parameter(torch.zeros(h));s.oc=nn.Linear(h,NK);s.cw=nn.Parameter(torch.full((NK,),-2.))
        nn.init.zeros_(s.oc.weight);nn.init.constant_(s.oc.bias,-5.);nn.init.normal_(s.zi.weight,0,.02);nn.init.normal_(s.zo.weight,0,.02);nn.init.normal_(s.f.weight,0,.1)
        with torch.no_grad():s.o2.bias[K:2*K]=torch.linspace(-1,1,K);s.o2.bias[2*K:]=-.2
    def keys(s,H,pr):   # H hidden of the mean net, pr = (pitch, pos, role, time in 1/48 whole)
        n=torch.tanh(s.ph(s.dr((H-s.hm)/s.hs)));p,ps=pr[...,0:1],pr[...,1:2];return n,s.f(torch.cat([n,(p-60)/12,torch.sin(ps/6*math.pi),torch.cos(ps/6*math.pi)],-1))
    def mem(s,f,P,u,I,ma):   # I [B,T,C] indices of the remembered notes into f/P/u, ma mask
        B,T,C=I.shape;S=f.shape[1];o=(torch.arange(B)*S)[:,None,None];J=(I+o).view(-1);g=lambda x:x.reshape(B*S,-1)[J].view(B,T,C,-1)
        M0=S-T;q=f[:,M0:].view(B,T,1,s.hd,s.d);k=g(f).view(B,T,C,s.hd,s.d);l=-((q-k)**2).sum(-1);pq=P[:,M0:,None];pk=g(P);d=pq[...,0]-pk[...,0]
        F4=torch.stack([d==0,d%12==0,pq[...,1]==pk[...,1],pq[...,2]==pk[...,2]],-1).to(f.dtype)-1
        l=l+F4@s.b.T-torch.exp(s.t)*torch.log1p((pq[...,3]-pk[...,3]).clamp(min=0)/12)[...,None]+s.a
        w=torch.exp(l.clamp(max=10))*ma[...,None];sw=w.sum(2);c=torch.exp(s.c);return torch.cat([(w*g(u)).sum(2)/(sw+c),sw/(sw+c)],-1)
    def head(s,X,n,m,st=None):
        x=((X-s.xm)/s.xs).clamp(-6,6);z=s.z if s.z is not None else X.new_zeros(X.shape[0],s.zd);e=torch.tanh(s.inp(torch.cat([x,n,m],-1))+s.zi(z)[:,None]+(0 if s.dm is None else s.dm*s.Di));g,st=s.g(s.dr(e),st)
        r=torch.relu(s.o1(s.dr(torch.cat([e,g],-1)))+s.zo(z)[:,None]+(0 if s.dm is None else s.dm*s.Do));return torch.cat([s.o2(r),s.oc(r)],-1),st
    def forward(s,X,H,P,u,I,ma):
        n,f=s.keys(H,P);M0=H.shape[1]-X.shape[1];return s.head(X,n[:,M0:],s.mem(f,P,u,I,ma))[0]
GR=[(12,lambda p,c,r:p),(12,lambda p,c,r:(c,r)),(8,lambda p,c,r:(c,p)),(8,lambda p,c,r:(p%12,r)),(8,lambda p,c,r:r)];NC=sum(g[0] for g in GR);NK=5
def cop(P,L):   # the earlier notes a pianist may simply repeat: same key, same key same place a bar ago, same role same place a bar ago, the chord note above, same role before
    n=len(P);J=np.full((n,NK),-1,np.int32);a={};b={};c={};r={};Q=P.astype(int).tolist()
    for i,(p,_,ro,t) in enumerate(Q):
        J[i]=a.get(p,-1),b.get((t-L,p),-1),c.get((t-L,ro),-1),i-1 if i and Q[i-1][3]==t else -1,r.get(ro,-1);a[p]=i;b[t,p]=i;c[t,ro]=i;r[ro]=i
    return J
def nllc(o,u,K,cu,cw,sd):   # cu [..,NK] loudness of the candidates in units of this note (nan = none), widths exp(cw) in units of the song's loudness
    m=torch.isfinite(cu);w=torch.cat([o[...,:K],o[...,3*K:].masked_fill(~m,-1e9)],-1).log_softmax(-1);l=torch.cat([o[...,2*K:3*K].clamp(-3.5,1.5),(cw.clamp(-4,0)-torch.log(sd)[...,None])],-1);x=torch.cat([o[...,K:2*K],torch.nan_to_num(cu)],-1)
    return -torch.logsumexp(w-l-.5*((u[...,None]-x)/l.exp())**2,-1)
def cand(P):   # earlier notes worth remembering: same key, same place and role, same place and key, same note name and role, same role just before
    n=len(P);I=np.full((n,NC),-1,np.int32);h=[{} for _ in GR];R=P.astype(int).tolist()
    for i,(p,c,r,_) in enumerate(R):
        S=[];
        for g,(m,k) in enumerate(GR):S+=h[g].get(k(p,c,r),())[-m:]
        S=sorted(set(S));I[i,:len(S)]=S
        for g,(m,k) in enumerate(GR):h[g].setdefault(k(p,c,r),[]).append(i)
    return I
def prepP(D):   # before dec.prep (which reorders)
    for d in D:
        L=LK.get(d['kind'],48);no=d['no'];p=d['p'];top=np.r_[no[1:]!=no[:-1],True];bot=np.r_[True,no[1:]!=no[:-1]];ro=np.where(top&(p>=60),0,np.where(bot&(p<60),1,np.where(p>=60,2,3)))
        o=np.lexsort((-np.arange(len(p)),no));d['tP']=torch.tensor(np.stack([p,d['q']-d['ob'][no]*L,ro,d['q']-d['q'][0]],1)[o].astype(np.float32));d['tI']=torch.tensor(cand(d['tP'].numpy()));J=cop(d['tP'].numpy(),L);y=np.asarray(d['y'])[o];mu=np.asarray(d['mu'])[o];sd=np.asarray(d['sd'])[o];d['tS']=torch.tensor(sd.astype(np.float32));d['tC']=torch.tensor(np.where(J>=0,((mu[J]+sd[J]*((y-mu)/sd).clip(-3.5,3.5)[J])-mu[:,None])/sd[:,None],np.nan).astype(np.float32))
def score(net,d):
    net.eval();net.z=None
    with torch.no_grad():N,f=net.keys(d['tH'][None],d['tP'][None]);I=d['tI'][None].long();M=net.mem(f,d['tP'][None],d['tu'][None],I.clamp(min=0),(I>=0).float());o,_=net.head(d['tX'][None],N,M);return nllc(o[0],d['tu'],net.K,d['tC'],net.cw,d['tS']),(N,M)
dec=lat.dec
def fitz(net,d,steps=60):
    n=len(d['y']);k=n//2;r0,(N,M)=score(net,d);zd=net.zd;m=torch.zeros(1,zd,requires_grad=True);l=torch.full((1,zd),-1.,requires_grad=True);o=torch.optim.Adam([m,l],.12);i=slice(0,k)
    for _ in range(steps):
        net.z=m+l.exp()*torch.randn_like(m);y,_=net.head(d['tX'][None,i],N[:,i],M[:,i]);L=nllc(y[0],d['tu'][i],net.K,d['tC'][i],net.cw,d['tS'][i]).sum()+(.5*(m*m+(2*l).exp()-1)-l).sum();o.zero_grad();L.backward();o.step()
    net.zero_grad()
    with torch.no_grad():net.z=m.detach();y,_=net.head(d['tX'][None],N,M);net.z=None;return nllc(y[0,k:],d['tu'][k:],net.K,d['tC'][k:],net.cw,d['tS'][k:]).mean().item(),r0[k:].mean().item()
if __name__=='__main__':
    tag,h,K,ep,zd=sys.argv[1],*map(int,sys.argv[2:6]);beta=float(sys.argv[6]);hd,HI=map(int,sys.argv[7:9]);HO=int(os.environ.get('HO',0));FO=lambda n:int(hashlib.md5(('x15'+n).encode()).hexdigest(),16)%4
    D=pickle.load(open('r18/dec.pkl','rb'));T=[d for d in D['train'] if FO(d['name'])!=HO];V=D['val'];del D;AX=[d for d in pickle.load(open('r18/aux.pkl','rb')) if FO(d['name'])!=HO];AN={d['name'] for d in AX};T+=AX;SH=float(os.environ.get('SH',.5));SE=float(os.environ.get('SE',.7))
    for S in(T,V):prepP(S);dec.prep(S)
    V=V[::3];net=ADec(zd,h,K,hd=hd,drop=float(os.environ.get('DROP',.2)));X=np.concatenate([d['X'][::5] for d in T]);H=np.concatenate([d['H'][::5] for d in T])
    net.xm.copy_(torch.tensor(X.mean(0)));net.xs.copy_(torch.tensor(X.std(0).clip(.05)));net.hm.copy_(torch.tensor(H.mean(0)));net.hs.copy_(torch.tensor(H.std(0).clip(.05)))
    G={};[G.setdefault(d['name'],[]).append(d) for d in T];GL=list(G.values());NS=len(GL);LN=torch.tensor([float(len(g[0]['y'])) for g in GL]);w=LN.numpy()/LN.sum().item();isA=np.array([g[0]['name'] in AN for g in GL]);wa=np.where(isA,w,0);wa/=wa.sum();wh=np.where(isA,0,w);wh/=wh.sum()
    if os.environ.get('INIT'):print('init',net.load_state_dict(torch.load(os.environ['INIT']+'.pt')['sd'],strict=False).missing_keys)
    net.eval();print('start',np.mean([fitz(net,d) for d in V],0).round(4),flush=True);LR=float(os.environ.get('LR',4e-3))
    qm=nn.Parameter(torch.zeros(NS,zd));ql=nn.Parameter(torch.full((NS,zd),-.5));C=352;BS=14;rng=np.random.default_rng(int(os.environ.get('SEED',0)));N=int(LN[~torch.tensor(isA)].sum())//((C-32)*BS)
    opt=torch.optim.AdamW([dict(params=net.parameters()),dict(params=[qm,ql],lr=.03,weight_decay=0)],3e-3,weight_decay=1e-2);sch=torch.optim.lr_scheduler.OneCycleLR(opt,[LR,.03],total_steps=N*ep+1,pct_start=.15);t0=time.time();best=9;print(tag,'songs',NS,'extra',int(isA.sum()),'steps',N,flush=True)
    e0=0;CK=f'r18/{tag}.ck'
    if os.path.exists(CK):
        c=torch.load(CK);net.load_state_dict(c['net']);opt.load_state_dict(c['opt']);sch.load_state_dict(c['sch']);qm.data.copy_(c['qm']);ql.data.copy_(c['ql']);e0=c['e']+1;rng=np.random.default_rng(100+e0);print('resume',e0,flush=True)
    for e in range(e0,ep):
        L=[];KL=[];net.train();sh=SH*max(0,1-e/(SE*ep));w=sh*wa+(1-sh)*wh;bt=beta*min(1,(e+1)/5)
        for _ in range(N):
            ix=rng.choice(NS,BS,p=w);net.dm=torch.tensor(isA[ix]).float()[:,None,None];W=[]
            tX=torch.zeros(BS,C,44);tH=torch.zeros(BS,HI+C,96);tP=torch.full((BS,HI+C,4),-9.);tu=torch.zeros(BS,HI+C);mk=torch.zeros(BS,C);tI=torch.full((BS,C,NC),-1);tC=torch.full((BS,C,NK),float('nan'));tS=torch.ones(BS,C)
            for j,i in enumerate(ix):
                g=GL[i];d=g[rng.integers(len(g))] if rng.random()<.5 else g[0];n=len(d['y']);a=int(rng.integers(0,max(1,n-C)));b=min(n,a+C);k=min(a,HI);tX[j,:b-a]=d['tX'][a:b];tC[j,:b-a]=d['tC'][a:b];tS[j,:b-a]=d['tS'][a:b];s0=slice(a-k,b);s1=slice(HI-k,HI+b-a);tH[j,s1]=d['tH'][s0];tP[j,s1]=d['tP'][s0];tu[j,s1]=d['tu'][s0];y=d['tI'][a:b].long();tI[j,:b-a]=torch.where(y>=a-k,y-(a-k)+HI-k,-1);mk[j,(32 if a else 0):b-a]=1
            m=qm[ix];l=ql[ix].clamp(-4,1);net.z=m+l.exp()*torch.randn_like(m);o=net(tX,tH,tP,tu,tI.clamp(min=0),(tI>=0).float());nl=(nllc(o,tu[:,HI:],K,tC,net.cw,tS)*mk).sum()/mk.sum();kl=((.5*(m*m+(2*l).exp()-1)-l).sum(1)/LN[ix]).mean()
            opt.zero_grad();(nl+bt*kl).backward();nn.utils.clip_grad_norm_(net.parameters(),1.);opt.step();sch.step();L.append(nl.item());KL.append(kl.item())
        net.eval();net.z=None;net.dm=None;v=np.mean([fitz(net,d) for d in V],0);print(tag,e,'%.4f kl %.4f | second half: fitted z %.4f z=0 %.4f'%(np.mean(L),np.mean(KL),*v),round(time.time()-t0),'cw',np.exp(net.cw.detach().numpy()*1).round(3).tolist(),flush=True)
        torch.save(dict(cfg=net.cfg,sd=net.state_dict()),f'r18/{tag}.pt');torch.save(dict(net=net.state_dict(),opt=opt.state_dict(),sch=sch.state_dict(),qm=qm.data,ql=ql.data,e=e),CK+'t');os.replace(CK+'t',CK)
