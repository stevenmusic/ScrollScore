# App vs (a) the human, (b) the human with the "fast notes even" rule applied to the onsets; plus which half-bar features give the App away
import sys;SETS,LAB=sys.argv[1],sys.argv[2:];sys.argv=['x',SETS]+LAB
from appj import *;import appj;from d3c import cap
from sklearn.metrics import roc_auc_score as RA
def w(a):
    out,m=work(a);o,d,k,sd=a
    if out is None:return None
    h=cap(o,o['e'].clip(-.09,.09),.05);E,Y,K=OR.observe(o,o['B'],h,sd);ky=lambda y:np.interp(k['ix']+1,np.arange(len(y))*2-o['b0']%2+1,y);out['even']=(ofeats(o,E,Y,K),judge.feats(ky(Y),k));return out
N1='sd min max absd dmax dmin absd2 ac1 ac2 ac4 bptp bup bdn n>3 n<-3 alt'.split()+['c%d'%c for c in judge.SC]+['dc%d'%c for c in judge.SC]
if __name__=='__main__':
    import ong,itertools;O=[ong.prep(o) for o in pickle.load(open('/home/user/work/t2/o.pkl','rb')) if o['split'] in SETS.split(',')];D={o['i']:o for o in pickle.load(open('/home/user/work/t2/d.pkl','rb'))};K={k['i']:k for k in pickle.load(open('/home/user/work/t2/k.pkl','rb'))}
    with mp.Pool(4) as P:
        R=[r for r in P.map(w,[(o,D[o['i']],K[o['i']],j) for j,o in enumerate(O) if o['i'] in K],chunksize=2) if r]
        J=[(l,ref,c) for l in LAB+['even'] for ref in('human','even') for c in(1,0) if l!=ref];A=P.starmap(judge.auc,[([r[ref][c] for r in R],[r[l][c] for r in R],4) for l,ref,c in J])
    T=dict(zip(J,A));print(len(R),'songs')
    for l in LAB+['even']:print('%-8s vs human: half-bar %.3f onset %.3f | vs human+even: half-bar %.3f onset %.3f'%(l,*[T.get((l,ref,c),.5) for ref in('human','even') for c in(1,0)]))
    H=np.concatenate([r['human'][1] for r in R])
    for l in LAB:
        a=np.concatenate([r[l][1] for r in R]);s=sorted([(RA(np.r_[np.zeros(len(H)),np.ones(len(a))],np.nan_to_num(np.r_[H[:,j],a[:,j]])),n,np.median(H[:,j]),np.median(a[:,j])) for j,n in enumerate(N1)],key=lambda z:-abs(z[0]-.5));print(l,' '.join('%s %.2f(%.3f>%.3f)'%(n,v,x,y) for v,n,x,y in s[:9]))
