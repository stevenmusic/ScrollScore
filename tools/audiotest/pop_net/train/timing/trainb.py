import numpy as np,torch,pickle,sys,time,math
torch.set_num_threads(1);torch.manual_seed(0);W='/home/user/work/timing/'
D=pickle.load(open(W+'b.pkl','rb'));FN=D['fn'];N=10
def pack(split):
    X=[];K=[];M=[];Hh=[];V=[];sid=[];P=[]
    for i,x,k,m,_ in D['R']:
        if D['split'][i]!=split or len(k)==0:continue
        g=m[:,1];st=np.r_[0,np.nonzero(np.diff(g))[0]+1];c=np.diff(np.r_[st,len(g)]);G=len(st)
        gi=np.repeat(np.arange(G),c);j=np.arange(len(g))-np.repeat(st,c)
        a=np.zeros((G,N,x.shape[1]),np.float32);a[gi,j]=x;b=np.zeros((G,N),np.float32);b[gi,j]=k-np.repeat(k[st],c);w=np.zeros((G,N),np.float32);w[gi,j]=1
        h=np.zeros((G,N),np.float32);h[gi,j]=m[:,2];v=np.zeros((G,N),np.float32);v[gi,j]=m[:,4];p=np.zeros((G,N),np.float32);p[gi,j]=m[:,3]
        X.append(a);K.append(b);M.append(w);Hh.append(h);V.append(v);P.append(p);sid.append(np.full(G,i))
    return [torch.from_numpy(np.concatenate(z)) for z in(X,K,M,Hh)]+[np.concatenate(sid),np.concatenate(V),np.concatenate(P)]
class Net(torch.nn.Module):
    """units: frames of 32 ms"""
    def __init__(s,nf,h=40,cols=None):
        super().__init__();s.cols=cols;nf=len(cols) if cols is not None else nf
        s.a=torch.nn.Linear(nf,h);s.b=torch.nn.Linear(2*h,h);s.c=torch.nn.Linear(h,3)
        with torch.no_grad():s.c.weight.mul_(.1);s.c.bias.copy_(torch.tensor([0.,-1.6,-1.6]))
    def forward(s,x,m):
        if s.cols is not None:x=x[...,s.cols]
        m=m[...,None];h=torch.nn.functional.gelu(s.a(x),approximate='tanh')*m;g=h.sum(1,keepdim=True)/m.sum(1,keepdim=True)
        h=torch.nn.functional.gelu(s.b(torch.cat([h,g.expand_as(h)],-1)),approximate='tanh');o=s.c(h)
        return o[...,0],torch.nn.functional.softplus(o[...,1])+.02,torch.nn.functional.softplus((o[...,2:3]*m).sum(1)/m.sum(1)).squeeze(1)
iu=torch.triu_indices(N,N,1)
def Phi(z):return .5*torch.erfc(-z/math.sqrt(2))
def GG(z):return z*Phi(z)+torch.exp(-.5*z*z)/math.sqrt(2*math.pi)
def pnll(d,mu,sg):
    # latent x~t-ish mixture: 0.93 N(mu,sg)+0.07 N(mu,2.5 sg); observed integer frame difference with uniform grid phase
    def pr(s):
        a=(d-mu)/s;e=1/s;return s*(GG(a+e)-2*GG(a)+GG(a-e))
    return -torch.log((.93*pr(sg)+.07*pr(2.5*sg)).clamp_min(1e-5))
def pairs(o,K,M,H):
    mu,s,h=o;i,j=iu;w=M[:,i]*M[:,j];w=w/(M.sum(1,keepdim=True)-1).clamp_min(1)
    sg=torch.sqrt(s[:,i]**2+s[:,j]**2+2*h[:,None]**2*(H[:,i]!=H[:,j]))
    return K[:,i]-K[:,j],mu[:,i]-mu[:,j],sg,w
def lossf(o,K,M,H):
    d,mu,sg,w=pairs(o,K,M,H);k=w>0;return (pnll(d[k].double(),mu[k].double(),sg[k].double())*w[k]).sum()/(w[k].sum())
def run(net,x,m,bs=20000):
    with torch.no_grad():O=[net(x[a:a+bs],m[a:a+bs]) for a in range(0,len(x),bs)]
    return tuple(torch.cat(z) for z in zip(*O))
def fit(net,tr,va,ep=12,bs=2048,lr=3e-3,log='',lam=1e-4):
    opt=torch.optim.AdamW(net.parameters(),lr,weight_decay=lam);n=len(tr[0]);st=ep*(n//bs);sch=torch.optim.lr_scheduler.OneCycleLR(opt,lr,total_steps=st+1);best=(9,None);t0=time.time()
    for e in range(ep):
        pm=torch.randperm(n);L=0
        for a in range(0,n-bs,bs):
            ix=pm[a:a+bs];l=lossf(net(tr[0][ix],tr[2][ix]),tr[1][ix],tr[2][ix],tr[3][ix]);opt.zero_grad();l.backward();torch.nn.utils.clip_grad_norm_(net.parameters(),1.);opt.step();sch.step();L+=l.item()
        v=sum(lossf(run(net,va[0][a:a+20000],va[2][a:a+20000]),va[1][a:a+20000],va[2][a:a+20000],va[3][a:a+20000]).item()*len(va[0][a:a+20000]) for a in range(0,len(va[0]),20000))/len(va[0])
        if v<best[0]:best=(v,{k:z.clone() for k,z in net.state_dict().items()})
        print(log,e,round(L/(n//bs),5),round(v,5),round(time.time()-t0),'s',flush=True)
    net.load_state_dict(best[1]);return best[0]
if __name__=='__main__':
    tr,va=pack('train'),pack('val');print('groups',len(tr[0]),len(va[0]),flush=True);R={}
    ix=lambda *n:[FN.index(x) for x in n]
    for name,cols,h,ep in(('const',ix('n'),2,3),('position',ix('is_top','is_bottom','below_top','above_bottom','n','span','same_hand_as_top','rank_hand'),24,6),('velocity',ix('v','v_minus_max','v_minus_top','v_minus_mean','n'),24,6),('vel+pos',ix('v','v_minus_max','v_minus_top','v_minus_mean','n','is_top','is_bottom','below_top','above_bottom','span','gap_up','gap_dn','hand','same_hand_as_top','n_hand','span_hand','rank_hand'),40,8),('full',None,40,12),('full96',None,96,12)):
        net=Net(len(FN),h,cols);R[name]=(fit(net,tr,va,ep,log=name),sum(p.numel() for p in net.parameters()));torch.save((net.state_dict(),cols,h),W+f'b_{name}.pt');print('==',name,R[name],flush=True)
