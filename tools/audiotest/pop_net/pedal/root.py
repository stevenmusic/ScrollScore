import pickle,json,numpy as np
from met import *
VN=set(json.load(open('val.json')));va=[r for r in pickle.load(open('d.pkl','rb')) if r['name'] in VN]
S={s['name']:s for s in pickle.load(open('/root/work/pop.pkl','rb')) if s['name'] in VN};P=pickle.load(open('E4.val','rb'))
print(S[va[0]['name']]['ch'][:6]);G={k:[] for k in('原','根音','根音且拍1/3','根音,低音也換','小節頭低音換')};rate={k:[] for k in G}
for i,r in enumerate(va):
    s=S[r['name']];n=r['n'];root=[];pr=None
    for b,x in s['ch']:
        q=str(x).split('_')[0].split(':')[0]
        if q!=pr and pr is not None:root.append(int(round(b*4)))
        pr=q
    root=np.array([k for k in root if 0<k<n],int);lo=np.full(n,999)
    np.minimum.at(lo,r['q'],r['p'])
    low=lambda k:lo[k:k+4].min()
    prev=lambda k:lo[max(0,k-16):k].min()
    ok=lambda k:lo[k]<60 and lo[k]<=low(k) and prev(k)<999 and lo[k]%12!=prev(k)%12
    db=np.array([k for k in range(16,n,16) if ok(k)],int)
    sets={'原':[], '根音':root,'根音且拍1/3':root[root%8==0],'根音,低音也換':[k for k in root if ok(k)],'小節頭低音換':db}
    for nm,k in sets.items():
        k=np.array(k,int);a=P[1 if nm[0]=='小' else 0][i]>.4;a=a.copy()
        if len(k):rate[nm].append([np.mean(r['y'][k]>0),np.mean(a[k])])
        a[k]=1;G[nm].append(score(r,a))
for k in G:rep(k,G[k]);print('   真人在這裡放開 / 模型',np.mean(rate[k],0).round(3) if rate[k] else '')
