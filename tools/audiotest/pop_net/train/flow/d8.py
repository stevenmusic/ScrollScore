# joint tells of the onsets: App vs human + even rule. single features, then groups of features judged alone
import sys;SETS,LAB=sys.argv[1],sys.argv[2:];sys.argv=['x',SETS]+LAB
from appj import *;import appj
from d6 import w,RA
from d1 import FN;appj.LA=LAB;import d6;d6.LAB=LAB
G=dict(size=range(0,7),memory=range(7,11),grid=range(11,23),fast=[23,24,25,26],score=range(27,35),loud=range(35,38),tempo=range(38,42));G['size+mem']=list(range(0,11))
if __name__=='__main__':
    import ong;O=[ong.prep(o) for o in pickle.load(open('o.pkl','rb')) if o['split'] in SETS.split(',')];D={o['i']:o for o in pickle.load(open('d.pkl','rb'))};K={k['i']:k for k in pickle.load(open('k.pkl','rb'))}
    with mp.Pool(4) as P:
        R=[r for r in P.map(w,[(o,D[o['i']],K[o['i']],j) for j,o in enumerate(O) if o['i'] in K],chunksize=2) if r];nf=R[0]['even'][0].shape[1];print('features',nf,len(FN))
        for l in LAB:
            H=[r['even'][0] for r in R];A=[r[l][0] for r in R];h,a=np.concatenate(H),np.concatenate(A);s=[]
            for j in range(nf):p=np.isfinite(h[:,j]);q=np.isfinite(a[:,j]);s.append((RA(np.r_[np.zeros(p.sum()),np.ones(q.sum())],np.r_[h[p,j],a[q,j]]),FN[j] if j<len(FN) else str(j),np.nanmedian(h[:,j]),np.nanmedian(a[:,j])))
            print(l,' '.join('%s %.2f(%.2f>%.2f)'%(n,v,x,y) for v,n,x,y in sorted(s,key=lambda z:-abs(z[0]-.5))[:14]))
            C=list(G)+['no '+g for g in G];U=P.starmap(judge.auc,[(H,A,3,6,[j for j in range(nf) if (j in G[c] if c in G else j not in G[c[3:]])]) for c in C]);print('  ','  '.join('%s %.3f'%z for z in zip(C,U)))
