"""extra practice songs: the click-track covers (fixed tempo), same cleaning as r13/mk.py + cross-fitted context as r15/data15.py -> r17/aux.pkl"""
import sys;sys.argv=['x'];exec(open('/home/user/work/vel/r15/data15.py').read().split("if __name__=='__main__'")[0])
from scipy.stats import norm,rankdata
def pred(t,Q):
    c=torch.load(t,weights_only=False);n=Net(**c['cfg']);n.load_state_dict(c['sd']);n.eval()
    with torch.no_grad():return[n(collate([r]))[:,0].numpy().astype(float) for r in Q]
k=np.arange(128)
def hp(a,n):W=np.exp(-.5*((k[:,None]-k)/5)**2)*np.sqrt(n);return a-(W@a)/np.maximum(W.sum(1),1e-9)
def fitk(P,m,e,lam=60):
    n=np.bincount(P,minlength=128);x=np.clip(m,-2,2);b=lambda w:np.bincount(P,w,128);sx,xx,y,xy=b(x),b(x*x),b(e),b(x*e);a=np.zeros((2,128))
    for j in k:a[:,j]=np.linalg.solve([[n[j]+lam,sx[j]],[sx[j],xx[j]+2*lam]],[y[j],xy[j]])
    return np.array([hp(a[0],n),hp(a[1],n)])
if __name__=='__main__':
    torch.set_num_threads(1);g=np.random.default_rng(5);gs=lambda v:norm.ppf((rankdata(v+g.random(len(v))-.5)-.5)/len(v)).astype(np.float32)
    R=[r for r in pickle.load(open('train.pkl','rb')) if r['kind']=='base' and r['name'] not in hum and r['name'] not in ex and np.std(r['v'].astype(float))>=5];src=lambda r:int(r['name'].split('_')[1])
    for r in R:r['y']=gs(r['v'].astype(float))
    print(len(R),flush=True)
    with Pool(2) as p:M=[m for c in p.starmap(pred,[('r12/ck_F2.pt',R[i:i+30]) for i in range(0,len(R),30)],chunksize=1) for m in c]
    print('mse F2',np.mean([((r['y']-m)**2).mean() for r,m in zip(R,M)]),flush=True);T=pickle.load(open('r13/keytab.pkl','rb'));T0=T
    Q=[i for i,r in enumerate(R) if src(r)==4];c=lambda f:np.concatenate([f(R[i],M[i]) for i in Q]);T=dict(T0);T[4]=fitk(c(lambda r,m:np.asarray(r['p']).astype(int)),c(lambda r,m:m),c(lambda r,m:(r['y']-m)*np.std(r['v'].astype(float))))
    print('key table 4: const sd %.2f, old/new corr %.2f'%(T[4][0][33:94].std(),np.corrcoef(T[4][0][33:94],T0[4][0][33:94])[0,1]))
    for r,m in zip(R,M):p_=np.asarray(r['p']).astype(int);t=T[src(r)];r['y']=gs(r['v'].astype(float)-t[0][p_]-t[1][p_]*np.clip(m,-2,2))
    J=[]
    for f in range(4):q=[r for r in R if FO(r['name'])==f];J+=[(str(f),q[i:i+20]) for i in range(0,len(q),20)]
    with Pool(2) as p:O=p.map(job,J,chunksize=1)
    D=[d for o in O for d in o];u=[(d['y']-d['mu'])/d['sd'] for d in D];print(len(D),'songs',sum(len(x) for x in u),'notes; mse',np.mean([((d['y']-d['mu'])**2).mean() for d in D]),'u sd',np.concatenate(u).std());pickle.dump(D,open('r17/aux.pkl','wb'),5)
