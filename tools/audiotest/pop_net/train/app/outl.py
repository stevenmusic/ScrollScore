"""notes that stick out: note minus median of same-role neighbours within +-1 bar"""
import json,sys,numpy as np
L=open(sys.argv[1]).read().split();O={}
for n in L:
    H={(s,p):v for s,p,v,t in json.load(open(f'xml/{n}.json'))['notes']};S0=json.load(open(f'nn/{sys.argv[2]}/{n}.json'))['notes']
    K=[(round(x[0]*16),x[1],x[3]) for x in S0 if (round(x[0]*16),x[1]) in H]
    for a in ['human',*sys.argv[2:]]:
        V=H if a=='human' else {(round(x[0]*16),x[1]):x[2] for x in json.load(open(f'nn/{a}/{n}.json'))['notes']}
        for ro in(0,1,2):
            k=[x for x in K if (0 if x[2] else 1 if x[1]>=60 else 2)==ro];q=np.array([x[0] for x in k]);v=np.array([V[x[:2]] for x in k],float)
            for i in range(len(k)):
                j=(abs(q-q[i])<=16);j[i]=False
                if j.sum()>=4:O.setdefault((a,ro),[]).append(v[i]-np.median(v[j]))
for ro,nm in enumerate(('melody','right-inner','left')):
    print(nm)
    for a in ['human',*sys.argv[2:]]:x=np.array(O[(a,ro)]);print('  %-6s'%a,'%% >8 %.2f >12 %.2f >16 %.2f >20 %.2f  < -12 %.2f'%tuple([(x>t).mean()*100 for t in(8,12,16,20)]+[(x<-12).mean()*100]))
