import json,sys,os,numpy as np
from collections import defaultdict
# bk.py list label k... : shrink bar-mean deviations by k ; k='h' = human raw amplitude per song
a=sys.argv[2]
for k in sys.argv[3:]:
    o=f'nn/{a}k{k}';os.makedirs(o,exist_ok=True);R=[]
    for n in open(sys.argv[1]).read().split():
        d=json.load(open(f'nn/{a}/{n}.json'));B=defaultdict(list)
        for x in d['notes']:B[round(x[0]*16)//16].append(x[2])
        b=np.array(sorted(B));m=np.array([np.mean(B[i]) for i in b]);M=np.mean([x[2] for x in d['notes']]);R.append(m.std());c=b+.5
        for x in d['notes']:x[2]+=(float(k)-1)*(np.interp(x[0],c,m)-M)
        json.dump(d,open(f'{o}/{n}.json','w'))
    print(k,'bar sd before',np.mean(R).round(1))
