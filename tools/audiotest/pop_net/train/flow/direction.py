# 真人流行翻彈有沒有「每 4 小節固定推進再收回」、旋律停下來時怎麼收:python3 direction.py
# 同一首歌奇數句的平均快慢形狀跟偶數句比(相關);加人造弧當對照,確認量得出來。拍點用落在拍上的音修正過,不含評測曲
import pickle,numpy as np
from scipy.ndimage import gaussian_filter1d as G
D='/mnt/project-files/human_eval/'
bad=set(open(D+'pop_exclude.txt').read().split())|set(open(D+'pop_test.txt').read().split())
P=[s for s in pickle.load(open('/home/user/work/pop.pkl','rb')) if s['name'] not in bad and not s['name'].startswith('src_004')]
S=[]
for s in P:
    b=np.asarray(s['beats'],float).copy();q=np.asarray(s['q']);t=np.asarray(s['t'],float)
    k=q//12;on=q%12==0
    d=[[] for _ in b]
    for a,x in zip(k[on],t[on]):
        if a<len(b) and abs(x-b[a])<.12:d[a].append(x-b[a])
    ds=np.median([x for y in d for x in y]) if any(d) else 0
    for i,y in enumerate(d):
        if y:b[i]+=.7*(np.median(y)-ds)      # 拍點 10ms 又有誤差,往實際彈的音靠
    k0=int(q.min()//12)+4;k0+=(-k0)%4;k1=int(q.max()//12)-8
    if k1-k0<96:continue
    v=-np.log(np.diff(b[k0:k1+1]));m=np.median(v)
    if np.mean(abs(v-m)>.25)>.05:continue
    v=np.clip(v,m-.25,m+.25)
    # 每拍:旋律(C4 以上最高音)最後一次起音之後停多久
    mel=sorted({int(a) for a,p in zip(q,s['p']) if p>=65})
    S.append((s,k0,v,60*np.exp(m),np.array(mel),q,np.asarray(s['p'])))
print(len(P),len(S));bp=np.array([x[3] for x in S])
tot=np.array([np.var(G(v,1.5)) for _,_,v,*_ in S]);slow=np.array([np.var(G(v,12)) for _,_,v,*_ in S]);loc=np.array([np.std(G(v,1.5)-G(v,12))*100 for _,_,v,*_ in S])
print('長起伏(8 小節以上)佔的比例 中位數',round(np.median(slow/tot),2))
for lo,hi in((0,75),(75,90),(90,105),(105,125),(125,300)):
    w=(bp>lo)&(bp<=hi);print(lo,hi,w.sum(),'一句以內的起伏(標準差%) p10/25/50/75/90',np.round(np.percentile(loc[w],[10,25,50,75,90]),2),'整首起伏',np.round(np.percentile(tot[w]**.5*100,[25,50,75]),2))
F=[x for x,d in zip(S,loc) if d>.6];print('F',len(F))
print('=== 檢驗')
bpF=np.array([x[3] for x in F])
def test(add,sel=None):
    r2=[];pp=[]
    for j,(s,k0,v,*_) in enumerate(F):
        if sel is not None and not sel[j]:continue
        x=np.arange(len(v))%16/16.;arc=np.where(x<.6,np.sin(np.pi/2*x/.6)**2,np.cos(np.pi/2*(x-.6)/.4)**2)
        z=G(v+add*arc,1);z=z-G(z,16);n=len(z)//16-1;best=None
        for ph in range(0,16,4):
            X=z[ph:ph+n*16].reshape(n,16);a=X[::2].mean(0)
            if best is None or a.var()>best[0]:best=(a.var(),X,a)
        _,X,a=best;Y=X[1::2].mean(0);a=a-a.mean();Y=Y-Y.mean()
        r2.append(np.corrcoef(a,Y)[0,1]);pp.append((a@Y)/np.sqrt(a@a)/np.sqrt(16))   # 兩半共同的起伏(標準差)
    e=np.array(pp)*100
    return '兩半樂句形狀相關 中位數 %.2f  共同起伏%% p10/25/50/75/90 %s  平均 %.3f±%.3f'%(np.median(r2),np.round(np.percentile(e,[10,25,50,75,90]),2),e.mean(),e.std()/len(e)**.5)
print('真人      ',test(0))
for a in(.01,.02,.04,.066):print('真人+人造弧%.3f'%a,test(a))
print('真人 ≤75 ',test(0,bpF<=75));print('真人 ≤90 ',test(0,bpF<=90));print('真人 >115',test(0,bpF>115))
# 旋律停 ≥3 拍:每首在新句前 4 拍的放慢(減去前後平均),各速度
for lo,hi in((0,85),(85,110),(110,300)):
    A=[]
    for s,k0,v,b,mel,q,p in F:
        if not lo<b<=hi:continue
        z=v-G(v,16);a=[]
        for x,y in zip(mel[:-1],mel[1:]):
            i=round(y/12)-k0
            if (y-x)/12*60/b>1.8 and 8<=i<len(z)-8:a.append(z[i-8:i+8])
        if len(a)>=2:A.append(np.mean(a,0))
    A=np.array(A)*100;d=A[:,4:8].mean(1)-A[:,8:].mean(1)
    print('停≥1.8秒',lo,hi,len(A),np.round(A.mean(0),2),'前4拍−後8拍 p10/25/50/75',np.round(np.percentile(d,[10,25,50,75]),2))
