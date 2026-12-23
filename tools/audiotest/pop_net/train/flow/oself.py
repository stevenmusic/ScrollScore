# self-play for the onset net: play training songs, a critic (cross-fitted by song) weighs every passage by how human it looks, refit the net on its own weighted takes + human data
# usage: oself.py <from> <to> <beta> <real share> <lr> <epochs>
import sys;ARG=sys.argv[1:];sys.argv=['x']
import d9;from d9 import *;import ong,time;from sklearn.ensemble import HistGradientBoostingClassifier as HG
B0.update(sh=.7,dm=3.);S=6;QS=(('_X',),)
SRC=ARG[0];NETS=[OR.load(SRC)]
nz=lambda e,g:(e+g.uniform(-ong.Q,ong.Q,len(e))+g.uniform(-ong.Q,ong.Q,len(e))).clip(-9,9).astype(np.float32)
def gen(a):
    torch.set_num_threads(1);sd,o=a;k=K[o['i']];off=o['b0']%2;rs=np.random.default_rng(sd).random();p=lvhat(o);q=B0
    he=cap(o,o['e'].clip(-.09,.09),.05);out=[]
    def ob(t,x):return OR.refit(o,np.floor((t+x+rs*F)/F))
    E,Y,Q=ob(np.interp(o['xg'],np.arange(len(o['B'])),o['B']),he);H=ofeats(o,E,Y,Q)
    for j in range(S):
        g=np.random.default_rng(sd*100+j);z=g.normal(size=2)
        if j%3==0:YS,M=LA.roll(A,k,1.,16,sd*100+j);y0=pick(YS,M,.8)
        y=sh(y0,q['sh']);y=y-np.median(y);y=caps(y*q['g']*np.exp(q['so']*np.clip(z[0],-2,q['c'])),.05);T=tm(o,k,y);t=np.interp(o['xg']*24,np.arange(len(T)),T);yo=np.interp(np.arange(len(o['B'])-1)*2-off+1,k['ix']+1,y);lv=float(np.clip(p+q['off']+q['sp']*z[1],-1.2,.6))
        r=OR.roll(NETS,o,yo,S=1,seed=sd*100+j,lv=lv,noise=False)[0][0];x=r*q['og']+drift(o,q['ds'],q['dm'],g);E,Y,Q=ob(t,cap(o,x.clip(-.12,.12),.05));out.append((r*100,lv,ofeats(o,E,Y,Q)))
    return H,out
def spread(o,w):
    n=len(o['u']);s=np.zeros(n);c=np.zeros(n);i=0
    for a in range(16,n-48-16,24):
        if o['ok'][a:a+48].mean()<.95:continue
        s[a:a+48]+=w[i];c[a:a+48]+=1;i+=1
    return np.where(c>0,s/np.maximum(c,1),np.nan)
if __name__=='__main__':
    to,beta,real,lr,ep=ARG[1],*map(float,ARG[2:6]);rnd=int(''.join(c for c in to if c.isdigit()) or 0);t0=time.time()
    L=[ong.prep(o) for o in pickle.load(open('o.pkl','rb')) if o['split']=='train' and o['i'] in K];L=[o for o in L if o['ok'].mean()>.6]
    with mp.Pool(4) as P:R=P.map(gen,[(20000+3000*rnd+i,o) for i,o in enumerate(L)],chunksize=2)
    print(len(L),'songs played',round(time.time()-t0),'s',flush=True);D=[];LO=[]
    for f in(0,1):
        I=[i for i in range(len(L)) if i%2!=f];H=np.concatenate([R[i][0] for i in I]);X=np.concatenate([t[2] for i in I for t in R[i][1]]);y=np.r_[np.ones(len(H)),np.zeros(len(X))];m=HG(max_iter=150,max_depth=3,learning_rate=.05,random_state=rnd).fit(np.r_[H,X],y,sample_weight=np.r_[np.full(len(H),len(X)/len(H)),np.ones(len(X))])
        hh,xx=[],[]
        for i in range(len(L)):
            if i%2!=f:continue
            if len(R[i][0]):hh+=list(m.decision_function(R[i][0]))
            Z=[(r,lv,m.decision_function(ff)) for r,lv,ff in R[i][1] if len(ff)]
            if not Z:continue
            bl=np.mean([z[2] for z in Z],0)
            for r,lv,s in Z:xx+=list(s);D.append((L[i],r,lv,np.nan_to_num(np.exp(beta*spread(L[i],s-bl)).clip(.02,12),nan=0.)))
        LO.append(judge.roc_auc_score(np.r_[np.ones(len(hh)),np.zeros(len(xx))],hh+xx))
    print('critic AUC on songs it did not train on',np.round(LO,3),flush=True)
    s,c=torch.load(f'o_{SRC}.pt');net=ong.Net(*c);net.load_state_dict(s);torch.set_num_threads(4);torch.manual_seed(rnd);g=np.random.default_rng(rnd);opt=torch.optim.AdamW(net.parameters(),lr,weight_decay=.01);bs=16;n=int(ep*len(D)/(bs*(1-real)));nr=int(bs*real);avg={k:v.clone() for k,v in net.state_dict().items()};mw=np.mean([d[3].mean() for d in D]);LS=[0,0]
    for b in range(n):
        for q in opt.param_groups:q['lr']=lr*min(1,b/30)*(1-b/n)
        C=[]
        for j in g.integers(0,len(D),bs-nr):
            o,r,lv,w=D[j];y=(r+g.uniform(-ong.Q,ong.Q,len(r))).clip(-9,9).astype(np.float32);C.append(({**o,'y':y,'H':ong.hist(nz(r,g),o['u'],o['ab48'],o['m'],o['sim'],o['ok']),'lv':lv},w/mw))
        RR=[(L[j],None) for j in g.integers(0,len(L),nr)];cr=384;Z=[]
        for o,w in C+RR:
            N=len(o['y']);V=o['V'];f=1.
            if w is None and g.random()<.3:V=V*0;f=0.
            x=ong.inp(o,V,f);a=g.integers(0,N-cr+1) if N>cr else 0;s_=slice(a,a+cr);Z.append((x[s_],o['H'][s_],o['y'][s_],(o['ok']*(1. if w is None else w))[s_].astype(np.float32)))
        m=max(len(z[2]) for z in Z);T=[np.zeros((len(Z),m)+z.shape[1:],np.float32) for z in Z[0]]
        for i,z in enumerate(Z):
            for q,v in zip(T,z):q[i,:len(v)]=v
        x,H,y,w=map(torch.from_numpy,T);net.train();mm,d=net(x.transpose(1,2),H);l=((ong.nll(d,y)+.1*torch.nn.functional.huber_loss(mm,y,reduction='none',delta=3.))*w).sum()/w.sum();opt.zero_grad();l.backward();torch.nn.utils.clip_grad_norm_(net.parameters(),1.);opt.step();LS[0]+=l.item();LS[1]+=1
        if b%150==149:print(b+1,n,'loss %.4f'%(LS[0]/LS[1]),round(time.time()-t0),'s',flush=True);LS=[0,0]
    torch.save((net.state_dict(),c),f'o_{to}.pt')
