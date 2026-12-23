import sys;sys.argv=['appj','vs','full']
from appj import *
import ong
names=open('/home/user/work/vs.txt').read().split();O={o['i']:ong.prep(o) for o in pickle.load(open('o.pkl','rb')) if o['split']=='vs'};D={o['i']:o for o in pickle.load(open('d.pkl','rb'))};I=[i for i in O if NM[i] in names]
net=[OR.load('F')]
def f(i):
    o=O[i];d=D[i];s=o['ab48']%12;ok=o['ok'];h=OR.refit(o,o['k'])[0]
    y=o['y'] if 0 else None
    raw,mean=OR.roll(net,o,None,S=1)
    # python generated -> grid -> refit
    B=o['B'];gen=OR.observe(o,B,raw[0])[0];gm=OR.observe(o,B,mean)[0];R={}
    j=json.load(open(f'/home/user/work/app/nn/full/{NM[i]}.json'));N=np.array(j['notes'],float);q=np.round(N[:,0]*48).astype(int)
    S=set(zip(q//3,N[:,1].astype(int)));best=max(range(-40,41),key=lambda t:sum((x,y) in S for x,y in zip((d['q']+t*12)//3,d['p'])))
    t,_=apptime(o,d,'full');ap=OR.refit(o,np.floor((t+.013)/F))[0];
    for n,e in(('human',h),('pygen',gen),('pymean',gm),('app',ap)):R[n]=[e[ok&(s==k)].mean()*1e3 if (ok&(s==k)).sum()>10 else np.nan for k in(0,3,6,9)]+[e[ok&(o['ab48']==k)].mean()*1e3 if (ok&(o['ab48']==k)).sum()>10 else np.nan for k in(0,12,24,36)]
    return R,(best+o['b0'])%4,j.get('beatPos',None)
with mp.Pool(4) as P:R=P.map(f,I)
print('slots 0 3 6 9 | beats 1 2 3 4 (ms, median over songs)')
for n in R[0][0]:print(n,np.nanmedian([r[0][n] for r in R],0).round(1), np.nanmean([r[0][n] for r in R],0).round(1))
print('phase app-vs-python',np.bincount([r[1] for r in R]),[ (r[1]) for r in R])
