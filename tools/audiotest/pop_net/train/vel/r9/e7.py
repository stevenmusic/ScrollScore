from base import *
v=np.concatenate([r['v'] for r in R]);h=np.bincount(v.astype(int),minlength=128);print('hist',{i:int(h[i]) for i in range(30,100)})
md=np.array([np.median(r['v']) for r in R]);mx=np.array([np.percentile(r['v'],99) for r in R]);sd=np.array([r['v'].std() for r in R]);lo=np.array([np.percentile(r['v'],5) for r in R]);print('corr median~sd',np.corrcoef(md,sd)[0,1],'p99 spread',mx.std(),'median spread',md.std(),'p5',lo.std())
sk=np.array([((r['v']-r['v'].mean())**3).mean()/r['v'].std()**3 for r in R]);print('median~skew',np.corrcoef(md,sk)[0,1])
for a in(50,56,60,64,68,72):
    w=np.concatenate([r['v'][(r['v']>-1)] for r in R if a<=np.median(r['v'])<a+4] or [np.zeros(1)]);print(a,len(w),np.percentile(w,[1,5,25,50,75,95,99]))
