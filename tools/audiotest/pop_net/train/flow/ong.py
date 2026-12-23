import torch,numpy as np,pickle,sys,time
torch.set_num_threads(1);Q=.016/.01     # half frame in units of 10 ms
NX=42;NH=10
def hist(e,u,ab48,m,sim,ok):
    """e: past residuals (units 10ms, quantised); [n] -> [n,NH]"""
    n=len(e);e=np.where(ok,e,0);H=np.zeros((n,NH),np.float32);sh=lambda k:np.r_[np.zeros(min(k,n)),e[:-k]][:n]
    for j in range(4):H[:,j]=sh(j+1)
    mm=m>=0;H[:,4]=np.where(mm,e[np.maximum(m,0)],0);H[:,5]=np.where(mm&(m>0),e[np.maximum(m-1,0)],0);H[:,6]=sim
    s=np.zeros(48);c=np.zeros(48);a=0;v=1.5
    for k in range(n):                                        # running mean of this slot (12 slots per beat, bar of 4) and running spread
        j=ab48[k];H[k,7]=s[j]/(c[j]+3);H[k,8]=np.log1p(c[j])/3;H[k,9]=v-1.5;s[j]+=e[k];c[j]+=1;v+=.02*(abs(e[k])-v)
    return H
class Net(torch.nn.Module):
    def __init__(s,ch=32,dil=(1,2,4),h=32,mix=3,dp=.2):
        super().__init__();s.cfg=(ch,dil,h,mix,dp);s.i=torch.nn.Conv1d(NX+4+2,ch,1);s.c=torch.nn.ModuleList([torch.nn.Conv1d(ch,ch,3,padding=d,dilation=d) for d in dil]);s.p=torch.nn.ModuleList([torch.nn.Conv1d(ch,ch,1) for _ in dil]);s.m=torch.nn.Conv1d(ch,1,1)
        s.g=torch.nn.GRU(ch+NH,h,batch_first=True);s.o=torch.nn.Linear(h+ch+NH,3*mix);s.dp=dp;s.mix=mix
        with torch.no_grad():s.o.weight.mul_(.1);s.o.bias.zero_();s.m.weight.mul_(.1)
    def enc(s,x):
        g=lambda z:torch.nn.functional.gelu(z,approximate='tanh');h=s.i(x)
        for c,p in zip(s.c,s.p):h=h+p(torch.nn.functional.dropout(g(c(h)),s.dp,s.training))
        return h,s.m(h)[:,0]
    def head(s,z):o=s.o(z);k=s.mix;return torch.log_softmax(o[...,:k],-1),o[...,k:2*k],torch.nn.functional.softplus(o[...,2*k:]+torch.linspace(-1.2,.8,k))+.05
    def forward(s,x,H):
        h,m=s.enc(x);z=torch.cat([torch.nn.functional.dropout(h.transpose(1,2),s.dp,s.training),H],-1);r,_=s.g(z);return m,s.head(torch.cat([torch.nn.functional.dropout(r,s.dp,s.training),z],-1))
def nll(o,y):
    """interval-censored mixture of logistics: the true onset lies anywhere inside its 32 ms frame"""
    w,mu,s=o;a=(y[...,None]+Q-mu)/s;b=(y[...,None]-Q-mu)/s
    f=torch.where(a+b>0,torch.sigmoid(-b)-torch.sigmoid(-a),torch.sigmoid(a)-torch.sigmoid(b));return -torch.logsumexp(w+torch.log(f+1e-7),-1)
from cl import clean
def prep(o):
    o['ok']=clean(o['e'],o['ok']);o['ab48']=(o['u']+o['b0']*12)%48;o['y']=(o['e'].clip(-.09,.09)/.01).astype(np.float32);o['lv']=level(o);o['H']=hist((o['eh'].clip(-.09,.09)/.01).astype(np.float32),o['u'],o['ab48'],o['m'],o['sim'],o['ok']);return o
def level(o):
    z=(o['e'][o['ok']]/.01);return float(.5*np.log(max((z**2).mean()-.853,.15))) if len(z)>30 else .2
def inp(o,V=None,f=1.,lv=None):V=o['V'] if V is None else V;return np.c_[o['X'],V,np.full((len(V),1),f),np.full((len(V),1),o['lv'] if lv is None else lv)].astype(np.float32)
def batch(L,g=None,crop=384):
    C=[]
    for o in L:
        n=len(o['y']);V=o['V'];f=1.
        if g is not None:
            if g.random()<.3:V=V*0;f=0.
            else:V=V*g.uniform(.7,1.1)+g.normal(0,g.uniform(0,.4),V.shape).astype(np.float32)
        x=inp(o,V,f);a=0
        if g is not None and n>crop:a=g.integers(0,n-crop+1);n=crop
        s=slice(a,a+n);C.append((x[s],o['H'][s],o['y'][s],o['ok'][s]))
    m=max(len(c[2]) for c in C);Z=[np.zeros((len(C),m)+c.shape[1:],np.float32) for c in C[0]]
    for j,c in enumerate(C):
        for z,q in zip(Z,c):z[j,:len(q)]=q
    x,H,y,w=map(torch.from_numpy,Z);return x.transpose(1,2),H,y,w
def fit(net,tr,va,seed,ep,lr=2e-3,bs=12,tag=''):
    torch.manual_seed(seed);g=np.random.default_rng(seed);opt=torch.optim.AdamW(net.parameters(),lr,weight_decay=.02);n=len(tr)//bs;sch=torch.optim.lr_scheduler.OneCycleLR(opt,lr,total_steps=ep*n+1);best=(9e9,);t0=time.time();vb=[batch(va[a:a+8]) for a in range(0,len(va),8)]
    for e in range(ep):
        net.train();P=g.permutation(len(tr));L=0
        for b in range(n):
            x,H,y,w=batch([tr[j] for j in P[b*bs:b*bs+bs]],g);m,d=net(x,H);l=((nll(d,y)+.1*torch.nn.functional.huber_loss(m,y,reduction='none',delta=3.))*w).sum()/w.sum();opt.zero_grad();l.backward();torch.nn.utils.clip_grad_norm_(net.parameters(),1.);opt.step();sch.step();L+=l.item()
        if e%2==1 or e==ep-1:
            net.eval();r=np.zeros(5)
            with torch.no_grad():
                for x,H,y,w in vb:m,d=net(x,H);r+=[(nll(d,y)*w).sum().item(),((y-m)**2*w).sum().item(),(y**2*w).sum().item(),((y-(d[0].exp()*d[1]).sum(-1))**2*w).sum().item(),w.sum().item()]
            v=r[0]/r[4];fl=.8533*r[4]    # quantisation variance in units
            if v<best[0]:best=(v,e,{k:z.clone() for k,z in net.state_dict().items()},1-r[1]/r[2],1-r[3]/r[2],r[2]/(r[2]-fl))
            if e%6==5:print(tag,e,'tr %.3f nll %.4f  R2 score-only %.3f with-memory %.3f'%(L/n,v,1-r[1]/r[2],1-r[3]/r[2]),round(time.time()-t0),'s',flush=True)
    net.load_state_dict(best[2]);print(tag,'BEST',best[1],'nll %.4f R2 %.3f/%.3f (x%.2f noise corrected)'%(best[0],*best[3:]),'params',sum(p.numel() for p in net.parameters()),flush=True)
def data(fold=0,nf=5):
    rep=[{o['i']:o for o in q} for q in pickle.load(open('/home/user/work/t2/orep.pkl','rb'))]
    K=[prep(o) for o in pickle.load(open('/home/user/work/t2/o.pkl','rb')) if o['split'] in('train','vs')];T=[k for k in K if k['split']=='train'];S0={k['i'] for k in T if k['ok'].mean()>.5};DV={k['i'] for j,k in enumerate(T) if j%nf==fold};T=[k for k in T if k['i'] in S0];return [prep({**k,**q[k['i']]}) for q in [{k['i']:k for k in T}]+rep for k in T if k['i'] not in DV],[k for k in T if k['i'] in DV],[k for k in K if k['split']=='vs']
if __name__=='__main__':
    tag,ch,h,mix,dp,seed,ep=sys.argv[1],*map(float,sys.argv[2:8]);tr,dv,vs=data(int(sys.argv[8]) if len(sys.argv)>8 else 0);dv=dv or vs;net=Net(int(ch),(1,2,4),int(h),int(mix),dp);fit(net,tr,dv,int(seed),int(ep),tag=tag);torch.save((net.state_dict(),net.cfg),f'o_{tag}.pt')
