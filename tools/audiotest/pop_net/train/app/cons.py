"""does the same figure come back played the same way? within-bar deviation from a common reference is not available for the app, so: (1) same-bar pairs: sd of the difference of within-bar centred loudness, (2) correlation"""
import json,sys,numpy as np
L=open(sys.argv[1]).read().split();O={}
for n in L:
    H=[[s,p,v] for s,p,v,t in json.load(open(f'xml/{n}.json'))['notes']];S={'human':H}
    for a in sys.argv[2:]:S[a]=[[round(x[0]*16),x[1],x[2]] for x in json.load(open(f'nn/{a}/{n}.json'))['notes']]
    keys=set.intersection(*[{(s,p) for s,p,_ in v} for v in S.values()])
    for a,N in S.items():
        B={}
        for s,p,v in N:
            if (s,p) in keys:B.setdefault(s//16,[]).append((s%16,p,v))
        G={}
        for b in sorted(B):
            x=sorted(B[b])
            if len(x)>=6:v=np.array([q[2] for q in x],float);G.setdefault(tuple(q[:2] for q in x),[]).append(v-v.mean())
        for g in G.values():
            for i in range(len(g)-1):O.setdefault(a,[]).append((g[i],g[i+1]))
for a,g in O.items():
    x=np.concatenate([q[0] for q in g]);y=np.concatenate([q[1] for q in g]);print('%-8s pairs %d  corr %.3f  diff sd %.2f  within sd %.2f'%(a,len(g),np.corrcoef(x,y)[0,1],(x-y).std(),x.std()))
