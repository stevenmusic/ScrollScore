"""second cleaning pass (gain + offset of single keys per source, r17/key7.py) of everything the note generator learns from; context features are recomputed -> r18/{dec,aux,dv_xa}.pkl"""
import sys,os,pickle,time
exec(open('r17/key6.py').read().split("s2=ml(T")[0].split("a,b,c=[sdk")[0]+"\ndef ml"+open('r17/key6.py').read().split("def ml")[1].split("s2=ml(T")[0])
sys.path[:0]=['/home/user/work/vel','/home/user/work/vel/r9'];import gen9;from scipy.stats import norm,rankdata;from multiprocessing import Pool
os.makedirs('r18',exist_ok=True);LK={'34':36,'68':36,'128':72}
tT=pickle.load(open('r17/keygain_T.pkl','rb'));tA={u:ml(AX,lambda d,u=u:1. if src(d[0])==u else .2,100) for u in(1,2,3,4)} if __name__=='__main__' else None
def one(a):
    d,t=a;A,G,_=t[src(d['name'])];p=np.asarray(d['p']).astype(int);z=(np.asarray(d['y'],float)-A[p])/np.exp(G[p]);y=norm.ppf((rankdata(z)-.5)/len(z)).astype(np.float32);d=dict(d,y=y);u=np.clip((y-d['mu'])/d['sd'],-3.5,3.5)
    X=gen9.ctx(dict(d,L=LK.get(d['kind'],48)),d['mu'],d['sd'],u)[0];return dict(d,X=np.asarray(X,np.float32))
if __name__=='__main__':
    t0=time.time();D=pickle.load(open('r15/dec.pkl','rb'));Z=pickle.load(open('r16/dv_xa.pkl','rb'))
    d=D['train'][0];x=gen9.ctx(dict(d,L=LK.get(d['kind'],48)),d['mu'],d['sd'],np.clip((d['y']-d['mu'])/d['sd'],-3.5,3.5))[0];print('check ctx',abs(np.asarray(x)-d['X']).max(),d['kind'],{e['kind'] for e in D['train']})
    with Pool(3) as p:
        for k in('train','val'):D[k]=p.map(one,[(d,tT) for d in D[k]],chunksize=8);print(k,len(D[k]),round(time.time()-t0),flush=True)
        pickle.dump(D,open('r18/dec.pkl','wb'),5);A_=pickle.load(open('r17/aux.pkl','rb'));A_=p.map(one,[(d,tA) for d in A_],chunksize=8);pickle.dump(A_,open('r18/aux.pkl','wb'),5)
        pickle.dump([(d,z[1]) for d,z in zip(p.map(one,[(z[0],tT) for z in Z],chunksize=4),Z)],open('r18/dv_xa.pkl','wb'),5)
    print('done',round(time.time()-t0))
