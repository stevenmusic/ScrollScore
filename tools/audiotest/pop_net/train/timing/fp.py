# transposition-invariant fingerprints; near-duplicate pairs between folds
import pickle,numpy as np
from collections import defaultdict
S=pickle.load(open('/home/user/work/pop.pkl','rb'))
def grams(s,n=6):
    q,p=s['q'],s['p'];u,i=np.unique(q,return_index=True);top=np.maximum.reduceat(p,i).astype(int);k=top>=60;u,top=u[k],top[k]
    d=np.diff(top);k=np.r_[True,d!=0];top=top[k];d=np.diff(top)          # melody intervals, repeats removed
    return {tuple(d[j:j+n+2]) for j in range(len(d)-n-1)}
G=[grams(s) for s in S];df=defaultdict(int)
inv=defaultdict(list)
for i,g in enumerate(G):
    for x in g:inv[x].append(i)
C=defaultdict(int)
for x,l in inv.items():
    if 1<len(l)<=8:
        for a in range(len(l)):
            for b in range(a+1,len(l)):C[l[a],l[b]]+=1
sc=np.array([(c/min(len(G[a]),len(G[b])),a,b,c) for (a,b),c in C.items()]);sc=sc[np.argsort(-sc[:,0])]
print('pairs share>',[(th,int((sc[:,0]>th).sum())) for th in(.02,.03,.05,.08,.1,.2,.5)])
for r in sc[::max(1,int((sc[:,0]>.03).sum()//25))][:26]:print(round(r[0],3),int(r[3]),S[int(r[1])]['name'],S[int(r[2])]['name'],'folds',S[int(r[1])]['fold'],S[int(r[2])]['fold'])
pickle.dump(sc,open('fp.pkl','wb'))
