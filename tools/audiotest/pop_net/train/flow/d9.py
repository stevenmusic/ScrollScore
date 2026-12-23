# whole pipeline offline (tempo as d7 + onset net), compared with human and human+even. each row = (tempo sharp, gain, song | onset gain, smooth, slow drift s, drift ms, off, spread)
import sys,os;SEED=int(os.environ.get('SD','0'))
import d7;from d7 import *;from d3 import lvhat
def smth(o,e,a):
    n=np.r_[e[1:],e[-1]];p=np.r_[e[0],e[:-1]];return e*(1-a)+a*(n+p)/2
def drift(o,sec,ms,g):
    t=o['u']/12*np.median(np.diff(o['B']))/2;N=int(t[-1]/sec)+4;z=g.normal(size=N)/np.sqrt(.75);x=t/sec;i=x.astype(int);f=(1-np.cos(np.pi*(x-i)))/2;return (z[i]*(1-f)+z[i+1]*f)*ms/1e3
B0=dict(sh=.35,g=.9,so=.8,c=1.,og=1.2,sm=0.,ds=2.,dm=0.,off=.1,sp=.45,tau=1.,net='F')
R0={}
def add(n,**k):R0[n]=k
exec(os.environ.get('CFGS',"[add('sm%s dm%s'%(a,m),sm=a,dm=m) for a in(0.,.2) for m in(0,4,8)];add('og1.4',og=1.4);add('sm.2 og1.4',sm=.2,og=1.4);add('sh.7',sh=.7);add('sh.7 sm.2',sh=.7,sm=.2)"))
NC={}
def ON(n):
    if n not in NC:NC[n]=OR.load(n)
    return NC[n]
def f9(a):
    torch.set_num_threads(1);sd,o=a;k=K[o['i']];off=o['b0']%2;hs=sd;sd=sd+1000*SEED;ky=lambda y:np.interp(k['ix']+1,np.arange(len(y))*2-off+1,y);rs=np.random.default_rng(sd).random();z=np.random.default_rng(sd+7).normal(size=9);p=lvhat(o)
    e,yh,kk=OR.refit(o,o['k']);out={'human':(ofeats(o,e,yh,kk),judge.feats(ky(yh),k))};he=cap(o,o['e'].clip(-.09,.09),.05)
    def ob(n,t,x):E,Y,Q=OR.refit(o,np.floor((t+x+rs*F)/F));out[n]=(ofeats(o,E,Y,Q),judge.feats(ky(Y),k))
    ob('even',np.interp(o['xg'],np.arange(len(o['B'])),o['B']),he);YS,M=LA.roll(A,k,1.,16,sd);y0=pick(YS,M,.8);C={}
    for n,kw in R0.items():
        q={**B0,**kw};y=sh(y0,q['sh']);y=y-np.median(y);y=y*q['g']*np.exp(q['so']*np.clip(z[0],-2,q['c']));y=caps(y,.05);T=tm(o,k,y);t=np.interp(o['xg']*24,np.arange(len(T)),T)
        kk=(q['off'],q['sp'],q['tau'],q['sh'],q['g'],q['so'],q['c'],q['net'])
        if kk not in C:
            yo=np.interp(np.arange(len(o['B'])-1)*2-off+1,k['ix']+1,y);C[kk]=OR.roll([ON(v) for v in q['net'].split('+')],o,yo,S=1,seed=sd,lv=float(np.clip(p+q['off']+q['sp']*z[1],-1.2,.6)),noise=False,tau=q['tau'])[0][0]
        if q.get('hum')=='tempo':
            t=np.interp(o['xg'],np.arange(len(o['B'])),o['B']);C[kk]=C[kk] if ('h',)+kk not in C else C[('h',)+kk]
            if ('h',)+kk not in C:C[('h',)+kk]=OR.roll([ON(v) for v in q['net'].split('+')],o,yh,S=1,seed=sd,lv=float(np.clip(p+q['off']+q['sp']*z[1],-1.2,.6)),noise=False)[0][0]
            x=C[('h',)+kk]*q['og']
        elif q.get('hum')=='onset':ob(n,t,he);continue
        else:x=C[kk]*q['og']
        if q.get('lvh'):x=OR.roll([ON(v) for v in q['net'].split('+')],o,yh if q.get('hum') else yo,S=1,seed=sd,lv=o['lv'],noise=False)[0][0]*q['og']
        x=smth(o,x,q['sm']);x=x+drift(o,q['ds'],q['dm'],np.random.default_rng(sd+3));ob(n,t,cap(o,x.clip(-.12,.12),q.get('cap',.05)))
    return out
if __name__=='__main__':
    L=[o for o in load() if o['i'] in K]
    with mp.Pool(4) as P:
        R=P.map(f9,list(enumerate(L)),chunksize=2);J=[(l,ref,c) for l in R0 for ref in('human','even') for c in(1,0)];U=dict(zip(J,P.starmap(judge.auc,[([r[ref][c] for r in R],[r[l][c] for r in R],3) for l,ref,c in J])))
    for l in R0:print('ROW %s|%s'%(l,' '.join('%.3f'%U[l,ref,c] for ref in('human','even') for c in(1,0))),np.nanmedian(np.concatenate([r[l][0] for r in R])[:,7]).round(3))
