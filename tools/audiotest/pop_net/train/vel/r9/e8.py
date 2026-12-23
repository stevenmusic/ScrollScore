from base import *
from scipy.optimize import minimize
T=pickle.load(open('train.pkl','rb'));T=[r for r in T if r['name'] in hum and r['name'] not in ex and r['kind']=='base'];pickle.dump(T,open('r9/tr_h.pkl','wb'));print(len(T),'max',max(r['v'].max() for r in T),'share >78',np.mean(np.concatenate([r['v'] for r in T])>78),'>84',np.mean(np.concatenate([r['v'] for r in T])>84))
def des(v,C,a):
    v=np.minimum(v,C-.5);return v-a*np.log(1-np.exp((v-C)/a))
def st(f):
    P=np.array([np.percentile(f(r['v']+np.random.default_rng(0).random(len(r['v']))-.5),[5,25,50,75,95]) for r in T]);md=P[:,2];return md,P
for C in(84,86,90):
    for a in(0.01,4,7,10,14,20):
        md,P=st(lambda v:des(v,C,a));c=lambda x:np.corrcoef(md,x)[0,1];print(C,a,'corr median with up95-50 %.2f up75-50 %.2f dn50-25 %.2f dn50-5 %.2f'%(c(P[:,4]-md),c(P[:,3]-md),c(md-P[:,1]),c(md-P[:,0])),'mean',P.mean(0).round(1))
