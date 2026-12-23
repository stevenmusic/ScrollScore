"""which form of per-key correction generalises to unseen songs? constant / slope with expected loudness / per source"""
import sys;sys.argv=['x'];exec(open('/home/user/work/vel/r12/res.py').read().split("if __name__")[0])
torch.set_num_threads(4)
def pack(Q):
    M=pred('r12/ck_F2.pt',Q);return[(np.asarray(r['p']).astype(int),m,(r['y']-m)*np.std(r['v'].astype(float)),int(r['name'].split('_')[1]),np.std(r['v'].astype(float))) for r,m in zip(Q,M)]
A=pack(TR);B=pack(VA);c=lambda i,D:np.concatenate([d[i] for d in D]);P,m,e=c(0,A),c(1,A),c(2,A);s=np.concatenate([np.full(len(d[0]),d[3]) for d in A]);k=np.arange(128)
def hp(a,n):W=np.exp(-.5*((k[:,None]-k)/5)**2)*np.sqrt(n);return a-(W@a)/np.maximum(W.sum(1),1e-9)
def fitk(w,lam=60,sl=1):
    n=np.bincount(P,w,128);x=np.clip(m,-2,2);sx=np.bincount(P,w*x,128);xx=np.bincount(P,w*x*x,128);y=np.bincount(P,w*e,128);xy=np.bincount(P,w*x*e,128);a=np.zeros((2,128))
    for j in k:
        a[:,j]=np.linalg.solve([[n[j]+lam,sx[j]*sl],[sx[j]*sl,xx[j]+(lam*2 if sl else 1e12)]],[y[j],xy[j]*sl])
    return np.array([hp(a[0],n),hp(a[1],n)])
def sc(f):return np.mean([(((d[2]-f(d))/d[4])**2).mean() for d in B])
one=np.ones(len(P));T0=fitk(one,sl=0);T1=fitk(one);print('none',sc(lambda d:0).round(4),'const',sc(lambda d:T0[0][d[0]]).round(4),'const+slope',sc(lambda d:T1[0][d[0]]+T1[1][d[0]]*np.clip(d[1],-2,2)).round(4))
for z in(.05,.2,.4):
    TS={u:fitk(np.where(s==u,1,z)) for u in np.unique(s)};print('per source, others weight',z,sc(lambda d:TS.get(d[3],T1)[0][d[0]]+TS.get(d[3],T1)[1][d[0]]*np.clip(d[1],-2,2)).round(4))
print('sources',{int(u):int((s==u).sum()) for u in np.unique(s)});print('slope sd',T1[1][33:94].std().round(2),'const sd',T1[0][33:94].std().round(2))
# does it explain per-song? per-key effect inside single unseen songs
np.save('r13/key2.npy',T1)
