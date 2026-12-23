from base import *
import json,warnings;warnings.filterwarnings('ignore')
L=open('../app/vs.txt').read().split();ix={r['name'].replace('/','_'):i for i,r in enumerate(R)};print(list(ix)[:3],L[:3],sum(n in ix for n in L))
L2=[n for n in L if n in ix]
U=pickle.load(open('r3/u_N64_1.pkl','rb'))
Z=[D[ix[n]]['mu']+D[ix[n]]['sd']*U[ix[n]] for n in L2]
# note match: App xml vs val.pkl
for n in L2[:5]:
    a=json.load(open(f'../app/nn/b3/{n}.json'))['notes'];h=json.load(open(f'../app/xml/{n}.json'))['notes'];r=R[ix[n]];print(n,len(a),len(h),len(r['q']),[(round(x[0]*48),x[1]) for x in a[:3]],h[:3],r['q'][:3],r['p'][:3],r['v'][:3])
RR=[R[ix[n]] for n in L2];FH=[mk(r,r['v'].astype(float)) for r in RR]
for s in(7,8):print('model-only fixed',s,strict([mk(r,np.clip(np.round(64+s*z),1,127)) for r,z in zip(RR,Z)],FH))
# App's velocities on the same note set
def app(lbl):
    o=[]
    for n,r in zip(L2,RR):
        M={(round(x[0]*48),x[1]):x[2] for x in json.load(open(f'../app/nn/{lbl}/{n}.json'))['notes']};q0=min(k[0] for k in M);o.append((M,r))
    return o
A=app('b3')
for M,r in A[:4]:
    best=max(range(-96,97,1),key=lambda d:sum((int(q)+d,int(p)) in M for q,p in zip(r['q'][:200],r['p'][:200])));print('offset',best,np.mean([(int(q)+best,int(p)) in M for q,p in zip(r['q'],r['p'])]))
