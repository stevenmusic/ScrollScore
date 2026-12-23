import pickle,numpy as np
Q=pickle.load(open('r17/key4.pkl','rb'));T,X_,AX=Q[:430],Q[430:607],Q[607:];k=np.arange(128);src=lambda n:int(n.split('_')[1])
def hp(a,n,s=5):W=np.exp(-.5*((k[:,None]-k)/s)**2)*np.sqrt(n);return a-(W@a)/np.maximum(W.sum(1),1e-9)
def fit(S,w,lam=60,sl=1,use=3):
    P=np.concatenate([d[1] for d in S]);W=np.concatenate([np.full(len(d[1]),w(d)) for d in S]);e=8.5*np.concatenate([d[2]-d[use] for d in S]);x=np.clip(np.concatenate([d[3] for d in S]),-2,2)
    b=lambda v:np.bincount(P,W*v,128);n,sx,xx,y,xy=b(np.ones(len(P))),b(x),b(x*x),b(e),b(x*e);a=np.zeros((2,128))
    for j in k:a[:,j]=np.linalg.solve([[n[j]+lam,sx[j]*sl],[sx[j]*sl,xx[j]+(2*lam if sl else 1e12)]],[y[j],xy[j]*sl])
    return np.array([hp(a[0],n),hp(a[1],n)])
def ev(S,f,use=4):
    a=b=n=0
    for d in S:
        r=8.5*(d[2]-d[use]);t=f(d);t=t[0][d[1]]+t[1][d[1]]*np.clip(d[3],-2,2);a+=(r**2).sum();b+=((r-t)**2).sum();n+=len(r)
    return (a-b)/n   # variance explained, velocity units squared
one=lambda d:1.
for use,nm in((4,'against the net (what a judge can still see)'),(3,'against the blurred model')):
    print(nm)
    print(' const',round(ev(X_,lambda d,t=fit(T,one,sl=0):t,use),3),'const+slope',round(ev(X_,lambda d,t=fit(T,one):t,use),3),'with aux',round(ev(X_,lambda d,t=fit(T+AX,one):t,use),3))
    for z in(0,.05,.2,.5):
        for lam in(60,300):
            t={u:fit(T,lambda d,u=u:1. if src(d[0])==u else z,lam) for u in(1,2,3,4)};print('  per source z',z,'lam',lam,round(ev(X_,lambda d:t[src(d[0])],use),3),{u:round(ev([d for d in X_ if src(d[0])==u],lambda d:t[u],use),3) for u in t})
t=fit(T,one);i=np.arange(33,95);print('jagged sd const %.2f slope %.2f'%(t[0][i].std(),t[1][i].std()));print({int(j):round(float(t[0][j]),1) for j in range(60,94)})
a=fit(T,one)[0][i];b=fit(X_,one)[0][i];c=fit(AX,one)[0][i];print('corr T/X/AX',np.corrcoef([a,b,c]).round(2))
