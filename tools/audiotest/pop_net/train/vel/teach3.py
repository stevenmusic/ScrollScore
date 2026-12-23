# teacher = 0.7 x mean of the nets + 0.3 x trees, aligned with train.pkl: teach3.py <tag> ...
import pickle,sys,numpy as np
T=sys.argv[1:];Z=[.3*g for g in pickle.load(open('gbtp.pkl','rb'))]
for t in T:
    for i,a in enumerate(pickle.load(open(f'tp_{t}.pkl','rb'))):Z[i]=(Z[i]+a*.7/len(T)).astype(np.float32)
pickle.dump(Z,open('teach3.pkl','wb'));print(len(Z))
