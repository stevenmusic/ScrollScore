"""post-corrections of the generated variation, judged on unseen songs"""
import sys;TAG=sys.argv[1];sys.argv=['x'];sys.path[:0]=['/home/user/work/vel/r13'];import smp13;from smp13 import *;import e9
U=pickle.load(open(f'r13/u_{TAG}.pkl','rb'))
def rl(d):no=np.asarray(d['no']);p=np.asarray(d['p']);t=np.r_[no[1:]!=no[:-1],True];return np.where(t&(p>=60),2,(p>=60)*1)
RL=[rl(d) for d in DV];z=np.concatenate(U);h=np.concatenate([(d['y']-d['mu'])/d['sd'] for d in DV]);r=np.concatenate(RL);C=np.array([h[r==k].mean()-z[r==k].mean() for k in(0,1,2)]);print('role fix',C.round(3))
f=lambda g,c=0:[gz(64+8.5*(d['mu']+d['sd']*(g*u+c*C[k]))) for d,u,k in zip(DV,U,RL)]
def raw(g,c=0):return[64+8.5*(d['mu']+d['sd']*(g*u+c*C[k])) for d,u,k in zip(DV,U,RL)]
P={'as is':f(1),'role':f(1,1),'role x1.05':f(1.05,1),'role x1.1':f(1.1,1)}
# oracle: true song-level role means (upper bound of what a better melody/accompaniment balance could give)
def orc(d,u,k):
    v=d['mu']+d['sd']*u;b=np.asarray(d['ob'])[np.asarray(d['no'])];c=np.maximum(1,np.bincount(b));w=lambda x:x-(np.bincount(b,x)/c)[b];a,y=w(v),w(d['y']);o=v.copy()
    for j in(0,1,2):
        if(k==j).any():o[k==j]+=y[k==j].mean()-a[k==j].mean()
    return gz(64+8.5*o)
P['oracle song balance']=[orc(d,u,k) for d,u,k in zip(DV,U,RL)]
def orb(d,u,k):   # oracle bar means
    v=d['mu']+d['sd']*u;b=np.asarray(d['ob'])[np.asarray(d['no'])];c=np.maximum(1,np.bincount(b));m=lambda x:(np.bincount(b,x)/c)[b];return gz(64+8.5*(v-m(v)+m(d['y'])))
P['oracle bar means']=[orb(d,u,k) for d,u,k in zip(DV,U,RL)]
P['human mu, shuffled residual']=[gz(64+8.5*(d['mu']+d['sd']*np.random.default_rng(1).permutation((d['y']-d['mu'])/d['sd']))) for d in DV]
e9.go(P,HU)
