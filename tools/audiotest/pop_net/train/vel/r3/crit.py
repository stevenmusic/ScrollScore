"""critic on model output only: human vs each variant, validation songs, folds by song (features of app/judge.py), plus spread table. usage: crit.py u_files..."""
import sys;sys.path[:0]=['/home/user/work/vel','/home/user/work/vel/r2','/home/user/work/vel/r3']
import numpy as np,pickle
from common import *;from eval_gen import report,tov
src=open('/home/user/work/app/judge.py').read();a=src.index('def feats');exec(src[a:src.index('D={}\nfor si')])
from sklearn.ensemble import HistGradientBoostingClassifier as HG
from sklearn.metrics import roc_auc_score as AU
def split_feats(r,v):
    top,_=topbot(r);return np.array(feats([(int(round(q/3)),int(p),float(round(x)),bool(t and p>=60)) for q,p,x,t in zip(r['q'],r['p'],v,top)],[]),float)
def auc(FA,FH,imp=False):
    A=[]
    for seed in range(4):
        f=np.random.default_rng(seed).permutation(len(FA))%6;P=[];Y=[]
        for k in range(6):
            tr=[i for i in range(len(f)) if f[i]!=k and len(FA[i])];te=[i for i in range(len(f)) if f[i]==k and len(FA[i])]
            X=np.concatenate([FA[i] for i in tr]+[FH[i] for i in tr]);y=np.r_[np.ones(sum(len(FA[i]) for i in tr)),np.zeros(sum(len(FH[i]) for i in tr))]
            m=HG(max_iter=120,max_depth=4,learning_rate=.06,l2_regularization=5,random_state=0).fit(X,y)
            for i in te:
                for q,l in((FA[i],1),(FH[i],0)):P+=list(m.predict_proba(q)[:,1]);Y+=[l]*len(q)
        A.append(AU(Y,P))
    return np.mean(A)
if __name__=='__main__':
    hum={l.split('\t')[0] for l in open('/mnt/project-files/human_eval/song_timing.tsv') if l.rstrip().endswith('真人速度')};ex={l.split()[0] for l in open('/mnt/project-files/human_eval/pop_exclude.txt') if l.strip() and l[0]!='#'}
    R=[r for r in pickle.load(open('val.pkl','rb')) if r['kind']=='base' and r['name'] in hum and r['name'] not in ex];D=pickle.load(open('r3/dec32.pkl','rb'))['val'];assert [r['name'] for r in R]==[d['name'] for d in D]
    MU=[d['mu'] for d in D];SD=[d['sd'] for d in D];Z={'mean':MU}
    o=pickle.load(open('r2/fit2.pkl','rb'))[3]
    for ta in(.7,1.):Z['r2_%g'%ta]=[o[('new',ta)][i] for i in range(len(R))]
    for f in sys.argv[1:]:U=pickle.load(open(f,'rb'));Z[f.split('/u_')[-1][:-4]]=[m+s*u for m,s,u in zip(MU,SD,U)]
    FH=[split_feats(r,r['v'].astype(float)) for r in R]
    for k,z in Z.items():print('%-12s critic AUC %.3f'%(k,auc([split_feats(r,tov(r,x)) for r,x in zip(R,z)],FH)),flush=True)
    report(R,Z)
