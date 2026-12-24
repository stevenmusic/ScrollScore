# 旋律停下來之後,新句從小節第一拍 / 弱起 / 反拍進來時,真人各慢多少:python3 entry.py(讀資料那段跟 direction.py 同一份)
import os
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'direction.py')).read().split('print(len(P)')[0])
# 旋律停>=2拍後的新句:依進來的位置(小節內拍)分組;速度對齊小節線
from collections import defaultdict
R=defaultdict(list)
for s,k0,v,b,mel,q,p in S:
    z=v-G(v,16)
    if np.std(G(z,1))<.006 or b>125: continue
    acc=set(int(a)//12 for a,x in zip(q,p) if x<60)
    A=defaultdict(list)
    for x,y in zip(mel[:-1],mel[1:]):
        if y-x<24: continue
        pos=y%48
        c='down' if pos<=1 else 'pickup' if pos>=30 else 'after' if pos<=18 else 'mid'
        bar=(y//48+(1 if c=='pickup' else 0))*4   # 對齊的小節線
        i=bar-k0
        if 8<=i<len(z)-8: A[c].append(z[i-6:i+6])
    base=np.mean([z[i-6:i+6] for i in range(8,len(z)-8,4)],0)
    for c in list(A): A[c]=[x-base for x in A[c]]
    for c,l in A.items(): R[c].append(np.mean(l,0))
print('每拍速度%(相對附近) 小節線在第7個數字之前')
for c,l in R.items():
    l=np.array(l)*100;print(c,len(l),np.round(l.mean(0),2),'±%.2f'%(l.std()/len(l)**.5))

    d=l[:,2:6].mean(1); print('   前4拍 p10/25/50 ',np.round(np.percentile(d,[10,25,50]),2),'t=%.1f'%(d.mean()/d.std()*len(d)**.5))
