# half-bar knots: features, targets, repeat memory
import pickle,numpy as np
sm=lambda a,w:np.convolve(np.pad(a,w,'edge'),np.ones(2*w+1)/(2*w+1),'valid')
def knots(o):
    X,V,d,ok,b0=o['X'],o['V'],o['d'],o['ok'],o['b0'];nb=len(d);s=(-b0)%2;n=(nb-s)//2;ix=s+2*np.arange(n)
    f=np.c_[X[ix],X[ix+1][:,[0,1,2,3,4,5,6,7,8,9,10,11,12,31]]];v=(V[ix]+V[ix+1])/2;y=np.clip((d[ix]+d[ix+1])/2,-.3,.3);g=ok[ix]&ok[ix+1]
    q,p=o['q'],o['p'];b=np.minimum((q//12-s)//2,n-1);W=[set() for _ in range(n)]
    for a,c,e in zip(b,q-s*12,p):
        if a>=0:W[a].add((int(c%24),int(e)))
    J=lambda a,c:len(a&c)/max(1,len(a|c));mj=np.full(n,-1);ms=np.zeros(n)
    for i in range(4,n):
        best=(-1,-1)
        for j in range(i-3):
            c=J(W[i],W[j]);
            if c>.25:
                c=c+.5*J(W[i-1],W[j-1])*(j>0)+(.5*J(W[i+1],W[j+1]) if i+1<n else 0)
                if c>=best[0]:best=(c,j)
        if best[1]>=0 and len(W[i])>3:mj[i]=best[1];ms[i]=best[0]/2
    return dict(i=o['i'],split=o['split'],X=f.astype(np.float32),V=v.astype(np.float32),y=y.astype(np.float32),ok=g,mj=mj,ms=ms.astype(np.float32),ix=ix,nb=nb)
if __name__=='__main__':
    import multiprocessing as mp
    D=pickle.load(open('d.pkl','rb'))
    with mp.Pool(4) as P:K=P.map(knots,D,chunksize=4)
    pickle.dump(K,open('k.pkl','wb'));T=[k for k in K if k['split']=='train'];print(len(K),'knots',sum(len(k['y']) for k in T),'matched',np.mean(np.concatenate([k['mj']>=0 for k in T])).round(2))
    # repeats: how much of the tempo repeats at matched places (after local trend)?
    a=[];c=[]
    for k in T:
        y=k['y']-sm(k['y'],8);m=(k['mj']>=0)&k['ok']&(k['ms']>.6);m[m]=k['ok'][k['mj'][m]];a+=list(y[m]);c+=list(y[k['mj'][m]])
    print('repeat r (detrended)',np.corrcoef(a,c)[0,1],len(a))
