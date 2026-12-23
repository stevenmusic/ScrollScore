"""second pass of the transcriber's per-key error, with a context model that cannot see single keys (pitch blurred by +-3 semitones) -> r17/keytab2.pkl {src: [const, slope]} in velocity units"""
import sys,pickle,numpy as np,time;sys.path.insert(0,'/home/user/work/vel/r9')
from base import *;from sklearn.ensemble import HistGradientBoostingRegressor as HR
D=pickle.load(open('r15/dec.pkl','rb'));T=[d for d in D['train'] if d['kind']=='base'];AX=pickle.load(open('r17/aux.pkl','rb'));src=lambda d:int(d['name'].split('_')[1])
xa=set(open('../app/xa.txt').read().split());xb=set(open('../app/xb.txt').read().split());X_=[d for d in T if d['name'] in xa|xb];T=[d for d in T if d['name'] not in xa|xb]
SC=['itv','itvnext','gap','pos','role','nch','rank','pitch','dens','fast','downbeat'];C=[NM.index(c) for c in SC];g=np.random.default_rng(0)
def ft(d):
    f=np.asarray(mk(d,d['y'])[0],float)[:,C];return f
def go(S):
    with Pool(3) as p:return p.map(ft,S,chunksize=8)
t0=time.time();print(len(T),len(X_),len(AX),flush=True);A=[*T,*X_,*AX];Fz=go(A);nT,nX=len(T),len(X_)
# the smooth part of what the mean net knows about the bar / phrase helps a lot: bar means of mu (single keys average out)
def bar(d):
    b=np.asarray(d['ob'])[np.asarray(d['no'])];s=np.bincount(b,d['mu']);n=np.bincount(b);return (s/np.maximum(n,1))[b]
Fz=[np.c_[f,bar(d)] for f,d in zip(Fz,A)];pc=SC.index('pitch');N0=len(Fz[0][0])
fold=np.r_[np.random.default_rng(1).permutation(nT)%4,np.full(nX,-1),np.random.default_rng(2).permutation(len(AX))%4];Pd=[None]*len(A)
def blur(X,s):X=X.copy();X[:,pc]+=np.random.default_rng(s).normal(0,3,len(X));return X
def fold_(k):
    tr=[i for i in range(len(A)) if fold[i]>=0 and fold[i]!=k];X=np.concatenate([Fz[i] for i in tr]);y=np.concatenate([A[i]['y'] for i in tr]);m=HR(max_iter=150,max_depth=7,learning_rate=.1,min_samples_leaf=200,random_state=0,early_stopping=False).fit(blur(X,k),y)
    return [(i,np.mean([m.predict(blur(Fz[i],100+s)) for s in range(4)],0)) for i in range(len(A)) if fold[i]==k or(k==0 and fold[i]==-1)]
os.environ['OMP_NUM_THREADS']='1'
with Pool(3) as p:
    for o in p.imap(fold_,range(4)):
        for i,m in o:Pd[i]=m
print('mse blurred',np.mean([((d['y']-m)**2).mean() for d,m in zip(A[:nT],Pd)]).round(3),'net',np.mean([((d['y']-d['mu'])**2).mean() for d in A[:nT]]).round(3),round(time.time()-t0),flush=True)
pickle.dump([(d['name'],np.asarray(d['p']).astype(int),np.asarray(d['y'],float),m,np.asarray(d['mu'],float)) for d,m in zip(A,Pd)],open('r17/key4.pkl','wb'),5)
