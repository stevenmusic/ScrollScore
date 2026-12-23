"""role-mean fix fitted per model, then judged"""
import sys;TG=sys.argv[1:];sys.argv=['x'];sys.path[:0]=['/home/user/work/vel/r15'];from smp15 import *;import smp15,e9
def rl(d):no=np.asarray(d['no']);p=np.asarray(d['p']);t=np.r_[no[1:]!=no[:-1],True];return np.where(t&(p>=60),2,(p>=60)*1)
RL=[rl(d) for d in DV];r=np.concatenate(RL);h=np.concatenate([(d['y']-d['mu'])/d['sd'] for d in DV]);P={}
smp15.NET={t:net(t) for sp in TG for t in sp.split('+')}
with Pool(4) as p:
    for t in TG:
        U=p.map(job,[(t,i) for i in range(75)],chunksize=2);pickle.dump(U,open(os.environ.get('RD','r13')+'/u_'+t.replace('/','_')+'.pkl','wb'));z=np.concatenate(U);C=np.array([h[r==k].mean()-z[r==k].mean() for k in(0,1,2)]);print(t,'fix',C.round(3),'sd',[(h[r==k].std()/z[r==k].std()).round(3) for k in(0,1,2)],flush=True)
        for s in(1,1.05):P[t[-20:]+' x%g'%s]=[gz(64+8.5*(d['mu']+d['sd']*(s*u+C[k]))) for d,u,k in zip(DV,U,RL)]
e9.go(P,HU)
