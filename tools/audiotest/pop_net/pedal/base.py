import pickle,json,os,numpy as np
from met import *
D=[r for r in pickle.load(open('/root/work/pd/d.pkl','rb')) if r['fold']==1]
A=[];B=[];C=[];E=[];G=[]
for r in D:
    f=f"/root/work/ad/{r['name']}.json"
    if not os.path.exists(f):continue
    J=json.load(open(f))
    if J['p']>=.5:continue
    N=np.array(J['N']);o=np.unique(N[:,6]);x=np.array([N[N[:,6]==k,0].min() for k in o])
    rel=np.zeros(r['n'],bool)
    for a,b in J['auto']:
        k=int(round(np.interp(b+.02,x,o)));  # 範圍結尾 = 換踩
        if 0<k<r['n']:rel[k]=1
    A.append(score(r,rel));G.append(np.mean([n[5] for n in J['N']]))
    b=np.zeros(r['n'],bool);b[::16]=1;B.append(score(r,b))
    c=np.zeros(r['n'],bool);c[[k for k in r['ch'] if 0<k<r['n']]]=1;C.append(score(r,c));E.append(r['name'])
print(len(A));rep('網頁現在',A);rep('每小節',B);rep('和弦標記',C)
json.dump(E,open('/root/work/pd/val.json','w'))
