# ridge: song tightness from the 42 score features (mean, sd); training songs only -> weights for flow.mjs
import pickle,numpy as np,ong,json,sys
from sklearn.linear_model import RidgeCV
A=[o for o in map(ong.prep,(o for o in pickle.load(open('o.pkl','rb')) if o['split'] in('train','vs'))) if o['ok'].mean()>.5]
f=lambda L:np.array([np.r_[o['X'].mean(0),o['X'].std(0)] for o in L]);y=lambda L:np.array([o['lv'] for o in L]);T=[o for o in A if o['split']=='train'];V=[o for o in A if o['split']=='vs']
X=f(T);m,s=X.mean(0),X.std(0)+1e-3;r=RidgeCV(np.logspace(1,4,13)).fit((X-m)/s,y(T));p=r.predict((f(V)-m)/s);print('alpha',r.alpha_,'vs r',np.corrcoef(p,y(V))[0,1].round(3),'pred sd',p.std().round(3));w=r.coef_/s;b=r.intercept_-(w*m).sum()
q=X@w+b;md=np.median(q);print('train pred pct',np.percentile(q,[1,10,50,90,99]).round(2),'fast-song check');json.dump(dict(w=[float('%.5g'%v) for v in w],b=float('%.6g'%(b-md))),open('habit.json','w'))
