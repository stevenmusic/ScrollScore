from gbt import *
m=pickle.load(open('gbt2.pickle','rb'));TR=pickle.load(open('train.pkl','rb'));Z=[None]*len(TR);print(len(TR),sum(len(r['y']) for r in TR),flush=True);t=time.time()
with threadpool_limits(1):
    for i in range(0,len(TR),100):
        P=m.predict(np.concatenate([X(r) for r in TR[i:i+100]]));k=0
        for j in range(i,min(i+100,len(TR))):n=len(TR[j]['y']);Z[j]=P[k:k+n].astype(np.float32);k+=n
        if i%1000==0:print(i,time.time()-t,flush=True)
pickle.dump(Z,open('gbtp.pkl','wb'));print('done')
