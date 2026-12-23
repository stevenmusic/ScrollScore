import torch,numpy as np,pickle,sys,time,math
torch.set_num_threads(1)
NF=48;NV=3;NH=8
def hist(y,ok,mj,ms):
    """AR inputs for each knot from past y (torch [n]); used in training (teacher forcing). y masked->carried"""
    n=len(y);p=lambda k:np.r_[np.full(k,0.,np.float32),y[:-k]] if k<n else np.zeros(n,np.float32)
    c=np.cumsum(y);k=np.arange(1,n+1);run=np.r_[0,c[:-1]/k[:-1]];m=mj>=0
    ry=np.where(m,y[np.maximum(mj,0)],0);rp=np.where(m&(mj>0),y[np.maximum(mj-1,0)],0)
    return np.stack([p(1),p(2),p(3),p(4),run,np.where(m,ry-rp,0),np.where(m,ry,0),0*y],1).astype(np.float32)/.03
class Net(torch.nn.Module):
    def __init__(s,ch=32,dil=(1,2,4,8,16),h=32,mix=2,dp=.2,V=True):
        super().__init__();s.cfg=(ch,dil,h,mix,dp,V);s.i=torch.nn.Conv1d(NF+NV+1,ch,1);s.c=torch.nn.ModuleList([torch.nn.Conv1d(ch,ch,3,padding=d,dilation=d) for d in dil]);s.p=torch.nn.ModuleList([torch.nn.Conv1d(ch,ch,1) for _ in dil])
        s.m=torch.nn.Conv1d(ch,1,1);s.g=torch.nn.GRU(ch+NH+1,h,batch_first=True);s.o=torch.nn.Linear(h+ch+NH+1,3*mix);s.dp=dp;s.mix=mix
        with torch.no_grad():s.o.weight.mul_(.1);s.o.bias.zero_();s.m.weight.mul_(.1)
    def enc(s,x):
        g=lambda z:torch.nn.functional.gelu(z,approximate='tanh');h=s.i(torch.nn.functional.dropout1d(x,.05,s.training))
        for c,p in zip(s.c,s.p):h=h+p(torch.nn.functional.dropout(g(c(h)),s.dp,s.training))
        return h,s.m(h)[:,0]                                # mean curve (deterministic), units .03
    def head(s,z,ar):
        """ar: linear AR baseline (y1 units .03)"""
        o=s.o(z);k=s.mix;w=torch.log_softmax(o[...,:k],-1);mu=ar[...,None]+o[...,k:2*k];sg=torch.nn.functional.softplus(o[...,2*k:]+torch.linspace(-1.2,.6,k))+.03;return w,mu,sg
    def forward(s,x,H,ms):
        h,m=s.enc(x);h=torch.nn.functional.dropout(h.transpose(1,2),s.dp,s.training);z=torch.cat([h,H,ms[...,None]],-1);r,_=s.g(z);r=torch.nn.functional.dropout(r,s.dp,s.training);return m,s.head(torch.cat([r,z],-1),H[...,0])
def nll(o,y):
    w,mu,s=o;z=(y[...,None]-mu)/s
    # student-t nu=5
    lp=math.lgamma(3)-math.lgamma(2.5)-.5*math.log(5*math.pi)-torch.log(s)-3*torch.log1p(z*z/5);return -torch.logsumexp(w+lp,-1)
def batch(L,g=None,crop=160,vdrop=.3):
    C=[]
    for k in L:
        n=len(k['y']);a=0;y=k['y'].copy();ok=k['ok']
        if not ok.all():                                      # carry over masked
            l=0.
            for j in range(n):
                if ok[j]:l=y[j]
                else:y[j]=l
        yy=y
        if g is not None:yy=y+g.normal(0,.003,n).astype(np.float32)    # history noise
        H=hist(yy,ok,k['mj'],k['ms']);V=k['V'].copy();f=np.ones((n,1),np.float32)
        if g is not None:
            if g.random()<vdrop:V[:]=0;f[:]=0
            else:V=V*g.uniform(.6,1.1)+np.convolve(g.normal(0,1,n+3),[.4,.5,.4,.3],'valid')[:n,None].astype(np.float32)*g.uniform(0,.6)
        X=np.c_[k['X'],V,f].astype(np.float32)
        if g is not None and n>crop:a=g.integers(0,n-crop+1);n=crop
        s=slice(a,a+n);C.append((X[s],H[s],k['ms'][s],y[s]/.03,ok[s]))
    m=max(len(c[3]) for c in C);Z=[np.zeros((len(C),m)+c.shape[1:],np.float32) for c in C[0]]
    for j,c in enumerate(C):
        for z,x in zip(Z,c):z[j,:len(x)]=x
    x,H,ms,y,w=map(torch.from_numpy,Z);return x.transpose(1,2),H,ms,y,w
def loss(o,y,w,a=.15):
    m,d=o;l=nll(d,y)+a*torch.nn.functional.huber_loss(m,y,reduction='none',delta=4.);return (l*w).sum()/w.sum()
def fit(net,tr,va,seed=0,ep=60,lr=2e-3,bs=16,tag=''):
    torch.manual_seed(seed);g=np.random.default_rng(seed);opt=torch.optim.AdamW(net.parameters(),lr,weight_decay=.03);n=len(tr)//bs;sch=torch.optim.lr_scheduler.OneCycleLR(opt,lr,total_steps=ep*n+1);best=(9e9,);t0=time.time()
    vb=[batch(va[a:a+16]) for a in range(0,len(va),16)]
    def ev():
        net.eval();r=np.zeros(3)
        with torch.no_grad():
            for x,H,ms,y,w in vb:m,d=net(x,H,ms);r+=[(nll(d,y)*w).sum().item(),(((y-m).clip(-8,8))**2*w).sum().item(),w.sum().item()]
        return r[0]/r[2],r[1]/r[2]
    for e in range(ep):
        net.train();P=g.permutation(len(tr));L=0
        for b in range(n):
            x,H,ms,y,w=batch([tr[j] for j in P[b*bs:b*bs+bs]],g);l=loss(net(x,H,ms),y,w);opt.zero_grad();l.backward();torch.nn.utils.clip_grad_norm_(net.parameters(),1.);opt.step();sch.step();L+=l.item()
        v,q=ev();s=v+.05*q
        if s<best[0]:best=(s,v,q,e,{k:z.clone() for k,z in net.state_dict().items()})
        if e%10==9:print(tag,e,'tr %.3f val nll %.4f mse %.3f'%(L/n,v,q),round(time.time()-t0),'s',flush=True)
    net.load_state_dict(best[4]);print(tag,'BEST ep',best[3],'nll %.4f mse %.3f'%best[1:3],'params',sum(p.numel() for p in net.parameters()),flush=True);return net
def data(fold=0,nf=5):
    K=pickle.load(open('/home/user/work/t2/k.pkl','rb'));T=[k for k in K if k['split']=='train'];dv=[k for j,k in enumerate(T) if j%nf==fold];return [k for j,k in enumerate(T) if j%nf!=fold],dv,[k for k in K if k['split']=='vs']
if __name__=='__main__':
    tag,ch,h,mix,dp,seed,fold=sys.argv[1],*map(float,sys.argv[2:8]);tr,dv,vs=data(int(fold));dv=dv or vs;y=np.concatenate([k['y'][k['ok']] for k in dv])/.03
    print('var dev',y.var());net=Net(int(ch),(1,2,4,8,16),int(h),int(mix),dp);fit(net,tr,dv,int(seed),tag=tag);torch.save((net.state_dict(),net.cfg),f'g_{tag}.pt')
