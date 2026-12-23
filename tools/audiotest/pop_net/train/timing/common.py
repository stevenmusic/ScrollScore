import pickle,numpy as np
F=.032;W='/home/user/work/timing/'
def songs():
    S=pickle.load(open('/home/user/work/pop.pkl','rb'))
    sc=pickle.load(open(W+'fp.pkl','rb'));N=len(S);drop=set()
    for r,a,b,c in sc:
        a,b=int(a),int(b)
        if not(r>.05 and c>=8):continue
        fa,fb=S[a]['fold'],S[b]['fold']
        cl=lambda f:0 if f==0 else 1 if f==1 else 2     # keep the test copy, then the val copy, drop the later one inside train
        if cl(fa)==cl(fb):
            if r>.5:drop.add(max(a,b))
        else:drop.add(a if cl(fa)>cl(fb) else b)
    for i,s in enumerate(S):
        t=s['t'];z=np.exp(2j*np.pi*t/F).mean();o=np.angle(z)/(2*np.pi)*F;s['k']=np.round((t-o)/F).astype(int);s['i']=i
        s['split']='drop' if i in drop else 'test' if s['fold']==0 else 'val' if s['fold']==1 else 'train'
    return S
def hand_split(p):
    """p ascending pitches of one group -> array 0 lower hand / 1 upper hand. Same rule as documented in RUNTIME.md"""
    n=len(p)
    if n>1:
        g=np.diff(p);j=int(np.argmax(g))
        if p[-1]-p[0]>12 and g[j]>=5:
            return (np.arange(n)>j).astype(int)
        if p[-1]-p[0]>14:                      # wide but no clear gap: split at middle C region
            return (p>=60).astype(int) if p[0]<60<=p[-1] else (np.arange(n)>j).astype(int)
    return np.full(n,int(np.mean(p)>=60))
def is_roll(p,k):
    """k frames of ascending pitches"""
    n=len(p)
    if n<3:return False
    d=np.diff(k);s=k[-1]-k[0]
    return (np.all(d>=0) and s>=2 and len(np.unique(k))>=3) or (np.ptp(k)>=3 and np.mean(d>=0)>=.75 and s>=3)
