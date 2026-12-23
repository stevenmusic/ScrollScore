import json,sys,numpy as np
L=open('vs.txt').read().split()
for a in sys.argv[1:]:
    O={}
    for n in L:
        S=json.load(open(f'nn/{a if a!="human" else "s6"}/{n}.json'))['notes']
        if a=='human':
            k={(round(x[0]*16),x[1]):x[3] for x in S};S=[[s/16,p,v,k[(s,p)]] for s,p,v,t in json.load(open(f'xml/{n}.json'))['notes'] if (s,p) in k]
        g={}
        for x in S:g.setdefault(round(x[0]*16),[]).append(x)
        for c in g.values():
            c.sort(key=lambda x:x[1]);lh=[x[2] for x in c if x[1]<60];rh=[x[2] for x in c if x[1]>=60 and not x[3]];ac=[x[2] for x in c if not x[3]]
            for k,z in(('lh2',lh if len(lh)==2 else []),('lh3+',lh if len(lh)>2 else []),('rhinner2+',rh if len(rh)>1 else [])):
                if z:O.setdefault(k,[]).append(np.std(z)) 
            if len(lh)==2:O.setdefault('lh2 lo-hi',[]).append(lh[0]-lh[1])
            if len(lh)>2:O.setdefault('lh3 lo-mean',[]).append(lh[0]-np.mean(lh[1:]))
            if lh and rh:O.setdefault('rhin-lh',[]).append(np.mean(rh)-np.mean(lh))
            m=[x[2] for x in c if x[3]]
            if m and rh:O.setdefault('mel-rhin',[]).append(max(m)-np.mean(rh))
            if m and lh:O.setdefault('mel-lh',[]).append(max(m)-np.mean(lh))
    print(a,{k:(round(float(np.mean(v)),2),round(float(np.std(v)),2)) for k,v in O.items()})
