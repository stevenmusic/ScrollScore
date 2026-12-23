"""is the remaining gap drift? generate W-bar chunks freely, each from the HUMAN past; W=0 -> whole song free. chunk.py tag label=W ..."""
import sys;TG=sys.argv[1];SPP=sys.argv[2:];sys.argv=['x','xa']
exec(open('r17/smp.py').read().split("if __name__")[0].replace("LS,*SP=sys.argv[1:]","LS,*_q=sys.argv[1:]").replace("_sp=SP;","").replace("SP=_sp","pass"))
import att
def hum(d,r):   # dv keeps u? recompute from human loudness
    return None
def go(a):
    lb,W,i=a;n0=NET;g=np.random.default_rng(i);d=dict(DV[i],L=48);r=Q[i];att.prepP([d]);u_h=np.clip((np.asarray(d['y'],float)-d['mu'])/d['sd'],-3.5,3.5);n=len(u_h);o=np.lexsort((-np.arange(n),d['no']));inv=np.empty(n,int);inv[o]=np.arange(n)
    dd=dict(d);dec.prep([dd]) if 'tX' not in dd else 0
    I=d['tI'].long();ma=(I>=0).float();I=I.clamp(min=0);P=d['tP'][None];K=net.K
    X,_=gen9.ctx(d,d['mu'],d['sd'],u_h);_,_ =0,0
    att.dec.NI=44;z=fz(d,X,u_h,o,I,ma,P);net.z=z
    with torch.no_grad():
        N,f=net.keys(torch.tensor(np.asarray(d['H'],np.float32))[torch.tensor(o)][None],P);UH=torch.tensor(u_h[o],dtype=torch.float32)[None]
        M=net.mem(f,P,UH,I[None],ma[None]);x=((torch.tensor(X[o])[None]-net.xm)/net.xs).clamp(-6,6);e=torch.tanh(net.inp(torch.cat([x,N,M],-1))+net.zi(z)[:,None]);G,_=net.g(e)
        bar=np.asarray(d['ob'])[np.asarray(d['no'])];bo=bar[o];out=np.zeros(n)
        W_=W or 10**6
        for c in range(int(bo[0])//W_,int(bo[-1])//W_+1):
            ix=np.nonzero(bo//W_==c)[0]
            if not len(ix):continue
            j0,j1=ix[0],ix[-1]+1;U=UH.clone();U[0,j0:]=0;st=[G[:,j0-1:j0].contiguous().transpose(0,1) if j0 else None]
            e1=max(range(len(o)),key=lambda k:0) if 0 else None
            nn_=max(o[j0:j1])+1;dc={k:(v[:nn_] if k in('q','p','no') else v) for k,v in d.items()};dc['no']=np.asarray(d['no'])[:nn_]
            def step(xx,i_):
                j=int(inv[i_])
                if j<j0:return float(u_h[i_])
                J=torch.cat([I[j],torch.tensor([j])]);k=len(J);m=net.mem(f[:,J],P[:,J],U[:,J],torch.arange(k-1)[None,None],ma[j][None,None]);y,st[0]=net.head(torch.tensor(xx)[None,None],N[:,j:j+1],m,st[0]);q=y[0,0].numpy().astype(float)
                w=np.exp(q[:K]-q[:K].max());w/=w.sum();s=np.exp(q[2*K:].clip(-3.5,1.5));cc=g.choice(K,p=w);v=min(3.5,max(-3.5,q[K+cc]+s[cc]*np.clip(g.standard_normal(),-2.5,2.5)));U[0,j]=v;return v
            uu=gen9.ctx(dc,d['mu'],d['sd'],None,step)[1];s=o[j0:j1];out[s]=uu[s]
    v=64+8.5*(d['mu']+d['sd']*out);J=json.load(open(f'/home/user/work/app/nn/X16Z/{r["name"]}.json'));V={(int(round(q/3)),int(p)):float(x) for q,p,x in zip(r['q'],r['p'],v)};A=J['notes']
    b=max(range(-32,33),key=lambda o:sum((round(a[0]*16)+o,a[1]) in V for a in A[:200]));J['notes']=[[a[0],a[1],V[(round(a[0]*16)+b,a[1])],a[3],0] for a in A if (round(a[0]*16)+b,a[1]) in V];J.pop('beats',None);json.dump(J,open(f'/home/user/work/app/nn/{lb}/{r["name"]}.json','w'));return 0
def fz(d,X,u,o,I,ma,P):   # posterior mean of the song style from the whole human song
    m=torch.zeros(1,net.zd,requires_grad=True);l=torch.full((1,net.zd),-1.,requires_grad=True);op=torch.optim.Adam([m,l],.12);U=torch.tensor(u[o],dtype=torch.float32)
    with torch.no_grad():N,f=net.keys(torch.tensor(np.asarray(d['H'],np.float32))[torch.tensor(o)][None],P);M=net.mem(f,P,U[None],I[None],ma[None])
    tX=torch.tensor(X[o])[None]
    for _ in range(40):
        net.z=m+l.exp()*torch.randn_like(m);y,_=net.head(tX,N,M);L=dec.nll(y[0],U,net.K).sum()+(.5*(m*m+(2*l).exp()-1)-l).sum();op.zero_grad();L.backward();op.step()
    return m.detach()
if __name__=='__main__':
    print({k:getattr(v,'shape',v if not hasattr(v,'__len__') else len(v)) for k,v in DV[0].items()});net=net17(TG);NET=net;W=[]
    for s in SPP:
        lb,x=s.split('=');os.makedirs(f'/home/user/work/app/nn/{lb}',exist_ok=True);W+=[(lb,int(x),i) for i in range(len(DV))]
    go(W[0]);print('ok',flush=True)
    with Pool(3) as p:p.map(go,W,chunksize=2)
