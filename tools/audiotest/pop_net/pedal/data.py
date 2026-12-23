import pickle,numpy as np
from lab import lab
PC={'C':0,'C#':1,'D':2,'D#':3,'E':4,'F':5,'F#':6,'G':7,'G#':8,'A':9,'A#':10,'B':11}
ex=set(open('/mnt/project-files/human_eval/pop_exclude.txt').read().split())
T={l.split('\t')[0]:l.strip().split('\t')[1:] for l in open('/mnt/project-files/human_eval/song_timing.tsv') if not l.startswith('#')}
NF=65
def feats(q,p,n,sec,ch=None):
    """q 十六分格, p 音高 → [n,NF];0:12 左手音名 12:24 右手音名 24:36 最低音音名 36:52 小節位置 52.. 純量"""
    X=np.zeros((n,NF),np.float32);lo=np.full(n,999);hi=np.zeros(n);c1=np.zeros(n);c2=np.zeros(n)
    for a,m in zip(q,p):
        X[a,(0 if m<60 else 12)+m%12]=1;lo[a]=min(lo[a],m);hi[a]=max(hi[a],m)
        if m<60:c2[a]+=1
        else:c1[a]+=1
    k=np.where(lo<999)[0];X[k,24+lo[k]%12]=1
    X[np.arange(n),36+np.arange(n)%16]=1
    X[:,52]=np.where(lo<999,(lo-50)/20,0);X[:,53]=np.where(hi>0,(hi-70)/15,0);X[:,54]=c1/3;X[:,55]=c2/3;X[:,56]=lo<999
    # 比最近一小節最低音更低 / 相差;跟還在響的音打架的程度
    last=np.zeros(12)-99
    for t in range(n):
        w=lo[max(0,t-8):t];w=w[w<999]
        if lo[t]<999 and len(w):X[t,57]=np.clip((lo[t]-w.min())/12,-2,2);X[t,58]=lo[t]<=w.min()
        on=np.where(X[t,:12]+X[t,12:24]>0)[0]
        if len(on):
            age=t-last;cl=0
            for o in on:
                for d in(1,11):
                    if age[(o+d)%12]<=16:cl+=1
            X[t,59]=cl/3;X[t,60]=np.mean(age[on]>16)
            last[on]=t
    X[:,61]=np.log(sec/.15);X[:,62]=np.convolve(c1+c2,np.ones(16)/16,'same')/1.5
    if ch is not None:
        X[:,63]=1
        for b in ch:
            if 0<=b<n:X[b,64]=1
    return X
def prep(s):
    sl,n,q,ke,cut,snd,end,d=lab(s);p=s['p'].astype(int);sec=np.median(np.diff(sl))
    c=[];pr=None
    for b,x in s['ch']:
        if x!=pr:c.append(int(round(b*4)))
        pr=x
    f=end/np.maximum(snd,1);w=(snd>=2)
    y=((f>=.5)&(end>=2)).astype(np.float32)
    # 部分收掉(0.2~0.5)看不清楚,權重降低
    ww=np.where(w,1.,.0);ww=np.where(w&(f>=.2)&(f<.5),.3,ww)
    return dict(name=s['name'],X=feats(q,p,n,sec,c),y=y,w=ww.astype(np.float32),d=d.astype(np.float32),sec=sec,q=q,p=p,ke=ke,cut=cut,n=n,snd=snd,ch=c)
if __name__=='__main__':
    from multiprocessing import Pool
    S=[s for s in pickle.load(open('/root/work/pop.pkl','rb')) if s['fold']>0 and s['name'] not in ex and s['name'][:7]!='src_004']
    S+=[]
    with Pool(4) as P:R=P.map(prep,S,chunksize=8)
    for r,s in zip(R,S):r['fold']=s['fold'];r['hum']=T[s['name']][2]=='真人速度'
    pickle.dump(R,open('/root/work/pd/d.pkl','wb'));print(len(R),sum(r['fold']==1 for r in R),sum(r['n'] for r in R),np.mean([r['y'].mean()*16 for r in R]))
