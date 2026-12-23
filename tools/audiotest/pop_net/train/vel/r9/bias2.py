"""is E[loudness | score context] of the unseen songs what the 607 training songs say? then the bias can be learned from training humans only"""
from base import *;import warnings;warnings.filterwarnings('ignore')
from sklearn.ensemble import HistGradientBoostingRegressor as HR
T=pickle.load(open('r9/tr_h.pkl','rb'));T=[r for r in T if r.get('kind','base')=='base'];print(len(T));DV=pickle.load(open('r9/dvalg.pkl','rb'));C=[NM.index(x) for x in['itv','itvnext','gap','pos','role','nch','rank','pitch','dens','fast','downbeat']]
D9=[d for d in pickle.load(open('r9/decp.pkl','rb'))['train'] if d['kind']=='base'];MU={d['name']:d['mu'] for d in D9}
def a(r):return mk(r,gz(r['v']))[0]
def b(r):return mk(r,64+8.5*MU[r['name']])[0]
def fit(a):X,y,it=a;return HR(max_iter=it,max_depth=6,learning_rate=.05,min_samples_leaf=400,l2_regularization=20).fit(X,y)
if __name__=='__main__':
    with Pool(4) as p:FT=p.map(a,T,chunksize=8);FM=p.map(b,T,chunksize=8)
    FH=[a(r) for r in R];M=[mk(r,64+8.5*d['mu'])[0] for r,d in zip(R,DV)];S=[mk(r,gz(64+8.5*(d['mu']+d['sd']*u)))[0] for r,d,u in zip(R,DV,pickle.load(open('r9/u_r9_H80.pkl','rb')))]
    c=np.concatenate;XT=c(FT)[:,C];XV=c(M)[:,C];yT=c(FT)[:,0];yM=c(FM)[:,0];h=c(FH)[:,0];m=c(M)[:,0];s=c(S)[:,0]
    with Pool(4) as p:a1,a2,a3,a4=p.map(fit,[(XT,yT,300),(XT,yM,300),(XV,m,120),(XV,s,120)])
    print('train residual y-mu | C : r',np.corrcoef(a1.predict(XV)-a2.predict(XV),h-m)[0,1])
    for n,x,q in(('mu',m,a3),('H80',s,a4)):
        z=a1.predict(XV)-q.predict(XV);print(n,'learned from train humans: r',np.corrcoef(z,h-x)[0,1].round(3),'sd',z.std().round(2),'slope',np.polyfit(z,h-x,1)[0].round(2))
    print('E[y|C] train vs val human r',np.corrcoef(a1.predict(XV),h)[0,1],'mu',np.corrcoef(m,h)[0,1]);pickle.dump((a1,a2),open('r9/ctx.pkl','wb'))
