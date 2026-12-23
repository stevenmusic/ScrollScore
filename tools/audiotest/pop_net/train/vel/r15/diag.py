"""paired per-song statistics human vs model; z = paired t, r = ratio of between-song spread"""
import sys;sys.path.insert(0,'/home/user/work/vel/r9')
from base import *
HV_=pickle.load(open('/home/user/work/vel/r13/hv.pkl','rb'))
def HG2(r):
    v=HV_[r['name']];v=v+np.random.default_rng(len(v)).random(len(v))-.5;return 64+8.5*norm.ppf((rankdata(v)-.5)/len(v))
import warnings;warnings.filterwarnings('ignore')
def stats(r,v):
    q=np.asarray(r['q'])//3;p=np.asarray(r['p']);top,bot=topbot(r);top=np.asarray(top);n=len(v);bar=q//16;mb=np.bincount(bar,v)/np.maximum(1,np.bincount(bar));x=v-mb[bar];pos=q%16
    ro=np.where(top&(p>=60),2,np.where(p>=60,1,0));s={}
    s['kurt_bar']=((x**4).mean()/(x**2).mean()**2)
    for a,nm in((0,'low'),(1,'in'),(2,'mel')):
        i=np.nonzero(ro==a)[0]
        if len(i)<60:continue
        y=x[i];s[nm+'_mean']=y.mean();s[nm+'_sd']=y.std();s[nm+'_pit']=np.corrcoef(p[i],y)[0,1]
        # one value per onset
        t=q[i];ut,inv=np.unique(t,return_inverse=True);m=np.bincount(inv,y)/np.bincount(inv);z=m-m.mean();S={int(k):w for k,w in zip(ut,z)}
        for L in(1,2,3,4,6,8,12,16,32,64,128):
            a_=[(S[k],S[k-L]) for k in S if k-L in S]
            if len(a_)>40:a_=np.array(a_);s[f'{nm}_ac{L}']=(a_[:,0]*a_[:,1]).mean()/z.var()
        for L in(1,2,3,4):s[f'{nm}_nac{L}']=(z[L:]*z[:-L]).mean()/z.var()
        d=np.diff(z);s[nm+'_absd']=np.abs(d).mean();s[nm+'_dkurt']=(d**4).mean()/(d**2).mean()**2;P=np.bincount(inv,p[i])/np.bincount(inv);dp=np.diff(P);s[nm+'_itv']=np.corrcoef(dp,d)[0,1];s[nm+'_leap']=np.corrcoef(np.abs(dp),d)[0,1]
        pm=np.array([y[pos[i]==k].mean() for k in range(16) if (pos[i]==k).sum()>8]);s[nm+'_posvar']=pm.std() if len(pm)>2 else np.nan
        pp=np.array([y[p[i]==k].mean() for k in range(20,110) if (p[i]==k).sum()>8]);s[nm+'_pitvar']=pp.std() if len(pp)>2 else np.nan
        pc=np.array([y[p[i]%12==k].mean() for k in range(12) if (p[i]%12==k).sum()>8]);s[nm+'_pcvar']=pc.std() if len(pc)>2 else np.nan
    # chords
    st=np.r_[0,np.nonzero(np.diff(q))[0]+1,n];c=[(x[a:b],p[a:b]) for a,b in zip(st[:-1],st[1:]) if b-a>1]
    s['ch_range']=np.mean([y.max()-y.min() for y,_ in c]);s['ch_range_sd']=np.std([y.max()-y.min() for y,_ in c]);e=[(y[0]-y[-1]) for y,_ in c];s['ch_botTop_sd']=np.std(e)
    f=[np.diff(y) for y,_ in c if len(y)>2];s['ch_adj_corr']=np.corrcoef(np.concatenate([g[1:] for g in f]),np.concatenate([g[:-1] for g in f]))[0,1] if len(f)>10 else np.nan
    # melody vs accompaniment coupling
    M={};A={}
    for k,y,a in zip(q,x,ro):(M if a==2 else A).setdefault(int(k),[]).append(y)
    K=[k for k in M if k in A]
    if len(K)>30:s['mel_acc_cc']=np.corrcoef([np.mean(M[k]) for k in K],[np.mean(A[k]) for k in K])[0,1]
    bs=np.array([x[bar==b].std() for b in np.unique(bar) if (bar==b).sum()>5]);s['barsd_mean']=bs.mean();s['barsd_sd']=bs.std();s['barsd_ac']=np.corrcoef(bs[1:],bs[:-1])[0,1]
    return s
def table(H,M,n=45):
    a=[stats(r,h) for r,h in zip(R,H)];b=[stats(r,m) for r,m in zip(R,M)];o=[]
    for k in sorted({k for s in a for k in s}):
        x=np.array([s.get(k,np.nan) for s in a]);y=np.array([s.get(k,np.nan) for s in b]);g=~np.isnan(x+y)
        if g.sum()>20:x,y=x[g],y[g];d=y-x;o.append((d.mean()/d.std()*np.sqrt(len(d)),k,x.mean(),y.mean(),x.std(),y.std(),len(d)))
    for z in sorted(o,key=lambda t:-abs(t[0]))[:n]:print('z %+5.1f %-14s human %.3f model %.3f  song sd %.3f %.3f'%z[:6])
if __name__=='__main__':
    U=pickle.load(open(sys.argv[1],'rb'));DV=pickle.load(open('r15/dval.pkl','rb'));table([HG2(r) for r in R],[gz(64+8.5*(d['mu']+d['sd']*u)) for d,u in zip(DV,U)])
