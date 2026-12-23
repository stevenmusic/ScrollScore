import json,sys,numpy as np
L=open('vs.txt').read().split()
print('%-9s %8s %8s %8s %8s %8s %8s %8s %8s'%('set','out>18/k','out>25/k','LHpop/k','accTop/k','barjump>12','max pdt','v>115/k','v<20/k'))
H={}
for lab in sys.argv[1:]:
    a=np.zeros(8);N=0;W=[]
    for n in L:
        if lab=='human':
            d=json.load(open(f'xml/{n}.json'));k={(round(x[0]*16),x[1]):x for x in json.load(open(f'nn/old/{n}.json'))['notes']};nt=[[s/16,p,v,k[(s,p)][3],0] for s,p,v,t in d['notes'] if (s,p) in k]
        else: nt=json.load(open(f'nn/{lab}/{n}.json'))['notes']
        g={}
        for x in nt:g.setdefault(round(x[0]*16),[]).append(x)
        N+=len(nt);ts=sorted(g);mel=[];lh=[]
        for t in ts:
            r=[x for x in g[t] if x[3]];o=[x for x in g[t] if not x[3]];lo=[x for x in g[t] if x[1]<60 and not x[3]]
            if r:mel.append((t,max(x[2] for x in r)))
            if len(lo)>=2:lh.append((t,np.mean([x[2] for x in lo])))
            if r and o:
                a[3]+=max(x[2] for x in o)>max(x[2] for x in r)
        for s,c in((mel,(0,1)),(lh,(2,))):
            for p,q,z in zip(s,s[1:],s[2:]):
                if z[0]-p[0]<=16:
                    e=q[1]-max(p[1],z[1])
                    if c==(2,):a[2]+=e>10
                    else:a[0]+=e>18;a[1]+=e>25
        b={};[b.setdefault(int(x[0]),[]).append(x[2]) for x in nt];m=[np.mean(b[k]) for k in sorted(b)];a[4]+=(abs(np.diff(m))>12).mean();a[5]=max(a[5],max(abs(x[4])*1000 for x in nt));a[6]+=sum(x[2]>115 for x in nt);a[7]+=sum(x[2]<20 for x in nt)
    k=1000/N;print('%-9s'%lab,*['%8.2f'%v for v in(a[0]*k,a[1]*k,a[2]*k,a[3]*k,a[4]/len(L)*100,a[5],a[6]*k,a[7]*k)])
