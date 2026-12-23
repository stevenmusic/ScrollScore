import numpy as np
def pr(a,b):
    if len(a)<5 or a.std()<1e-9 or b.std()<1e-9: return np.nan
    return float(np.corrcoef(a,b)[0,1])
def barmean(bar,v,minn=4):
    n=np.bincount(bar);s=np.bincount(bar,v);k=n>=minn;return s[k]/n[k],k
def smooth(x,w=2): return np.array([x[max(0,i-w):i+w+1].mean() for i in range(len(x))])
def corr(s,h,a):
    """s: packed song; h human, a model (note arrays) -> bar, contour, within-bar, all"""
    bar=s['ob'][s['no']];hb,k=barmean(bar,h);ab,_=barmean(bar,a);m=k[bar]
    n=np.bincount(bar);n=np.maximum(n,1);rh=h-(np.bincount(bar,h)/n)[bar];ra=a-(np.bincount(bar,a)/n)[bar]
    return dict(bar=pr(ab,hb),contour=pr(smooth(ab),smooth(hb)),within=pr(ra[m],rh[m]),all=pr(a,h),nmae=float(np.abs(a-h).mean()))
def topbot(s):
    q=s['no'];top=np.r_[q[1:]!=q[:-1],True];bot=np.r_[True,q[1:]!=q[:-1]];return top,bot
def spread(s,v):
    """human-spread statistics on velocities v"""
    p=s['p'].astype(float);no=s['no'];bar=s['ob'][no];top,bot=topbot(s);n=np.bincount(no);multi=n[no]>=2;R={}
    bm,_=barmean(bar,v);nb=np.maximum(np.bincount(bar),1)
    R['sd']=v.std();R['bar_sd']=bm.std();R['bar_p90_p10']=np.percentile(bm,90)-np.percentile(bm,10)
    R['contour_sd']=smooth(bm).std();R['bar_adj']=np.abs(np.diff(bm)).mean() if len(bm)>1 else np.nan
    R['within_sd']=(v-(np.bincount(bar,v)/nb)[bar]).std()
    mel=top&(p>=60);R['mel_acc_gap']=v[mel].mean()-v[~mel].mean() if mel.any() and (~mel).any() else np.nan
    t=top&multi
    so=np.bincount(no,v);o=no[t];R['top_minus_rest']=(v[t]-(so[o]-v[t])/(n[o]-1)).mean() if t.any() else np.nan
    mv=v[mel];d=np.diff(mv);R['mel_adj_sd']=d.std() if len(d)>3 else np.nan;R['mel_adj_abs']=np.abs(d).mean() if len(d)>3 else np.nan
    R['mel_adj_ge10']=np.mean(np.abs(d)>=10) if len(d)>3 else np.nan
    x=mv-mv.mean();R['mel_lag1']=pr(x[1:],x[:-1]) if len(x)>10 else np.nan
    n4=n[no]>=3;inner=n4&~top;     # spread inside a chord without its top note
    c=np.bincount(no[inner],minlength=len(n));k=c>=2
    if k.any():
        m1=np.bincount(no[inner],v[inner],minlength=len(n))[k]/c[k];m2=np.bincount(no[inner],v[inner]**2,minlength=len(n))[k]/c[k]
        R['inner_sd']=np.sqrt(np.maximum(0,(m2-m1**2)*c[k]/(c[k]-1))).mean()
    else: R['inner_sd']=np.nan
    lo=bot&(p<60);lv=v[lo];R['bass_adj_sd']=np.diff(lv).std() if len(lv)>4 else np.nan
    R.update(outliers(s,v));return R
def outliers(s,v,W=48):
    """isolated jumps: note minus the median of same-role notes within +-1 bar (at least 4), in units of 1 velocity; share above +8/+12, below -12"""
    top,bot=topbot(s);p=s['p'];role=np.where(top&(p>=60),0,np.where(bot&(p<60),1,2));q=s['q'].astype(float);D=[]
    for r in range(3):
        i=np.where(role==r)[0]
        if len(i)<6: continue
        qq=q[i];vv=v[i];a=np.searchsorted(qq,qq-W);b=np.searchsorted(qq,qq+W,'right')
        for k in range(len(i)):
            if b[k]-a[k]>=5: D.append(vv[k]-np.median(np.delete(vv[a[k]:b[k]],k-a[k])))
    D=np.array(D)
    if len(D)<10: return dict(out_p99=np.nan,out_hi12=np.nan,out_lo12=np.nan,out_max=np.nan)
    return dict(out_p99=np.percentile(D,99),out_hi12=np.mean(D>12)*100,out_lo12=np.mean(D<-12)*100,out_max=D.max())
def boot(x,B=4000,seed=0):
    x=np.asarray(x,float);x=x[~np.isnan(x)];r=np.random.default_rng(seed);m=np.median(x[r.integers(0,len(x),(B,len(x)))],1);return np.median(x),*np.percentile(m,[2.5,97.5]),len(x)
def fmt(x): m,l,h,n=boot(x);return f'{m:.3f} [{l:.3f},{h:.3f}]'
def table(rows,keys=None):
    keys=keys or list(rows[0]);return {k:fmt([r[k] for r in rows]) for k in keys}
