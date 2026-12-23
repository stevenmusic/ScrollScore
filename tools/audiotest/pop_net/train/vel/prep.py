# de-duplication, augmentation, feature cache
import pickle,numpy as np,sys,json
from multiprocessing import Pool
sys.path.insert(0,'/home/user/work/vel')
from features import *
def bpm_of(s): return 60/np.median(np.diff(s['beats']))
def norm(v): return (v-v.mean())/max(2.0,v.std())
def pack(q,p,v,bpm,bars,kind,name,fold,meta=None):
    o=np.lexsort((p,q));q,p,v=q[o],p[o],v[o]
    NF,OF,BF,os,oe,ob=song_features(q.tolist(),p.astype(int).tolist(),float(bpm),bars)
    os,oe=np.array(os),np.array(oe)
    return dict(name=name,fold=fold,kind=kind,q=q.astype(np.int32),p=p.astype(np.int16),v=v.astype(np.float32),y=norm(v).astype(np.float32),bpm=float(bpm),L=bars[0][1],B=bars[0][2],
        N=np.array(NF,np.float32),O=np.array(OF,np.float32),A=np.array(BF,np.float32),no=np.repeat(np.arange(len(os)),oe-os).astype(np.int32),ob=np.array(ob,np.int32))
def base(s): # drop empty leading bars, as a real score starts with music
    q=s['q'].copy();k0=q[0]//48;q-=k0*48;return q,s['p'].astype(int),s['v'].copy(),bpm_of(s)
def thin(q,p,v,rng,frac=.2):
    # quiet accompaniment = not the top note of its onset, velocity below the song's median of such notes
    top=np.r_[q[1:]!=q[:-1],True];acc=np.where(~top)[0]
    if len(acc)<10: return q,p,v
    quiet=acc[v[acc]<=np.median(v[acc])];d=rng.choice(quiet,min(len(quiet),int(frac*len(acc))),replace=False);k=np.ones(len(q),bool);k[d]=False
    return q[k],p[k],v[k]
def thinrand(q,p,v,rng,frac):
    top=np.r_[q[1:]!=q[:-1],True];k=top|(rng.random(len(q))>frac);return q[k],p[k],v[k]
def to34(q,p,v,rng,drop=None): # delete one beat (2,3 or 4) of every bar
    d=drop or int(rng.integers(1,4));b,r=q//48,q%48;k=(r//12)!=d;r=np.where(r//12>d,r-12,r);return (b*36+r)[k],p[k],v[k]
def to68(q,p,v,rng): # delete one eighth of every half bar -> 2 groups of three eighths
    d=int(rng.integers(1,4));h,r=q//24,q%24;k=(r//6)!=d;r=np.where(r//6>d,r-6,r);return (h*18+r)[k],p[k],v[k]
def crop(q,p,v,rng,nb):
    B=q[-1]//48+1
    if B<=nb+2: return q,p,v
    a=int(rng.integers(0,B-nb+1));k=(q>=a*48)&(q<(a+nb)*48);return q[k]-a*48,p[k],v[k]
def make(a):
    s,kind,seed=a;rng=np.random.default_rng(seed);q,p,v,bpm=base(s);L,B=48,12;tern=s['tern']>.35
    if kind=='thin': q,p,v=thin(q,p,v,rng)
    elif kind=='thinr': q,p,v=thinrand(q,p,v,rng,rng.uniform(.1,.4))
    elif kind=='34': q,p,v=to34(q,p,v,rng);L=36
    elif kind=='68': q,p,v=to68(q,p,v,rng);L,B=36,18
    elif kind=='128': q=q*3//2;bpm*=1.5;L,B=72,18   # triplet songs written in 12/8 (q*3/2 exact for the 1/3-beat grid)
    elif kind=='dbl': q=q*2;bpm*=2
    elif kind=='24': L=24
    elif kind=='crop': q,p,v=crop(q,p,v,rng,int(rng.integers(4,20)))
    elif kind=='crop8': q,p,v=crop(q,p,v,rng,8)
    if len(q)<30: return None
    return pack(q,p,v,bpm,simple_bars(q,L,B),kind,s['name'],s['fold'])
def split(S):
    f=np.array([s['fold'] for s in S]);d=np.load('dedup_scores.npz');e=np.load('dedup_scores2.npz')
    X=np.maximum(np.maximum(e['dbl'],e['half']),0)
    D=(d['J2']>=.33)|(d['J1']>=.025)|(X>=THR2);D=D|D.T
    te=f==0;dt=D[te].any(0);va=(f==1)&~dt;dv=D[f==1].any(0);tr=(f>=2)&~dt&~dv
    return f,te,va,tr,dt,dv
THR2=.40
if __name__=='__main__':
    S=pickle.load(open('/home/user/work/pop.pkl','rb'));f,te,va,tr,dt,dv=split(S)
    e=np.load('dedup_scores2.npz')
    for k in('null','dbl','half'):m=e[k][f<=1].max(1);print(k,np.percentile(m,[50,90,95,99,100]).round(3))
    print('test',te.sum(),'val',va.sum(),'of',(f==1).sum(),'train',tr.sum(),'of',(f>=2).sum(),'notes tr/va/te',[sum(len(s['q']) for s,k in zip(S,m) if k) for m in(tr,va,te)])
    json.dump(dict(test=[s['name'] for s,k in zip(S,te) if k],val=[s['name'] for s,k in zip(S,va) if k],train=[s['name'] for s,k in zip(S,tr) if k]),open('split.json','w'))
    J=[];rng=np.random.default_rng(0)
    for i,s in enumerate(S):
        if tr[i]:
            J.append((s,'base',i));pool=['thin','thinr','34','68','dbl' if bpm_of(s)<95 else 'thinr','24','crop','crop','crop']
            if s['tern']>.35: J.append((s,'128',i))
            for r,k in enumerate(rng.permutation(pool)[:4]): J.append((s,str(k),i+10000*(r+1)))
    EV=[(s,k,i) for i,s in enumerate(S) if va[i] for k in('base','thin','34','68','crop8')]
    TE=[(s,k,i) for i,s in enumerate(S) if te[i] for k in('base','thin','34','68','crop8')]
    with Pool(2) as P:
        for nm,j in(('val',EV),('test',TE),('train',J)):
            R=[r for r in P.imap(make,j,chunksize=8) if r];pickle.dump(R,open(nm+'.pkl','wb'),protocol=5);print(nm,len(R),flush=True)
