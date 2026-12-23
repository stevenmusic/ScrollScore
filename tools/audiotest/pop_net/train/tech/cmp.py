import json,sys,numpy as np,collections
W='/home/user/work/app/nn/';N=open('/home/user/work/v76.txt').read().split()
L=lambda v,n:json.load(open(W+v+f'/{n}.json'))['notes']
c5=lambda x:[a[:5] for a in x]
for p in sys.argv[2:]:
    a,b=p.split(',');print(a,b,'same',sum(c5(L(a,n))==c5(L(b,n)) for n in N))
v=sys.argv[1];D=collections.defaultdict(list);tot=0;songs=collections.Counter()
for n in N:
    A,B=L('n0',n),L(v,n);tot+=len(A);S=set()
    for a,b in zip(A,B):
        if b[5]: D[b[5]].append(b[2]-a[2]);S.add(b[5])
    songs.update(S)
for k,d in D.items():
    d=np.abs(d);print(k,'songs',songs[k],'notes%',round(100*len(d)/tot,1),'|d| p50/90/99',np.percentile(d,[50,90,99]).round(1))
