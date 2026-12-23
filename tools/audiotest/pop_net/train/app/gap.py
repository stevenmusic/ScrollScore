import json,pickle,numpy as np,sys
HV=pickle.load(open('/home/user/work/vel/r13/hv.pkl','rb'));R=pickle.load(open('/home/user/work/vel/r9/val.pkl','rb'));L=[l.strip() for l in open('vs.txt')]
H=[]
for r in R:
    if r['name'] in L:v=HV[r['name']];p=np.asarray(r['p']);H.append(v[p>=60].mean()-v[p<60].mean())
q=lambda x:np.percentile(x,[3,10,25,50,75,90,97]).round(1);print('human',q(H))
for a in sys.argv[1:]:
    G=[]
    for n in L:N=np.array(json.load(open(f'nn/{a}/{n}.json'))['notes']);G.append(N[N[:,1]>=60,2].mean()-N[N[:,1]<60,2].mean())
    print(a,q(G))
