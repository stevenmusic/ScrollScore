# self-play: play each song N times, a critic trained on OTHER songs picks the take. critic never sees vs/vf
import d9;from d9 import *;from sklearn.ensemble import HistGradientBoostingClassifier as HG;import time
N=16;B0.update(sh=.7,dm=3.)
AO=pickle.load(open('/home/user/work/t2/o.pkl','rb'))
def gen(a):
    torch.set_num_threads(1);sd,o,n=a;k=K[o['i']];off=o['b0']%2;ky=lambda y:np.interp(k['ix']+1,np.arange(len(y))*2-off+1,y);rs=np.random.default_rng(sd).random();p=lvhat(o);q=B0
    e,yh,kk=OR.refit(o,o['k']);he=cap(o,o['e'].clip(-.09,.09),.05)
    def ob(t,x):E,Y,Q=OR.refit(o,np.floor((t+x+rs*F)/F));return (ofeats(o,E,Y,Q),judge.feats(ky(Y),k))
    out=dict(human=(ofeats(o,e,yh,kk),judge.feats(ky(yh),k)),even=ob(np.interp(o['xg'],np.arange(len(o['B'])),o['B']),he),T=[])
    YS,M=LA.roll(A,k,1.,16,sd)
    for j in range(n):
        g=np.random.default_rng(sd*100+j);z=g.normal(size=2)
        if j%4==0 and j:YS,M=LA.roll(A,k,1.,16,sd*100+j)
        if j%4==0:y0=pick(YS,M,.8)
        y=sh(y0,q['sh']);y=y-np.median(y);y=caps(y*q['g']*np.exp(q['so']*np.clip(z[0],-2,q['c'])),.05);T=tm(o,k,y);t=np.interp(o['xg']*24,np.arange(len(T)),T);yo=np.interp(np.arange(len(o['B'])-1)*2-off+1,k['ix']+1,y)
        x=OR.roll([d3b.F[0]],o,yo,S=1,seed=sd*100+j,lv=float(np.clip(p+q['off']+q['sp']*z[1],-1.2,.6)),noise=False)[0][0]*q['og']+drift(o,q['ds'],q['dm'],g);out['T'].append(ob(t,cap(o,x.clip(-.12,.12),.05)))
    return out
if __name__=='__main__':
    import ong;tr=[o for o in AO if o['split']=='train' and o['i'] in K and o['ok'].mean()>.8 and K[o['i']]['ok'].mean()>.6];np.random.default_rng(0).shuffle(tr);tr=[ong.prep(o) for o in tr[:260]];L=[o for o in load() if o['i'] in K];t0=time.time()
    with mp.Pool(4) as P:TR=P.map(gen,[(5000+i,o,2) for i,o in enumerate(tr)],chunksize=4);print('train',time.time()-t0,flush=True);R=P.map(gen,[(i,o,N) for i,o in enumerate(L)],chunksize=1);print('gen',time.time()-t0,flush=True)
    pickle.dump((TR,R),open('d10.pkl','wb'))
