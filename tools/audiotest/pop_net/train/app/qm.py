"""write App dumps with each song's velocities quantile-mapped onto the raw human velocities of the same song (what the transcriber's loudness scale would have shown): nn/<a>q"""
import json,sys,os,numpy as np
from scipy.stats import rankdata
lst=sys.argv[1]
for a in sys.argv[2:]:
    os.makedirs(f'nn/{a}q',exist_ok=True)
    for n in open(lst).read().split():
        d=json.load(open(f'nn/{a}/{n}.json'));h=np.sort([x[2] for x in json.load(open(f'xml/{n}.json'))['notes']]);v=np.array([x[2] for x in d['notes']]);r=(rankdata(v)-.5)/len(v)
        for x,y in zip(d['notes'],np.quantile(h,r)):x[2]=float(y)
        json.dump(d,open(f'nn/{a}q/{n}.json','w'))
