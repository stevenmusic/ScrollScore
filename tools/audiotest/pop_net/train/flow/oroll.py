import torch,numpy as np,pickle
from ong import *
from prepa import fitB
from common import F
torch.set_num_threads(1)
def load(t):s,c=torch.load(f'o_{t}.pt');n=Net(*c);n.load_state_dict(s);n.eval();return n
def curve(o,y):
    """half-bar log tempo -> knot times (same median tempo)"""
    return np.r_[0,np.cumsum(np.exp(-(y-np.median(y))))]*np.median(np.diff(o['B']))
def ylf(o,y):y=(y-np.median(y)).clip(-.3,.3);return (np.c_[np.diff(np.r_[y[0],y]),np.diff(np.r_[y,y[-1]]),y][o['kn']]*20).clip(-4,4)
def roll(nets,o,y,V=None,tau=1.,S=1,seed=0,noise=True,lv=None):
    """[S,n] true deviations in seconds, given the knot tempo y"""
    n=len(o['u']);g=np.random.default_rng(seed);x=inp(o,V,1.,lv);x=torch.from_numpy(x.T[None])
    with torch.no_grad():
        P=[]
        for a in nets:
            h,m=a.enc(x);G=a.g;P.append(dict(h=h[0].T.numpy(),ih=G.weight_ih_l0.numpy(),hh=G.weight_hh_l0.numpy(),bi=G.bias_ih_l0.numpy(),bh=G.bias_hh_l0.numpy(),W=a.o.weight.numpy(),b=a.o.bias.numpy(),k=a.mix,st=np.zeros((S,a.cfg[2]),np.float32),lin=np.linspace(-1.2,.8,a.mix)))
        mean=np.mean([a.enc(x)[1][0].numpy() for a in nets],0)
    sg=lambda z:1/(1+np.exp(-z));q=np.zeros((S,n+4),np.float32);Y=np.zeros((S,n),np.float32);s=np.zeros((S,48));c=np.zeros(48);v=np.full(S,1.5);m,sim,ab=o['m'],o['sim'],o['ab48']
    for t in range(n):
        H=np.zeros((S,NH),np.float32)
        for j in range(4):
            if t>j:H[:,j]=q[:,t-1-j]
        j=m[t]
        if j>=0:
            H[:,4]=q[:,j]
            if j>0:H[:,5]=q[:,j-1]
        z=ab[t];H[:,6]=sim[t];H[:,7]=s[:,z]/(c[z]+3);H[:,8]=np.log1p(c[z])/3;H[:,9]=v-1.5;W=[];MU=[];SG=[]
        for p in P:
            X=np.c_[np.repeat(p['h'][t][None],S,0),H];A=X@p['ih'].T+p['bi'];B=p['st']@p['hh'].T+p['bh'];h=p['st'].shape[1];r=sg(A[:,:h]+B[:,:h]);u=sg(A[:,h:2*h]+B[:,h:2*h]);nn=np.tanh(A[:,2*h:]+r*B[:,2*h:]);p['st']=u*p['st']+(1-u)*nn
            O=np.c_[p['st'],X]@p['W'].T+p['b'];k=p['k'];w=np.exp(O[:,:k]-O[:,:k].max(1,keepdims=True));W.append(w/w.sum(1,keepdims=True)/len(P));MU.append(O[:,k:2*k]);SG.append(np.log1p(np.exp(O[:,2*k:]+p['lin']))+.05)
        W,MU,SG=[np.concatenate(a,1) for a in(W,MU,SG)];mu=(W*MU).sum(1);i=(W.cumsum(1)<g.random((S,1))).sum(1).clip(0,W.shape[1]-1);r=np.arange(S);U=g.uniform(.02,.98,S);yy=MU[r,i]+SG[r,i]*np.log(U/(1-U));Y[:,t]=(mu+tau*(yy-mu)).clip(-9,9)
        qq=Y[:,t]+(g.uniform(-Q,Q,S)+g.uniform(-Q,Q,S) if noise else 0);q[:,t]=qq;s[:,z]+=qq;c[z]+=1;v+=.02*(np.abs(qq)-v)
    return Y*.01,mean*.01
def observe(o,B,e,seed=0):
    """what the transcriber would have written: frames, then the same refit"""
    x=o['xg'];t=np.interp(x,np.arange(len(B)),B)+e;k=np.floor((t+np.random.default_rng(seed).random()*F)/F);return refit(o,k)
def refit(o,k):
    ng=len(o['B'])-1;B,e=fitB(o['xg'],k*F,np.ones(len(k))*.8,ng,2*o['per'],.03);y=-np.log(np.maximum(np.diff(B),.05));return e,y-np.median(y),k
SC=[0,1,8,15,20,21,24,41]
def ofeats(o,e,y,k,W=48,hop=24):
    X,ab=o['X'],o['ab48'];s12=ab%12;V=o['V'];io=np.diff(o['u']);O=[];iot=np.diff(k)*F;per=np.median(np.diff(o['B']))/24
    ty=y[o['kn']];cl=[ab==0,ab==24,(ab==12)|(ab==36),s12==6,s12==3,s12==9]
    r=np.log(np.maximum(iot,.01)/(io*per))
    for a in range(16,len(e)-W-16,hop):
        w=slice(a,a+W)
        if o['ok'][w].mean()<.95:continue
        z=e[w].clip(-.09,.09)*100;v=z.std()+.1;zz=z-z.mean();f=[v,np.abs(z).mean(),z.max(),z.min(),(np.abs(z)>4).sum(),((zz/v)**3).mean(),((zz/v)**4).mean()]
        f+=[(zz[j:]*zz[:-j]).mean()/v**2 for j in(1,2,3,4)]
        for c in cl:g=c[w];f+=[z[g].mean() if g.sum()>1 else np.nan,z[g].std() if g.sum()>2 else np.nan]
        rr=r[a:a+W-1];eq=(io[a:a+W-2]==io[a+1:a+W-1])&(io[a:a+W-2]<=6);d=np.abs(np.diff(rr))[eq];f+=[np.median(d) if len(d)>5 else np.nan,np.percentile(d,90) if len(d)>5 else np.nan,rr.std()]
        m=o['m'][w];g=m>=0;f+=[np.abs(z[g]-e[m[g]].clip(-.09,.09)*100).mean() if g.sum()>8 else np.nan]
        for c in SC:q=X[w][:,c];f.append((zz*(q-q.mean())).mean()/v/(q.std()+1e-2))
        for c in(0,1,2):q=V[w][:,c];f.append((zz*(q-q.mean())).mean()/v/(q.std()+1e-2))
        q=ty[w];kk=np.unique(o['kn'][w]);dy=np.diff(y[kk]);f+=[q.std(),np.abs(dy).mean(),dy.max(),dy.min()];O.append(f)
    return np.array(O,float).reshape(-1,7+4+12+3+1+len(SC)+3+4)
def runs(o,B,e):
    """adjacent interval ratios in equal fast runs, true times (no grid)"""
    t=np.interp(o['xg'],np.arange(len(B)),B)+e;i=np.diff(t);u=np.diff(o['u']);g=(u[1:]==u[:-1])&(u[1:]<=3);d=np.abs(np.log(np.maximum(i[1:],.01)/np.maximum(i[:-1],.01)))[g];return d
