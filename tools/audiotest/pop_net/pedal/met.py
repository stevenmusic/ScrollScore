import numpy as np
def fe(r,rel):
    """照放踏板的格子算每個音的結束格(含);rel: bool[n]"""
    n=r['n'];nx=np.full(n+1,n-1);
    for t in range(n-1,-1,-1):nx[t]=t if rel[t] else nx[t+1]
    return nx[np.minimum(r['q']+1,n)]
def score(r,rel,tol=0):
    y=r['y']>0;w=r['w']>0;a=rel&w;b=y&w
    tp=(a&b).sum();P=tp/max(1,a.sum());R=tp/max(1,b.sum());k=~r['cut']
    h=np.maximum(1,r['ke']-r['q'])[k];m=np.maximum(1,fe(r,rel)-r['q'])[k]
    lh,lm=np.log2(h),np.log2(m)
    return [2*P*R/max(1e-9,P+R),P,R,a.sum()/max(1,b.sum()),np.corrcoef(lh,lm)[0,1] if lm.std()>0 else 0,np.mean(np.abs(lh-lm)),np.mean(np.abs(h-m)<=1),np.mean(lm-lh)]
H='F1 準 抓到 次數比 長度相關 |log2差| 一格內 偏長'
def rep(tag,V):print('%-16s'%tag,' '.join('%s %.3f'%(h,x) for h,x in zip(H.split(),np.mean(V,0))))
