import json,sys,numpy as np
L=open(sys.argv[1]).read().split();O={}
for n in L:
    H={(s,p):v for s,p,v,t in json.load(open(f'xml/{n}.json'))['notes']}
    for a in sys.argv[2:]:
        S=json.load(open(f'nn/{a}/{n}.json'))['notes']
        for w in((a,'human') if a==sys.argv[2] else(a,)):
            g={}
            for t,p,v,m,_ in S:
                k=(round(t*16),p)
                if k in H:g.setdefault(k[0],[]).append((v if w==a else H[k],m))
            for c in g.values():
                m=[v for v,x in c if x];o=[v for v,x in c if not x]
                if m and o:O.setdefault(w,[]).append(max(o)-max(m))
for a,x in O.items():x=np.array(x);print('%-7s'%a,len(x),'acc>=mel %.3f  >2 %.3f >4 %.3f >8 %.3f >12 %.3f'%tuple((x>k).mean() for k in(-.5,2,4,8,12)),'pct',np.percentile(x,[50,90,95,99]).round(1))
