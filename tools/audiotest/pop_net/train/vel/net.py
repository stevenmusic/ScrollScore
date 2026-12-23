import torch,torch.nn as nn,torch.nn.functional as F,numpy as np
from features import PITCH_COLS
class BiGRU(nn.Module):
    def __init__(s,i,h):
        super().__init__();s.f=nn.GRU(i,h,batch_first=True);s.b=nn.GRU(i,h,batch_first=True)
    def forward(s,x,L):
        T=x.shape[1];ix=torch.arange(T)[None];r=(L[:,None]-1-ix);r=torch.where(r>=0,r,ix)[...,None]
        a,_=s.f(x);y,_=s.b(torch.gather(x,1,r.expand(-1,-1,x.shape[2])));return torch.cat([a,torch.gather(y,1,r.expand(-1,-1,y.shape[2]))],2)
class TCN(nn.Module):
    """residual dilated convolutions, kernel 3, zero padding outside the song"""
    def __init__(s,i,h,dil):
        super().__init__();s.dil=dil;s.inp=nn.Linear(i,h);s.c=nn.ModuleList([nn.Conv1d(h,h,3,padding=d,dilation=d) for d in dil]);s.m=nn.ModuleList([nn.Linear(h,h) for d in dil])
    def forward(s,x,L):
        mk=(torch.arange(x.shape[1])[None]<L[:,None])[...,None].float();x=s.inp(x)*mk
        for c,m in zip(s.c,s.m): x=(x+m(F.relu(c(x.transpose(1,2)).transpose(1,2))))*mk
        return x
class Att(nn.Module):
    """bar self-attention with learned bias from relative bar distance (clipped) """
    def __init__(s,d,h=4,k=16,R=16):
        super().__init__();s.h,s.k,s.R=h,k,R;s.q=nn.Linear(d,h*k);s.kk=nn.Linear(d,h*k);s.v=nn.Linear(d,h*k);s.o=nn.Linear(h*k,d);s.rel=nn.Parameter(torch.zeros(h,2*R+1))
    def forward(s,x,L):
        B,T,_=x.shape;f=lambda l:l(x).view(B,T,s.h,s.k).transpose(1,2)
        i=torch.arange(T);d=(i[None]-i[:,None]).clamp(-s.R,s.R)+s.R
        a=f(s.q)@f(s.kk).transpose(2,3)/s.k**.5+s.rel[:,d][None]
        a=a.masked_fill((i[None]>=L[:,None])[:,None,None,:],-1e9).softmax(-1);return x+s.o((a@f(s.v)).transpose(1,2).reshape(B,T,-1))
def seg_mean(x,ix,n):
    c=torch.zeros(n,1).index_add_(0,ix,torch.ones(len(ix),1));return torch.zeros(n,x.shape[1]).index_add_(0,ix,x)/c.clamp(min=1)
def seg_max(x,ix,n): return torch.full((n,x.shape[1]),0.).scatter_reduce_(0,ix[:,None].expand(-1,x.shape[1]),x,'amax',include_self=False)
class Net(nn.Module):
    def __init__(s,arch='gru',ne=48,d=96,h=64,att=0,drop=.1,fn=25,fo=33,fb=33,head=64,nout=2,deep=0):
        super().__init__();s.cfg=dict(arch=arch,ne=ne,d=d,h=h,att=att,drop=drop,head=head,nout=nout,deep=deep)
        nw=2*ne if deep else ne;s.deep=deep;s.n1=nn.Linear(fn+(fo if deep else 0),nw);s.n2=nn.Linear(nw,ne);s.o1=nn.Linear(2*ne+fo,d);H=2*h
        mk=(lambda i,b:BiGRU(i,h)) if arch=='gru' else (lambda i,b:TCN(i,H,[1,2,4,8] if b else [1,2,4,8,16,1]))
        s.g1=mk(d,0);s.b1=nn.Linear(H+fb,d);s.gb=mk(d,1);s.att=Att(H) if att else None
        s.o2=nn.Linear(2*H,d);s.g2=mk(d,0) if arch=='gru' else TCN(d,H,[1,2,4])
        s.h1=nn.Linear(ne+2*H,head);s.h2=nn.Linear(head//2 if deep else head,nout)
        if deep: s.h3=nn.Linear(head,head//2)
        s.dr=nn.Dropout(drop)
        for k,n in(('n',fn),('o',fo),('b',fb)): s.register_buffer(k+'m',torch.zeros(n));s.register_buffer(k+'s',torch.ones(n))
    def forward(s,b):
        nz=lambda x,m,d:((x-m)/d).clamp(-5,5)
        Bz,M,K=b['O'].shape[0],b['O'].shape[1],b['A'].shape[1]
        no=b['no'];oz=nz(b['O'],s.om,s.os);u=nz(b['N'],s.nm,s.ns)
        if s.deep: u=torch.cat([u,oz.view(Bz*M,-1)[no]],1)
        e=F.relu(s.n2(F.relu(s.n1(u))))
        x=torch.cat([seg_mean(e,no,Bz*M),seg_max(e,no,Bz*M)],1).view(Bz,M,-1)
        x=F.relu(s.o1(torch.cat([x,oz],2)));h1=s.g1(s.dr(x),b['Lo'])
        fl=h1.reshape(Bz*M,-1);ob=b['ob'];sel=b['sel']                    # sel: flat onset indices that exist, ob: their flat bar index
        y=seg_mean(fl[sel],ob,Bz*K).view(Bz,K,-1);y=F.relu(s.b1(torch.cat([y,nz(b['A'],s.bm,s.bs)],2)));y=s.gb(s.dr(y),b['Lb'])
        if s.att is not None: y=s.att(y,b['Lb'])
        yb=torch.zeros(Bz*M,y.shape[2]).index_copy_(0,sel,y.reshape(Bz*K,-1)[ob]).view(Bz,M,-1)
        z=F.relu(s.o2(torch.cat([h1,yb],2)));h2=s.g2(s.dr(z),b['Lo']).reshape(Bz*M,-1)
        w=torch.cat([e,h2[no],fl[no]],1);w=s.dr(F.relu(s.h1(w)));return s.h2(F.relu(s.h3(w)) if s.deep else w)
def collate(R,shift=None):
    B=len(R);M=max(len(r['O']) for r in R);K=max(len(r['A']) for r in R);O=np.zeros((B,M,R[0]['O'].shape[1]),np.float32);A=np.zeros((B,K,R[0]['A'].shape[1]),np.float32);N=[];no=[];ob=[];sel=[]
    for i,r in enumerate(R):
        k=0 if shift is None else shift[i]/12
        n,o,a=r['N'],r['O'],r['A']
        if k:
            n=n.copy();o=o.copy();a=a.copy();n[:,PITCH_COLS['note']]+=k;o[:,PITCH_COLS['ons']]+=k;a[np.ix_(a[:,0]==0,PITCH_COLS['bar'])]+=k
        O[i,:len(o)]=o;A[i,:len(a)]=a;N.append(n);no.append(r['no']+i*M);ob.append(r['ob']+i*K);sel.append(np.arange(len(o))+i*M)
    t=lambda x,d=np.int64:torch.from_numpy(np.concatenate(x).astype(d))
    return dict(N=t(N,np.float32),O=torch.from_numpy(O),A=torch.from_numpy(A),no=t(no),ob=t(ob),sel=t(sel),Lo=torch.tensor([len(r['O']) for r in R]),Lb=torch.tensor([len(r['A']) for r in R]),
        y=torch.from_numpy(np.concatenate([r['y'] for r in R])),nn=[len(r['y']) for r in R])
