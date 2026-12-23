import pickle,numpy as np,judge,multiprocessing as mp,warnings;warnings.filterwarnings('ignore')
from sklearn.ensemble import HistGradientBoostingClassifier as HG
from sklearn.linear_model import LogisticRegression as LR
from sklearn.pipeline import make_pipeline as mk;from sklearn.preprocessing import StandardScaler as SS
TR,R=pickle.load(open('d10.pkl','rb'));nan=lambda x:np.nan_to_num(x,nan=0.,posinf=0,neginf=0)
def crit(c,ref,kind):
    H=np.concatenate([r[ref][c] for r in TR]);A=np.concatenate([t[c] for r in TR for t in r['T']]);X=nan(np.r_[H,A]);y=np.r_[np.ones(len(H)),np.zeros(len(A))];w=np.r_[np.full(len(H),len(A)/len(H)),np.ones(len(A))]
    m=HG(max_iter=150,max_depth=3,learning_rate=.05,random_state=0) if kind=='gb' else mk(SS(),LR(C=.01));kw={'sample_weight':w} if kind=='gb' else {'logisticregression__sample_weight':w};m.fit(X,y,**kw);return m
def lo(m,x):
    if not len(x):return 0.,0
    p=m.predict_proba(nan(x))[:,1].clip(.02,.98);s=np.log(p/(1-p));return s.mean(),len(x)
if __name__!="__main__":R_=R
J=[];res={}
def go(n,pick):
    A=[r['T'][pick(i,r)] for i,r in enumerate(R)]
    for ref in('even','human'):
        for c in(1,0):J.append(((n,ref,c),([r[ref][c] for r in R],[a[c] for a in A],4)))
if __name__=='__main__':
    for s in range(3):go('random%d'%s,lambda i,r:s)
    for kind in('gb','lr'):
        m0,m1=crit(0,'even',kind),crit(1,'even',kind);S=[np.array([[lo(m0,t[0])[0],lo(m1,t[1])[0]] for t in r['T']]) for r in R];Hs=[(lo(m0,r['even'][0])[0],lo(m1,r['even'][1])[0]) for r in R];print(kind,'mean score human',np.mean(Hs,0).round(3),'model',np.mean([s.mean(0) for s in S],0).round(3),'sd within song',np.mean([s.std(0) for s in S],0).round(3))
        for w in((1,0),(1,1)):
            go(f'{kind} max {w}',lambda i,r:int(np.argmax(S[i]@np.array(w))))
            for b in(2,5):
                def pk(i,r):v=S[i]@np.array(w)*b;p=np.exp(v-v.max());return int(np.random.default_rng(i).choice(len(p),p=p/p.sum()))
                go(f'{kind} soft{b} {w}',pk)
    with mp.Pool(4) as P:U=dict(zip([a for a,_ in J],P.starmap(judge.auc,[b for _,b in J])))
    for n in dict.fromkeys(a[0] for a,_ in J):print('%-18s human half %.3f onset %.3f | even half %.3f onset %.3f'%(n,U[n,'human',1],U[n,'human',0],U[n,'even',1],U[n,'even',0]))
