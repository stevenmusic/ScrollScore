import pickle,numpy as np,sys,time
sys.path.insert(0,'.');from common import *
from sklearn.ensemble import HistGradientBoostingRegressor as H
from threadpoolctl import threadpool_limits
def X(r):
    A=r['A'];c=lambda w:np.stack([A[max(0,i-w):i+w+1].mean(0) for i in range(len(A))])
    B=np.hstack([A,c(1),c(3)]);no=r['no'];return np.hstack([r['N'],r['O'][no],B[r['ob'][no]]]).astype(np.float32)
if __name__=='__main__':
    TR=[r for r in pickle.load(open('train.pkl','rb')) if r['kind']=='base'];VA=pickle.load(open('val.pkl','rb'));rng=np.random.default_rng(0)
    xs,ys=[],[]
    for r in TR:
        x=X(r);k=rng.random(len(x))<.4;xs.append(x[k]);ys.append(r['y'][k])
    xs,ys=np.concatenate(xs),np.concatenate(ys);print(xs.shape,flush=True);t=time.time()
    with threadpool_limits(2):
        m=H(max_iter=500,learning_rate=.06,max_leaf_nodes=48,min_samples_leaf=200,l2_regularization=1.,early_stopping=False).fit(xs,ys)
        print('fit',time.time()-t,flush=True);pickle.dump(m,open('gbt.pickle','wb'))
        for k in('base','thin','34','68','crop8'):
            R=[r for r in VA if r['kind']==k];z=[m.predict(X(r)) for r in R];print(k,table([corr(r,r['v'],x) for r,x in zip(R,z)],['bar','contour','within','all']),'mse',np.mean([((x-r['y'])**2).mean() for r,x in zip(R,z)]).round(4),flush=True)
    print('song mean: correlation undefined; mse',np.mean([(r['y']**2).mean() for r in VA if r['kind']=='base']))
