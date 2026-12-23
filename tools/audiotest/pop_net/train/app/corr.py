import sys;args=sys.argv[1:];sys.argv=['x',args[0]]
from crit19 import *
import crit19
def f(a_n):
    a,n=a_n;os.environ['RAW']='1';A=ld(a,n);K=KV[n];k=max(range(-32,33),key=lambda o:sum((s+o,p) in K for s,p,_,_ in A[:200]))
    X=[(s//16,v,K[(s+k,p)],r) for s,p,v,r in A if (s+k,p) in K];b=np.array([x[0] for x in X]);v=np.array([x[1] for x in X]);h=np.array([x[2] for x in X],float);r=np.array([x[3] for x in X])
    c=lambda x,y:np.corrcoef(x,y)[0,1] if x.std()>0 and y.std()>0 else 0.
    u,i=np.unique(b,return_inverse=True);m=lambda x:np.bincount(i,x)/np.bincount(i)
    o=[c(v,h),c(m(v),m(h)),c(v-m(v)[i],h-m(h)[i])]
    q=r>0;o.append(c((v-m(v)[i])[q],(h-m(h)[i])[q]) if q.sum()>20 else np.nan);return o
if __name__=='__main__':
    with Pool(2) as p:
        T={a:np.array(p.map(f,[(a,n) for n in L])) for a in args[1:]}
    b=T[args[1]]
    for a,t in T.items():
        d=t-b;print('%-4s'%a,'all/bar/within/melody',np.round(np.nanmean(t,0),3),'diff',np.round(np.nanmean(d,0),3),'se',np.round(np.nanstd(d,0)/len(L)**.5,3))
