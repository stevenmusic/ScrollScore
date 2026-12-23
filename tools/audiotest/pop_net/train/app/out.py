import json,numpy as np,pickle,sys
L=open('xab.txt').read().split();H=pickle.load(open('../vel/r17/hvx2.pkl','rb'));R={r['name']:r for r in pickle.load(open('../vel/r16/valx.pkl','rb'))}
def st(S):
    o=[];
    for b,v,p in S:
        u,i=np.unique(b,return_inverse=True);m=np.bincount(i,v)/np.bincount(i);d=v-m[i];o.append([(d>15).mean()*100,(d>20).mean()*100,(d<-20).mean()*100,d.std(),((d>15)&(p<60)).sum()/max(1,(p<60).sum())*100,np.abs(np.diff(m)).mean(),np.mean(np.abs(np.diff(m))>10)*100])
    return np.round(np.mean(o,0),2)
print('>15% >20% <-20% sd low>15% barstep barstep>10%')
for a in('B1','B2','D1','D2'):
    S=[]
    for n in L:
        N=json.load(open(f'nn/{a}/{n}.json'))['notes'];S.append((np.array([int(round(q[0]*16))//16 for q in N]),np.array([q[2] for q in N],float),np.array([q[1] for q in N])))
    print(a,st(S))
print('human',st([(np.array(R[n]['q'])//48,np.array(H[n],float),np.array(R[n]['p'])) for n in L]))
