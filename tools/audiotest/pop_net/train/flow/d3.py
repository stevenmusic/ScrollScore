# offline bench of the per-onset timing on vs+vf (human tempo, observed through the 32 ms grid). floors: human onsets with the evenness rule applied
import sys
REFA=sys.argv[1:];sys.argv=['x','vs','cur6']+REFA
from d1 import *
import json,torch
HB=json.load(open('habit.json'));FN2=FN
def rw(o,lo=.25,a=260,b=400):return even_r(o,lo,a,b)
def even_r(o,lo,a,b):
    f=np.exp2(o['X'][:,23]*2)*250;n=np.exp2(o['X'][:,24]*2)*250;z=np.minimum(f,n);u=o['u'];d=np.diff(np.r_[u[0]-99,u,u[-1]+99]);eq=d[1:]==d[:-1]  # note k sits between equal gaps
    ev=eq|np.r_[False,eq[:-1]]|np.r_[eq[1:],False];return np.where(ev,np.interp(z,[a,b],[lo,1]),1),np.r_[False,(d[1:-1]<=6)&(np.maximum(z[1:],z[:-1])<b)]
def lp(o,e,sg,lo,a=260,b=400,g=1.):
    """inside fast runs: keep lo of the note-to-note jitter, all of the slow drift (gauss sg notes)"""
    r,_=even_r(o,lo,a,b);w=np.exp(-.5*(np.arange(-8,9)/sg)**2);n=len(e);s=np.empty(n)
    u=o['u']
    for t in range(n):
        j=np.arange(max(0,t-8),min(n,t+9));ww=np.exp(-.5*((j-t)/sg)**2)*(np.abs(u[j]-u[t])<=8*12);s[t]=(ww*e[j]).sum()/ww.sum()
    return r*e+(1-r)*s*g
def lvhat(o):X=o['X'][:,:42];return float(np.r_[X.mean(0),X.std(0)]@HB['w']+HB['b'])
def ratio(o,ee):return OR.runs(o,o['B'],ee)
def bench(L,fn,names=None,top=0,show=True):
    with mp.Pool(4) as P:R=P.map(fn,list(enumerate(L)),chunksize=2)
    H=[r['human'][0] for r in R];h=np.concatenate(H);J=[l for l in R[0] if l!='human']
    with mp.Pool(4) as P:U=P.starmap(judge.auc,[(H,[r[l][0] for r in R],3) for l in J])
    hs=np.log([x[:,1].mean() if len(x) else np.nan for x in H])
    for l,au in zip(J,U):
        A=[r[l][0] for r in R];d=np.concatenate([r[l][1] for r in R]);as_=np.log([x[:,1].mean() if len(x) else np.nan for x in A]);g=np.isfinite(hs+as_)
        t=''
        if top:
            a=np.concatenate(A);s=[]
            for j,n in enumerate(FN):
                p=np.isfinite(h[:,j]);q=np.isfinite(a[:,j]);s.append((RA(np.r_[np.zeros(p.sum()),np.ones(q.sum())],np.r_[h[p,j],a[q,j]]),n))
            s.sort(key=lambda z:-abs(z[0]-.5));t=' '.join('%s %.2f'%(n,v) for v,n in s[:top])
        print('%-22s AUC %.3f | runs p50 %.1f p90 %.1f | song sd %.2f/%.2f r %.2f mean %+.2f | %s'%(l,au,100*np.median(d),100*np.percentile(d,90),as_[g].std(),hs[g].std(),np.corrcoef(hs[g],as_[g])[0,1],(as_-hs)[g].mean(),t),flush=True)
    return R
def load():
    import ong;return [ong.prep(o) for o in pickle.load(open('/home/user/work/t2/o.pkl','rb')) if o['split'] in('vs','vf')]
def put(o,out,n,ee,sd):E,Y,K=OR.observe(o,o['B'],ee,sd);out[n]=(ofeats(o,E,Y,K),ratio(o,ee))
def base(o):e,y,kk=OR.refit(o,o['k']);return e,y,{'human':(ofeats(o,e,y,kk),)}
