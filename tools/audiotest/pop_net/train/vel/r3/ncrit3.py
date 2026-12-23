"""note-level critic (app/ncrit.py features) on model output only, no App rules. usage ncrit3.py u_files"""
import sys,pickle,numpy as np
sys.path[:0]=['/home/user/work/vel','/home/user/work/vel/r2','/home/user/work/vel/r3']
from crit import *
s=open('/home/user/work/app/ncrit.py').read();NM=['v','dprev','dprev2','dnext','dtop','dbot','dother','dlastbar','dsamepitch','itv','itvnext','gap','pos','role','nch','rank','pitch','dens','fast','downbeat'];exec(s[s.index('def F(N)'):s.index('def load')])
H=HG
hum={l.split('\t')[0] for l in open('/mnt/project-files/human_eval/song_timing.tsv') if l.rstrip().endswith('真人速度')};ex={l.split()[0] for l in open('/mnt/project-files/human_eval/pop_exclude.txt') if l.strip() and l[0]!='#'}
R=[r for r in pickle.load(open('val.pkl','rb')) if r['kind']=='base' and r['name'] in hum and r['name'] not in ex];D=pickle.load(open('r3/dec32.pkl','rb'))['val']
def mk(r,v):
    top,_=topbot(r);return F([(int(round(q/3)),int(p),float(round(x)),bool(t and p>=60)) for q,p,x,t in zip(r['q'],r['p'],v,top)])
FH=[mk(r,r['v'].astype(float)) for r in R];f=np.random.default_rng(0).permutation(len(R))%5
for fn in sys.argv[1:]:
    U=pickle.load(open(fn,'rb'));FA=[mk(r,tov(r,d['mu']+d['sd']*u)) for r,d,u in zip(R,D,U)];P=[];Y=[];PN=[];YN=[]
    for k in range(5):
        tr=np.nonzero(f!=k)[0];X=np.concatenate([FA[i][0] for i in tr]+[FH[i][0] for i in tr]);y=np.r_[np.ones(sum(len(FA[i][0]) for i in tr)),np.zeros(sum(len(FH[i][0]) for i in tr))]
        m=H(max_iter=200,max_depth=6,learning_rate=.06,min_samples_leaf=60,l2_regularization=5,random_state=0).fit(X,y)
        for i in np.nonzero(f==k)[0]:
            for Z,l in((FA[i],1),(FH[i],0)):
                q=m.decision_function(Z[0]);PN+=list(q);YN+=[l]*len(q)
                for u in np.unique(Z[1]):
                    if(Z[1]==u).sum()>15:P.append(q[Z[1]==u].mean());Y.append(l)
    print(fn,'note %.3f 4-bar %.3f'%(AU(YN,PN),AU(Y,P)),flush=True)
