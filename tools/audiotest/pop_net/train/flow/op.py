# onset-level data: top-note frame of each onset, beat curve refitted from these frames, residual interval, score features, memory
import sys,pickle,numpy as np;sys.path.insert(0,'/home/user/work/timing')
from common import F
from prepa import fitB
from onf import onset,FN
SF=[FN.index(k) for k in('vel','vtop','dv','z_beat')];KF=[j for j,k in enumerate(FN) if j not in SF and k not in('slot48',)]
def feat(o):
    """network inputs per onset (score part)"""
    u,X,sets=onset(o);c=FN.index;x=lambda k:X[:,c(k)];ab=u+o['b0']*12;s12=ab%12;b4=(ab//12)%4;l=lambda a:np.log2(1+a)/3;sec=o['per']/12
    onehot=lambda a,vals:np.stack([(a==v)*1. for v in vals],1)
    A=[l(x(k)) for k in('ioi_prev','ioi_next','ioi_prev2','ioi_next2','mel_ioi','mel_prev')]+[x('ioi_ratio')/2,x('n')/4-.7,x('nlow')/3-.4,x('span')/24-.7,x('top')/12-6,x('bot')/12-4]+[x(k)/12 for k in('dtop','dtopn','dbot')]+[x('topmel'),x('nb4')/3-1,x('logbpm'),x('rep4'),x('rep8'),(x('bot')<48)*1.,(x('nlow')>=2)*1.,x('samepc'),np.log2(np.maximum(20,x('ioi_prev')*sec*1000)/250)/2,np.log2(np.maximum(20,x('ioi_next')*sec*1000)/250)/2,x('runl')/8,x('runr')/8,(x('endd')<2)*1.,np.exp(-u/48.)]
    XX=np.c_[np.stack(A,1),onehot(s12,(0,2,3,4,6,8,9,10)),onehot(b4,range(4)),np.isin(s12,(1,5,7,11))].astype(np.float32);V=X[:,SF].astype(np.float32);return u,XX,V,sets
def memory(u,b0,sets,top):
    """index of the same place (same slot in bar, same pitches) in the most similar earlier bar"""
    ab=u+b0*12;key={};m=np.full(len(u),-1);bars={}
    for g,(a,s) in enumerate(zip(ab,sets)):bars.setdefault(int(a//48),{})[int(a%48)]=(g,s,top[g])
    ks=sorted(bars);S={k:{(sl,t) for sl,(g,s,t) in bars[k].items()} for k in ks}
    R={k:{sl for sl in bars[k]} for k in ks};sim=np.zeros(len(u))
    for j,k in enumerate(ks):
        best=(0,None)
        for h in ks[:j]:
            c=len(S[k]&S[h])/max(1,len(S[k]|S[h]))+.5*len(R[k]&R[h])/max(1,len(R[k]|R[h]))
            if c>=best[0]:best=(c,h)
        if best[1] is not None and best[0]>.3:
            for sl,(g,s,t) in bars[k].items():
                if sl in bars[best[1]]:m[g]=bars[best[1]][sl][0];sim[g]=best[0]/1.5
    return m,sim.astype(np.float32)
def residual(u,k,nb,per):
    """k: frame index per onset. returns residual to frame centre (s) and curve"""
    t=k*F;x=u/12;B,e=fitB(x,t,np.ones(len(u))*.8,nb,per,.02);return e,B
def topframe(o,ks):
    q=o['q'];u,i,c=np.unique(q,return_index=True,return_counts=True);p=o['p'];return np.array([ks[a+p[a:a+n].argmax()] for a,n in zip(i,c)])
def one(o,r=0):
    # frames are jittered inside +-1/2 before fitting the curve and used jittered as history, so the 32 ms lattice can not be read from the inputs; the target stays the frame centre (interval)
    # curve = half-bar knots (level A's own grid, constant tempo between knots); everything finer belongs to the onset level
    ks=o['kfr'];u,X,V,sets=feat(o);k=topframe(o,ks);kj=k+np.random.default_rng(o['i']*10+r).uniform(-.5,.5,len(k));xg=(u/12+o['b0']%2)/2;ng=int(np.ceil(xg[-1]+1e-9))
    B,eh=fitB(xg,kj*F,np.ones(len(u))*.8,ng,2*o['per'],.03);e=k*F-np.interp(xg,np.arange(len(B)),B);b=np.minimum(u//12,o['nb']-1);kn=np.minimum(xg.astype(int),ng-1);q,i=np.unique(o['q'],return_index=True);top=np.maximum.reduceat(o['p'],i)
    m,sim=memory(u,o['b0'],sets,top);ok=o['ok'][b]&(np.abs(e)<.09)
    y=-np.log(np.maximum(np.diff(B),.05));y=(y-np.median(y)).clip(-.3,.3);yl=np.c_[np.diff(np.r_[y[0],y]),np.diff(np.r_[y,y[-1]]),y][kn]*20
    return dict(i=o['i'],split=o['split'],u=u,X=X,V=V,eh=eh.astype(np.float32),e=e.astype(np.float32),ok=ok,m=m,sim=sim,per=o['per'],nb=o['nb'],b0=o['b0'],B=B,k=k,yl=yl.clip(-4,4).astype(np.float32),kn=kn,xg=xg.astype(np.float32),y=y.astype(np.float32))
if __name__=='__main__':
    import multiprocessing as mp;from common import songs
    D=pickle.load(open('d.pkl','rb'));S={s['i']:s for s in songs()}
    for o in D:o['kfr']=S[o['i']]['k']
    with mp.Pool(3) as P:R=P.map(one,D,chunksize=8);TR=[o for o in D if o['split']=='train'];Q=[P.starmap(one,[(o,r) for o in TR],chunksize=8) for r in (1,2)]
    pickle.dump(R,open('o.pkl','wb'));pickle.dump([[{k:v for k,v in o.items() if k in('i','e','eh','yl','ok')} for o in q] for q in Q],open('orep.pkl','wb'));T=[r for r in R if r['split']=='train'];print(len(T),sum(len(r['u']) for r in T),T[0]['X'].shape,'mem',np.mean(np.concatenate([r['m']>=0 for r in T])))
    print('jitter check',np.mean([np.std(r['eh']-r['e']) for r in T[:20]])*1000)
    e=np.concatenate([r['e'][r['ok']] for r in T])*1000;print('resid sd ms',e.std(),'true',np.sqrt(e.var()-1024/12))
    a=np.concatenate([r['e'][r['ok']&(r['m']>=0)] for r in T]);b=np.concatenate([r['e'][r['m'][r['ok']&(r['m']>=0)]] for r in T]);g=np.abs(b)<.09;print('memory r',np.corrcoef(a[g],b[g])[0,1])
    per=[]
    for r in T:
        f=r['ok']&(r['X'][:,24]*2<-.1)&(r['X'][:,23]*2<-.1);per.append(r['e'][f])
    x=np.concatenate(per)*1000;print('fast notes (<230ms both sides) true sd',np.sqrt(x.var()-85),len(x))
