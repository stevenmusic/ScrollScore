"""bars moved to the human's bar loudness, then the transcriber's loudness scale (quantiles of the same song's raw human velocities): nn/<a>b"""
import json,sys,os,numpy as np;from collections import defaultdict
from scipy.stats import rankdata
for a in sys.argv[2:]:
    os.makedirs(f'nn/{a}b',exist_ok=True)
    for n in open(sys.argv[1]).read().split():
        d=json.load(open(f'nn/{a}/{n}.json'));H={(s,p):v for s,p,v,_ in json.load(open(f'xml/{n}.json'))['notes']};c=defaultdict(list);N=[x for x in d['notes'] if (round(x[0]*16),x[1]) in H]
        for x in N:s=round(x[0]*16);c[s//16].append((x[2],H[s,x[1]]))
        D={b:np.mean([h-v for v,h in z]) for b,z in c.items()}
        v=np.array([x[2]+D[round(x[0]*16)//16] for x in N]);h=np.sort([H[round(x[0]*16),x[1]] for x in N]);q=np.quantile(h,(rankdata(v)-.5)/len(v))
        d['notes']=[x[:2]+[float(y)]+x[3:] for x,y in zip(N,q)];json.dump(d,open(f'nn/{a}b/{n}.json','w'))
