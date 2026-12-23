"""shared: validation human-tempo songs, strict note critic on velocities"""
import sys,pickle,numpy as np,os
sys.path[:0]=['/home/user/work/vel','/home/user/work/vel/r2','/home/user/work/vel/r3','/home/user/work/vel/r9'];os.chdir('/home/user/work/vel')
from crit import *
from multiprocessing import Pool
s=open('/home/user/work/app/ncrit.py').read();NM=['v','dprev','dprev2','dnext','dtop','dbot','dother','dlastbar','dsamepitch','itv','itvnext','gap','pos','role','nch','rank','pitch','dens','fast','downbeat'];exec(s[s.index('def F(N)'):s.index('def load')])
hum={l.split('\t')[0] for l in open('/mnt/project-files/human_eval/song_timing.tsv') if l.rstrip().endswith('真人速度')};ex={l.split()[0] for l in open('/mnt/project-files/human_eval/pop_exclude.txt') if l.strip() and l[0]!='#'}
if not os.path.exists('r9/val.pkl'):
    pickle.dump([r for r in pickle.load(open('val.pkl','rb')) if r['kind']=='base' and r['name'] in hum and r['name'] not in ex],open('r9/val.pkl','wb'));pickle.dump(pickle.load(open('r3/dec32.pkl','rb'))['val'],open('r9/dval.pkl','wb'))
R=pickle.load(open('r9/val.pkl','rb'));D=pickle.load(open('r9/dval.pkl','rb'))
def mk(r,v,bar=False):
    top,_=topbot(r);return F([(int(round(q/3)),int(p),float(round(x)),bool(t and p>=60)) for q,p,x,t in zip(r['q'],r['p'],v,top)])
def strict(FA,FH,seeds=2,ret=False):
    o=[];sc={}
    for sd in range(seeds):
        f=np.random.default_rng(sd).permutation(len(FA))%5;P=[];Y=[];PN=[];YN=[]
        for k in range(5):
            tr=np.nonzero(f!=k)[0];X=np.concatenate([FA[i][0] for i in tr]+[FH[i][0] for i in tr]);y=np.r_[np.ones(sum(len(FA[i][0]) for i in tr)),np.zeros(sum(len(FH[i][0]) for i in tr))]
            m=HG(max_iter=200,max_depth=6,learning_rate=.06,min_samples_leaf=60,l2_regularization=5,random_state=0).fit(X,y)
            for i in np.nonzero(f==k)[0]:
                for Z,l in((FA[i],1),(FH[i],0)):
                    q=m.decision_function(Z[0]);PN+=list(q);YN+=[l]*len(q);w=[q[Z[1]==u].mean() for u in np.unique(Z[1]) if(Z[1]==u).sum()>15];P+=w;Y+=[l]*len(w);sc[i,l]=np.mean(w)
        o.append((AU(YN,PN),AU(Y,P)))
    return (*np.mean(o,0),sc) if ret else np.mean(o,0)
def run(V):   # {name: list of velocity arrays}
    FH=[mk(r,r['v'].astype(float)) for r in R];global _t
    def one(k):
        FA=[mk(r,v) for r,v in zip(R,V[k])];a,b=strict(FA,FH);return k,a,b,auc([split_feats(r,v) for r,v in zip(R,V[k])],[split_feats(r,r['v'].astype(float)) for r in R])
    globals()['_one']=one
    with Pool(4) as p:
        for k,a,b,c in p.imap(_call,list(V)):print('%-16s note %.3f strict %.3f judge %.3f'%(k,a,b,c),flush=True)
def _call(k):return _one(k)
from scipy.stats import norm,rankdata
def gz(v):   # monotone per-song normalisation: removes the transcriber's loudness ceiling and any unknown velocity calibration (applied to both sides)
    v=np.round(np.asarray(v,float));v=v+np.random.default_rng(len(v)).random(len(v))-.5;return 64+8.5*norm.ppf((rankdata(v)-.5)/len(v))
def cap(v,C=84.,a=10.):  # what the transcriber would report for true velocity v (inverse of des)
    return np.log(np.exp(np.minimum(v,300)/a)/(1+np.exp((np.minimum(v,300)-C)/a)))*a
