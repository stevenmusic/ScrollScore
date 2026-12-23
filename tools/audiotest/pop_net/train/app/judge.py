"""learned critic: can a classifier tell the App's within-bar loudness from the human's (4-bar windows, folds by song)? AUC .5 = cannot. bar means removed (dynamic range is the user's choice)"""
import json,sys,numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier as H
from sklearn.metrics import roc_auc_score
L=open(sys.argv[1]).read().split();rng=np.random.default_rng(0)
def feats(N,cons):
    B={}
    for s,p,v,m in N:B.setdefault(s//16,[]).append((s%16,p,v,m))
    for b in B:
        mv=np.mean([x[2] for x in B[b]]);B[b]=[(s+16*b,p,v-mv,m) for s,p,v,m in sorted(B[b])]
    ks=sorted(B);F=[]
    for i in range(0,len(ks)-3,2):
        w=[x for k in ks[i:i+4] for x in B[k]]
        if len(w)<24:continue
        v=np.array([x[2] for x in w]);g={}
        for x in w:g.setdefault(x[0],[]).append(x)
        mel=[max(q[2] for q in g[t] if q[3]) for t in sorted(g) if any(q[3] for q in g[t])];lo=[np.mean([q[2] for q in g[t] if not q[3]]) for t in sorted(g) if any(not q[3] for q in g[t])]
        f=[v.std(),np.abs(v).max(),*np.percentile(v,[5,25,75,95])]
        for z in(mel,lo):
            z=np.array(z,float);d=np.diff(z) if len(z)>3 else np.array([np.nan]*3);f+=[z.std() if len(z)>3 else np.nan,np.nanstd(d),np.nanpercentile(np.abs(d),50) if len(z)>3 else np.nan,np.nanpercentile(np.abs(d),90) if len(z)>3 else np.nan,(d[1:]*d[:-1]).mean() if len(z)>4 else np.nan]
        f.append((np.mean(mel) if mel else np.nan)-(np.mean(lo) if lo else np.nan))
        sp=[max(q[2] for q in c)-min(q[2] for q in c) for c in g.values() if len(c)>1];mid=[np.std([q[2] for q in sorted(c,key=lambda q:q[1])[:-1]]) for c in g.values() if len(c)>2];top=[sorted(c,key=lambda q:q[1])[-1][2]-np.mean([q[2] for q in c]) for c in g.values() if len(c)>1]
        for z in(sp,mid,top):f+=[np.mean(z) if z else np.nan,np.std(z) if z else np.nan]
        for r in(0,4,8,12):
            z=[x[2] for x in w if x[0]%16==r];f.append(np.mean(z) if z else np.nan)
        z=[x[2] for x in w if x[0]%4];f.append(np.mean(z) if z else np.nan)
        F.append(f+cons)
    return F
D={}
for si,n in enumerate(L):
    S={}
    for a in sys.argv[2:]:S[a]=json.load(open(f'nn/{a}/{n}.json'))['notes']
    M={(round(x[0]*16),x[1]):x[3] for x in S[sys.argv[2]]}
    S={a:[(round(x[0]*16),x[1],round(x[2]),x[3]) for x in N] for a,N in S.items()};S['human']=[(s,p,v,M[(s,p)]) for s,p,v,t in json.load(open(f'xml/{n}.json'))['notes'] if (s,p) in M]
    for a,N in S.items():D.setdefault(a,[]).append(np.array(feats(N,[]),float))
f=rng.permutation(len(L))%6
for a in sys.argv[2:]:
    A=[]
    for seed in range(3):
        f=np.random.default_rng(seed).permutation(len(L))%6;P=[];Y=[]
        for k in range(6):
            tr=[i for i in range(len(L)) if f[i]!=k and len(D[a][i]) and len(D['human'][i])];te=[i for i in range(len(L)) if f[i]==k and len(D[a][i]) and len(D['human'][i])]
            X=np.concatenate([D[a][i] for i in tr]+[D['human'][i] for i in tr]);y=np.r_[np.ones(sum(len(D[a][i]) for i in tr)),np.zeros(sum(len(D['human'][i]) for i in tr))]
            m=H(max_iter=120,max_depth=4,learning_rate=.06,l2_regularization=5,random_state=0).fit(X,y)
            for i in te:
                for q,l in((a,1),('human',0)):P+=list(m.predict_proba(D[q][i])[:,1]);Y+=[l]*len(D[q][i])
        A.append(roc_auc_score(Y,P))
    print('%-8s AUC %.3f'%(a,np.mean(A)))
nm=['std','max','p5','p25','p75','p95','mel_sd','mel_dsd','mel_d50','mel_d90','mel_osc','lo_sd','lo_dsd','lo_d50','lo_d90','lo_osc','mel-lo','spread','spread_sd','mid_sd','mid_sd_sd','top','top_sd','b0','b4','b8','b12','off']
h=np.concatenate([x for x in D['human'] if len(x)])
a=sys.argv[-1];x=np.concatenate([q for q in D[a] if len(q)])
R=[]
for i,k in enumerate(nm):
    u,v=h[:,i],x[:,i];u=u[~np.isnan(u)];v=v[~np.isnan(v)];auc=roc_auc_score(np.r_[np.zeros(len(u)),np.ones(len(v))],np.r_[u,v]);R.append((abs(auc-.5),k,auc,np.median(u),np.median(v),u.std(),v.std()))
for r in sorted(R)[::-1][:16]:print('%-9s auc %.2f med human %.2f app %.2f  sd %.2f %.2f'%r[1:])
