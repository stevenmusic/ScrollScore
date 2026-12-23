# judge of what the App really plays (score time -> seconds + per-onset offset), seen through the same transcription grid as the recordings
# usage: appj.py set label...
import sys,json,pickle,numpy as np,multiprocessing as mp
sys.path[:0]=['/home/user/work/t2','/home/user/work/timing']
import judge,oroll as OR
from oroll import *
L=[];SETN=sys.argv[1];LA=sys.argv[2:]
NM=[s['name'] for s in pickle.load(open('/home/user/work/pop.pkl','rb'))]
def apptime(o,d,lab):
    j=json.load(open(f'/home/user/work/app/nn/{lab}/{NM[o["i"]]}.json'));N=np.array(j['notes'],float);q=np.round(N[:,0]*48).astype(int);p=N[:,1].astype(int);A={}
    for a,b,e,v in zip(q,p,N[:,4],N[:,2]):A.setdefault(a,[]).append((b,e,v))
    # beat offset between the two scores: most matching notes
    S=set(zip(q//3,p));n=len(d['q']);best=max(range(-40,41),key=lambda s:sum((x,y) in S for x,y in zip((d['q']+s*12)//3,d['p'])));m=sum((x,y) in S for x,y in zip((d['q']+best*12)//3,d['p']))/n
    B=np.array(j['beats']);u=o['u']+best*12;t=np.interp(u/12,np.arange(len(B)),B);dt=np.array([max(A[k],key=lambda z:z[0])[1] if k in A else np.nan for k in u]);h=~np.isnan(dt);dt=np.interp(u,u[h],dt[h]);return t+dt-t[0],m
def work(a):
    o,d,k,sd=a;e,y,kk=OR.refit(o,o['k']);ky=lambda y:np.interp(k['ix']+1,np.arange(len(y))*2-o['b0']%2+1,y);out={'human':(ofeats(o,e,y,kk),judge.feats(ky(y),k),y)}
    for l in LA:
        t,m=apptime(o,d,l)
        if m<.6:return None,m
        kf=np.floor((t+np.random.default_rng(sd).random()*F)/F);E,Y,K=OR.refit(o,kf);i=np.diff(t);u=np.diff(o['u']);g=(u[1:]==u[:-1])&(u[1:]<=3);r=np.abs(np.log(np.maximum(i[1:],.01)/np.maximum(i[:-1],.01)))[g]
        ok=o['ok'];out[l]=(ofeats(o,E,Y,K),judge.feats(ky(Y),k),Y,r,np.corrcoef(o['e'][ok],E[ok])[0,1],np.corrcoef(y[4:-8],Y[4:-8])[0,1],E.std()*1e3)
    return out,m
if __name__=='__main__':
    names=open(f'/home/user/work/{SETN}.txt').read().split();import ong;O={o['i']:ong.prep(o) for o in pickle.load(open('o.pkl','rb')) if o['split'] in SETN.replace('vv','vs,vf').split(',')};D={o['i']:o for o in pickle.load(open('d.pkl','rb'))};K={k['i']:k for k in pickle.load(open('k.pkl','rb'))}
    I=[i for i in O if NM[i] in names and i in K]
    with mp.Pool(4) as P:R=P.map(work,[(O[i],D[i],K[i],j) for j,i in enumerate(I)],chunksize=2)
    print(len(I),'songs, match',np.round(np.percentile([r[1] for r in R],[0,10,50]),2));R=[r[0] for r in R if r[0]];print('kept',len(R));H=[r['human'] for r in R]
    for l in LA:
        A=[r[l] for r in R];d=np.concatenate([a[3] for a in A]);print('%-9s half-bar AUC %.3f | every onset AUC %.3f | r tempo %.3f onset %.3f | onset sd %.0f ms | fast equal runs p50 %.1f%% p90 %.1f%%'%(l,judge.auc([h[1] for h in H],[a[1] for a in A],2),judge.auc([h[0] for h in H],[a[0] for a in A],2),np.nanmean([a[5] for a in A]),np.nanmean([a[4] for a in A]),np.mean([a[6] for a in A]),100*np.median(d),100*np.percentile(d,90)),flush=True)
    h=np.log([r['human'][0][:,0].mean() if len(r['human'][0]) else np.nan for r in R])
    for l in LA:a=np.log([r[l][0][:,0].mean() if len(r[l][0]) else np.nan for r in R]);g=np.isfinite(h+a);print('%-9s per-song tightness: r with human %.2f, sd of log %.2f (human %.2f), mean %.1f ms (human %.1f)'%(l,np.corrcoef(h[g],a[g])[0,1],a[g].std(),h[g].std(),10*np.exp(a[g]).mean(),10*np.exp(h[g]).mean()))
