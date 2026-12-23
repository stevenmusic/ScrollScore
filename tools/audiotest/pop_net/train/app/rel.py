import json,sys,numpy as np
L=open('vs.txt').read().split()
def Q(N):
    g={};O={'n2':[],'n3':[],'n4':[],'mid3':[],'lh2':[],'rh2':[],'cross2':[]}
    for s,p,v in N:g.setdefault(s,[]).append((p,v))
    for c in g.values():
        c=sorted(c);v=[x[1] for x in c];d=v[-1]-v[0]
        if 1<len(c)<5:O['n%d'%len(c)].append(d)
        if len(c)==3:O['mid3'].append(v[1]-v[0])
        if len(c)==2:O['lh2' if c[1][0]<60 else 'rh2' if c[0][0]>=60 else 'cross2'].append(d)
    return O
def show(n,A):print('%-6s'%n,' '.join('%s %.1f/%.1f/%.1f'%(k,*np.percentile(sum((a[k] for a in A),[]),[10,50,90])) for k in A[0]))
f=lambda a,n:[(round(q[0]*16),q[1],q[2]) for q in json.load(open(f'nn/{a}/{n}.json'))['notes']]
show('human',[Q([q[:3] for q in json.load(open(f'xml/{n}.json'))['notes'] if tuple(q[:2]) in {x[:2] for x in f('t0',n)}]) for n in L])
for a in sys.argv[1:]:show(a,[Q(f(a,n)) for n in L])
