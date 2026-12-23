import numpy as np,torch,pickle,time,math,sys
torch.set_num_threads(1);W='/home/user/work/timing/'
D=pickle.load(open(W+'at.pkl','rb'));FN=D['fn'];O=[o for o in D['O'] if not o['seq'] and o['okf']>=.5]
for o in O:o['y']=np.stack([np.clip(o['d'],-.35,.35),np.clip(o['d']-o['tr'],-.35,.35)],1).astype(np.float32);o['w']=o['ok'].astype(np.float32)
sp={k:[o for o in O if o['split']==k] for k in('train','val','test')}
NF=len(FN)
class TCN(torch.nn.Module):
    def __init__(s,ch=24,dil=(1,2,4,8,16),dp=.15):
        super().__init__();s.i=torch.nn.Conv1d(NF,ch,1);s.c=torch.nn.ModuleList([torch.nn.Conv1d(ch,ch,3,padding=d,dilation=d) for d in dil]);s.p=torch.nn.ModuleList([torch.nn.Conv1d(ch,ch,1) for d in dil]);s.o=torch.nn.Conv1d(ch,3,1);s.dp=dp
        with torch.no_grad():s.o.weight.mul_(.02);s.o.bias.copy_(torch.tensor([0.,0,-3.5]))
    def forward(s,x):
        g=lambda z:torch.nn.functional.gelu(z,approximate='tanh');h=s.i(x)
        for c,p in zip(s.c,s.p):h=h+p(torch.nn.functional.dropout(g(c(h)),s.dp,s.training))
        return s.o(h)
def batch(L,crop=None,rng=None):
    C=[]
    for o in L:
        n=len(o['y']);a=0
        if crop and n>crop:a=rng.integers(0,n-crop+1);n=crop
        C.append((o['X'][a:a+n],o['y'][a:a+n],o['w'][a:a+n]))
    m=max(len(c[1]) for c in C);x=np.zeros((len(C),NF,m),np.float32);y=np.zeros((len(C),2,m),np.float32);w=np.zeros((len(C),m),np.float32)
    for j,(a,b,c) in enumerate(C):x[j,:,:len(b)]=a.T;y[j,:,:len(b)]=b.T;w[j,:len(b)]=c
    return map(torch.from_numpy,(x,y,w))
def loss(o,y,w):
    s=torch.nn.functional.softplus(o[:,2])+.006;l=0
    for j in(0,1):
        z=(y[:,j]-o[:,j])/s;l=l+(2.*torch.log1p(z*z/3)+torch.log(s))      # student-t nu=3
    return (l*w).sum()/w.sum()/2
def pred(net,L):
    net.eval()
    with torch.no_grad():return [net(torch.from_numpy(o['X'].T[None]))[0].numpy().T for o in L]
def metr(P,L,j,mask=None,seed=0):
    """per song r and pooled EV (1-SSE/SST around each song's own mean) with song bootstrap"""
    r=[];E=[]
    for p,o in zip(P,L):
        m=o['ok'].copy()
        if mask is not None:m&=mask(o)
        if m.sum()<(8 if mask is None else 3):continue
        y=o['y'][:,j][m];q=p[:,j][m]
        if mask is None:y=y-y.mean();q=q-q.mean();r.append(np.corrcoef(y,q)[0,1] if y.std()>1e-6 and q.std()>1e-9 else np.nan)
        else:
            a=o['ok'];y=y-o['y'][:,j][a].mean();q=q-p[:,j][a].mean()
        E.append(((y-q)**2).sum());E.append((y**2).sum())
    E=np.array(E).reshape(-1,2);g=np.random.default_rng(seed);b=g.integers(0,len(E),(1000,len(E)));ev=1-E[b,0].sum(1)/E[b,1].sum(1);f=lambda x:tuple(np.round(np.percentile(x,[2.5,97.5]),3))
    r=np.array(r);r=r[~np.isnan(r)];rb=[np.mean(r[g.integers(0,len(r),len(r))]) for _ in range(1000)] if len(r) else [np.nan]
    return dict(EV=round(1-E[:,0].sum()/E[:,1].sum(),4),EVci=f(ev),r=round(float(r.mean()),3) if len(r) else None,rci=f(rb),n=len(E))
def fit(net,tr,va,ep=60,lr=3e-3,bs=16,seed=0,log='',crop=192,pat=14):
    torch.manual_seed(seed);g=np.random.default_rng(seed);opt=torch.optim.AdamW(net.parameters(),lr,weight_decay=.02);n=len(tr)//bs*2;sch=torch.optim.lr_scheduler.OneCycleLR(opt,lr,total_steps=ep*n+1);best=(9,None,0);t0=time.time()
    vb=[tuple(batch(va[a:a+16])) for a in range(0,len(va),16)]
    for e in range(ep):
        net.train();L=0
        for _ in range(n):
            x,y,w=batch([tr[k] for k in g.integers(0,len(tr),bs)],crop,g);l=loss(net(x),y,w);opt.zero_grad();l.backward();torch.nn.utils.clip_grad_norm_(net.parameters(),1.);opt.step();sch.step();L+=l.item()
        net.eval()
        with torch.no_grad():v=sum(loss(net(x),y,w).item()*w.sum().item() for x,y,w in vb)/sum(w.sum().item() for _,_,w in vb)
        if v<best[0]:best=(v,{k:z.clone() for k,z in net.state_dict().items()},e)
        if e%5==4:print(log,e,round(L/n,4),round(v,4),round(time.time()-t0),'s',flush=True)
        if e-best[2]>pat and e>ep*.5:break
    net.load_state_dict(best[1]);return best[0]
if __name__=='__main__':
    tr,va=sp['train'],sp['val'];print({k:len(v) for k,v in sp.items()},flush=True)
    # reliability ceiling
    for nm,f in(('beat',lambda a:a),('bar',lambda a:a[:len(a)//4*4].reshape(-1,4).mean(1))):
        R=[np.corrcoef(f(o['h0'])[f(o['ok']*1.)==1],f(o['h1'])[f(o['ok']*1.)==1])[0,1] for o in va];print('split-half r',nm,np.nanpercentile(R,[10,25,50,75]).round(3))
    from sklearn.linear_model import Ridge
    from sklearn.ensemble import HistGradientBoostingRegressor as GB
    X=np.concatenate([o['X'][o['ok']] for o in tr]);Y=np.concatenate([o['y'][o['ok']] for o in tr]);print('beats',len(Y),flush=True)
    ctx=lambda X:np.concatenate([X]+[np.pad(X,((max(-k,0),max(k,0)),(0,0)),'edge')[max(k,0):len(X)+max(k,0)] for k in(-4,-2,-1,1,2,4)],1)
    XC=np.concatenate([ctx(o['X'])[o['ok']] for o in tr]);R={}
    for nm,cx,mk in(('ridge',lambda x:x,lambda:Ridge(30)),('gbdt',lambda x:x,lambda:GB(loss='absolute_error',max_iter=250,learning_rate=.05,max_leaf_nodes=15,min_samples_leaf=400,l2_regularization=10)),('gbdt_l2',lambda x:x,lambda:GB(max_iter=150,learning_rate=.04,max_leaf_nodes=12,min_samples_leaf=600,l2_regularization=20)),('gbdt_l2_ctx',ctx,lambda:GB(max_iter=150,learning_rate=.04,max_leaf_nodes=12,min_samples_leaf=600,l2_regularization=20,max_features=.3))):
        ms=[mk().fit(X if cx is not ctx else XC,Y[:,j]) for j in(0,1)];P=[np.stack([m.predict(cx(o['X'])) for m in ms],1) for o in va]
        for j,t in((0,'vs median'),(1,'vs trend')):print(nm,t,metr(P,va,j),flush=True)
        R[nm]=P
    for ch in(16,28):
        net=TCN(ch);v=fit(net,tr,va,log=f'tcn{ch}');torch.save((net.state_dict(),ch),W+f'a_tcn{ch}.pt');P=pred(net,va);R[f'tcn{ch}']=P
        for j,t in((0,'vs median'),(1,'vs trend')):print(f'tcn{ch}',sum(p.numel() for p in net.parameters()),round(v,4),t,metr(P,va,j),flush=True)
    pickle.dump(R,open(W+'aval.pkl','wb'))
