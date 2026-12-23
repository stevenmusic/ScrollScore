# onset-level judge. usage: oev.py set part cfg... ; cfg = name
import sys,pickle,numpy as np,multiprocessing as mp
sys.path[:0]=['/home/user/work/t2','/home/user/work/timing']
from nnv import knotV,onsetV
import judge,roll as LA,oroll as OR
from oroll import *
LV=None
def work(a):
    o,k,Mo,Ma,sd=a;lv=LV[sd%len(LV)];out={};t=o['k'];e,y,kk=OR.refit(o,o['k']);out['human']=ofeats(o,e,y,kk);hr=np.r_[runs(o,o['B'],o['e'])]
    ab=o['ab48']%12;gro=np.where(ab==6,.008,np.where((ab==3)|(ab==9),.002,0.));hY=OR.refit(o,o['k'])[1]
    def put(n,y,e):
        B=curve(o,y);E,Y,K=observe(o,B,e,sd);out[n]=ofeats(o,E,Y,K);return runs(o,B,e)
    n=len(o['B'])-1;ex=lambda z:np.interp(np.arange(n)*2-o['b0']%2+1,k['ix']+1,z)
    oV=onsetV(o['i']);S=LA.roll(Ma,k,1.,32,sd,knotV(k))  ;M=S[1]-np.median(S[1]);Z=S[0]-np.median(S[0],1,keepdims=True)
    f=lambda x:judge.sm(x,1)-judge.sm(judge.sm(x,1),8);c=[np.corrcoef(f(z),f(M))[0,1] for z in Z];b=Z[np.argmax(c)];ya=ex(M+.8*(b-M))
    R={};R['appA+groove']=put('appA+groove',ya,gro);R['humanA+groove']=put('humanA+groove',hY,gro)
    for m,nets in Mo.items():
        e1,mean=OR.roll(nets,o,hY,V=oV,S=1,seed=sd,lv=lv);R['hA '+m]=put('hA '+m,hY,e1[0])
        e2,mean=OR.roll(nets,o,ya,V=oV,S=1,seed=sd,lv=lv);R['A '+m]=put('A '+m,ya,e2[0])
        if m==list(Mo)[-1]:
            
            for tt in(.85,.7,.55):
                e3,_=OR.roll(nets,o,ya,V=oV,S=1,seed=sd,lv=lv,tau=tt);R['A t%g'%tt]=put('A t%g'%tt,ya,e3[0])
            R['hA t.7']=put('hA t.7',hY,OR.roll(nets,o,hY,V=oV,S=1,seed=sd,lv=lv,tau=.7)[0][0])
            R['A mean']=put('A mean',ya,mean)
            fast=o['X'][:,23]*2;q=np.minimum(np.exp2(o['X'][:,23]*2),np.exp2(o['X'][:,24]*2))*250;g=np.interp(q,[180,300],[.3,1]);
            for nm,L_,lo,b_ in(('tight',-.2,1,1),('tight s.5',-.2,.5,1),('mid s.5',0,.5,1),('mid s.35',0,.35,1)):
                g=np.interp(q,[260,400],[lo,1]);R['A '+nm]=put('A '+nm,ya,OR.roll(nets,o,ya,V=oV,S=1,seed=sd,lv=L_)[0][0]*g)
            oo=o['ok'];z=OR.roll(nets,o,hY,V=oV,S=4,seed=sd+9)[0].mean(0);R['_r']=(np.corrcoef(o['e'][oo],mean[oo])[0,1],np.std(e1[0])*1e3)
    return out,R
if __name__=='__main__':
    which=sys.argv[1];tags=sys.argv[2:];K=pickle.load(open('k.pkl','rb'));K={k['i']:k for k in K}
    tr,dv,vs=data();LV=np.random.default_rng(5).permutation([o['lv'] for o in tr[:len(tr)//3]]);print('level pct',np.percentile(LV,[5,25,50,75,95]).round(2));L=dv[:72] if which=='dv' else vs
    Mo={t:[OR.load(x) for x in t.split('+')] for t in tags};Ma=[LA.load(x) for x in('d','b')]
    with mp.Pool(3) as P:R=P.map(work,[(o,K[o['i']],Mo,Ma,j) for j,o in enumerate(L)],chunksize=1)
    H=[r[0]['human'] for r in R]
    for n in R[0][0]:
        if n=='human' or not len(sys.argv):continue
        A=[r[0][n] for r in R];d=np.concatenate([r[1][n] for r in R if len(r[1][n])]);print('%-16s AUC %.3f   adj ratio of equal fast runs p50 %.1f%% p90 %.1f%%'%(n,judge.auc(H,A,2),100*np.median(d),100*np.percentile(d,90)),flush=True)
    print('r mean, sd ms',np.nanmean([r[1]['_r'] for r in R],0));pickle.dump(R,open(f'oev_{which}.pkl','wb'))
