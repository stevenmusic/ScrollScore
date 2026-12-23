# 網頁(?nn=1)實際算出來的踏板 vs 真人;python app.py <dump目錄>
import pickle,json,os,sys,numpy as np
from met import *
VN=set(json.load(open('/root/work/pd/val.json')));K='val' if len(sys.argv)<3 else sys.argv[2]
D=[r for r in pickle.load(open('/root/work/pd/d.pkl' if K=='val' else K,'rb')) if K!='val' or r['name'] in VN];A=[];L=[];HL=[]
for r in D:
    f=f"{sys.argv[1]}/{r['name']}.json"
    if not os.path.exists(f):continue
    J=json.load(open(f));N=np.array(J['N'],float);o=np.unique(N[:,6]);x=np.array([N[N[:,6]==k,0].min() for k in o]);rel=np.zeros(r['n'],bool)
    for a,b in J['auto']:
        k=int(round(np.interp(b+.002,x,o)))
        if 0<k<r['n']:rel[k]=1
    A.append(score(r,rel));e=np.where(rel)[0];L+=list(np.diff(e));HL+=list(np.diff(np.where(r['y']>0)[0]))
print(len(A));rep(sys.argv[1][-12:],A);print('踩多久(格) 10/50/90/99%  App',np.percentile(L,[10,50,90,99]),'真人',np.percentile(HL,[10,50,90,99]))
