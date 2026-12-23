"""note-level critic: is this note's loudness (given the score and the neighbouring loudnesses) human or App? window score = mean logit over 4 bars. prints which relation gives it away"""
import json,sys,numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier as H
from sklearn.metrics import roc_auc_score
L=open(sys.argv[1]).read().split();NM=['v','dprev','dprev2','dnext','dtop','dbot','dother','dlastbar','dsamepitch','itv','itvnext','gap','pos','role','nch','rank','pitch','dens','fast','downbeat']
def F(N):
    N=sorted(N);n=len(N);B={}
    for s,p,v,r in N:B.setdefault(s//16,[]).append(v)
    mb={b:np.mean(x) for b,x in B.items()};x=[(s,p,v-mb[s//16],r) for s,p,v,r in N];g={}
    for i,(s,p,v,r) in enumerate(x):g.setdefault(s,[]).append(i)
    role={0:[],1:[],2:[]};R=[2 if r else(1 if p>=60 else 0) for s,p,v,r in x];pr=[-1]*n;nx=[-1]*n;l={0:None,1:None,2:None};lp={};lb={};O=[];W=[]
    for t in sorted(g):
        for r in(0,1,2):
            I=[i for i in g[t] if R[i]==r]
            if I:
                k=max(I,key=lambda i:x[i][1])
                for i in I:pr[i]=l[r] if l[r] is not None else -1
                if l[r] is not None:
                    for i in[j for j in g[x[l[r]][0]] if R[j]==r]:nx[i]=k
                l[r]=k
    nan=np.nan;d=lambda a,b:x[a][2]-x[b][2] if b>=0 else nan
    for i,(s,p,v,r) in enumerate(x):
        c=g[s];ot=[x[j][2] for j in c if R[j]!=R[i]];a=pr[i];b=nx[i];key=(s%16,p);q=lp.get(p)
        O.append([v,d(i,a),d(i,pr[a]) if a>=0 else nan,d(i,b) if b>=0 else nan,v-x[c[-1]][2] if len(c)>1 else nan,v-x[c[0]][2] if len(c)>1 else nan,v-np.mean(ot) if ot else nan,v-lb[key][1] if key in lb and s-lb[key][0]<=64 else nan,v-q[1] if q and s-q[0]<=16 else nan,
          p-x[a][1] if a>=0 else nan,x[b][1]-p if b>=0 else nan,min(s-x[a][0],32) if a>=0 else nan,s%16,R[i],len(c),c.index(i),p,len(B[s//16]),min(x[b][0]-s,32) if b>=0 else nan,s%4==0]);W.append(s//64)
        lp[p]=(s,v);lb[key]=(s,v)
    return np.array(O,float),np.array(W)
def load(a,n):
    X=json.load(open(f'nn/{a}/{n}.json'))['notes'];return[(round(q[0]*16),q[1],round(q[2]),q[3]) for q in X]
D={}
for n in L:
    for a in sys.argv[2:]:
        X=load(a,n);D.setdefault(a,[]).append(F(X))
        if a==sys.argv[2]:M={(s,p):r for s,p,v,r in X};D.setdefault('human',[]).append(F([(s,p,v,M[(s,p)]) for s,p,v,t in json.load(open(f'xml/{n}.json'))['notes'] if (s,p) in M]))
f=np.random.default_rng(0).permutation(len(L))%5
for a in sys.argv[2:]:
    P=[];Y=[];PN=[];YN=[];imp=np.zeros(len(NM));rng=np.random.default_rng(1)
    for k in range(5):
        tr=[i for i in range(len(L)) if f[i]!=k];te=[i for i in range(len(L)) if f[i]==k]
        X=np.concatenate([D[z][i][0] for z in(a,'human') for i in tr]);y=np.concatenate([np.full(len(D[z][i][0]),z==a) for z in(a,'human') for i in tr])
        m=H(max_iter=200,max_depth=6,learning_rate=.06,min_samples_leaf=60,l2_regularization=5,random_state=0).fit(X,y)
        XT=np.concatenate([D[z][i][0] for z in(a,'human') for i in te]);yt=np.concatenate([np.full(len(D[z][i][0]),z==a) for z in(a,'human') for i in te]);s=m.decision_function(XT);PN+=list(s);YN+=list(yt);b0=roc_auc_score(yt,s);o=0
        for z in(a,'human'):
            for i in te:
                w=D[z][i][1];q=s[o:o+len(w)];o+=len(w)
                for u in np.unique(w):
                    if (w==u).sum()>15:P.append(q[w==u].mean());Y.append(z==a)
        for j in range(len(NM)):
            Z=XT.copy();Z[:,j]=rng.permutation(Z[:,j]);imp[j]+=(b0-roc_auc_score(yt,m.decision_function(Z)))/5
    print(a,'note AUC %.3f  4-bar AUC %.3f '%(roc_auc_score(YN,PN),roc_auc_score(Y,P)),' '.join('%s %.3f'%(NM[j],imp[j]) for j in np.argsort(-imp)[:8]))
