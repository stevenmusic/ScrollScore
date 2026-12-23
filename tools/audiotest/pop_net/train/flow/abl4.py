import sys,pickle,numpy as np,multiprocessing as mp
import judge,roll as LA,oroll as OR,ong
from oroll import *
def ip(B,Y,interp):
    return curve(None,Y)
def pick(S,M,b=.8):
    f=lambda x:judge.sm(x,1)-judge.sm(judge.sm(x,1),8);Z=S-np.median(S,1,keepdims=True);m=M-np.median(M);c=[np.corrcoef(f(z),f(m))[0,1] for z in Z];return m+b*(Z[np.argmax(c)]-m)
def caps(y,rise=.035,lo=-.15,hi=.09):
    y=y.clip(lo,hi).copy()
    for i in range(1,len(y)):y[i]=min(y[i],y[i-1]+rise)
    return y
def work(a):
    o,k,A,F,sd=a;n=len(o['B'])-1;off=o['b0']%2;ex=lambda z:np.interp(np.arange(n)*2-off+1,k['ix']+1,z);ky=lambda y:np.interp(k['ix']+1,np.arange(len(y))*2-off+1,y)
    e,yh,_=OR.refit(o,o['k']);out={'human':(judge.feats(ky(yh),k),ofeats(o,e,yh,_))}
    S,M=LA.roll(A,k,1.,16,sd);y0=pick(S,M);Y={'raw':y0,'cap':caps(y0),'cap.06':caps(y0,.06),'nolohi':caps(y0,.035,-.3,.3)}
    g=np.interp(np.minimum(np.exp2(o['X'][:,23]*2),np.exp2(o['X'][:,24]*2))*250,[260,400],[.35,1]);med=np.median(np.diff(o['B']))
    def put(nm,y,e):
        B=np.r_[0,np.cumsum(np.exp(-(y-np.median(y))))]*med;E,YY,KK=OR.observe(o,B,e,sd);out[nm]=(judge.feats(ky(YY),k),ofeats(o,E,YY,KK))
    sh=lambda y,a:y+a*(y-(np.r_[y[0],y[:-1]]+y+np.r_[y[1:],y[-1]])/3)
    y32=pick(LA.roll(A,k,1.,16,sd)[0],M,1.)
    y1=ex(sh(y0,1.));rl=np.random.default_rng(sd+5).choice(LV)
    for nm,l in(('own',None),('rand',rl),('.4',.4)):
        put('hy '+nm,yh,OR.roll(F,o,yh,S=1,seed=sd,lv=l)[0][0]);z=OR.roll(F,o,y1,S=1,seed=sd,lv=l)[0][0];put('s1 '+nm,y1,z);put('s1run '+nm,y1,z*g)
    put('hy F0 own',yh,OR.roll(F,o,yh,S=1,seed=sd,noise=False)[0][0]);put('hy+he',yh,o['e'].clip(-.09,.09))
    return out
if __name__=='__main__':
    K={k['i']:k for k in pickle.load(open('k.pkl','rb'))};tr,dv,vs=ong.data();L=[o for o in dv if o['i'] in K]+vs;A=[LA.load(x) for x in('fb','fd')];F=[OR.load('F')]
    LV=[o['lv'] for o in tr[:len(tr)//3]];print('lv pct',np.percentile(LV,[10,25,50,75,90]).round(2))
    with mp.Pool(4) as P:R=P.map(work,[(o,K[o['i']],A,F,j) for j,o in enumerate(L)],chunksize=1)
    print(len(L));H=[r['human'] for r in R]
    for n in R[0]:
        if n!='human':print('%-14s %.3f %.3f'%(n,*[judge.auc([h[q] for h in H],[r[n][q] for r in R],2) for q in(0,1)]),flush=True)

    pickle.dump(R,open('abl4.pkl','wb'))
