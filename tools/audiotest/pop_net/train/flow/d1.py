import sys;LAB=sys.argv[1:];sys.argv=['x','vs']+LAB
from appj import *
from sklearn.metrics import roc_auc_score as RA
FN=['sd','absmean','max','min','n>4','skew','kurt','ac1','ac2','ac3','ac4']+[a+b for a in('bar','half','b24','8th','16a','16b') for b in('_m','_sd')]+['fast50','fast90','rr_sd','rep']+['x%d'%c for c in(0,1,8,15,20,21,24,41)]+['v0','v1','v2','t_sd','t_d','t_max','t_min']
def even(o,y):
    """human onsets, but fast equal runs shrunk like the App"""
    f=np.exp2(o['X'][:,23]*2)*250;n=np.exp2(o['X'][:,24]*2)*250;z=np.minimum(f,n);u=o['u'];d=np.diff(np.r_[u[0]-99,u,u[-1]+99]);ev=(d[1:]==d[:-1]);ev|=np.r_[False,ev[:-1]]&(np.arange(len(u))<0);r=np.where(ev,np.interp(z,[260,400],[.25,1]),1);return o['e'].clip(-.09,.09)*r
def w2(a):
    o,d,k,sd=a;out,m=work(a)
    if out is None:return None
    e,y,kk=OR.refit(o,o['k'])
    for nm,ee in(('hum+he',o['e'].clip(-.09,.09)),('hum+even',even(o,y))):
        E,Y,K=OR.observe(o,o['B'],ee,sd);out[nm]=(ofeats(o,E,Y,K),None)
    return out
if __name__=='__main__':
    import ong;O=[ong.prep(o) for o in pickle.load(open('o.pkl','rb')) if o['split'] in('vs','vf')];D={o['i']:o for o in pickle.load(open('d.pkl','rb'))};K={k['i']:k for k in pickle.load(open('k.pkl','rb'))}
    O=[o for o in O if o['i'] in K and all(__import__('os').path.exists(f"/home/user/work/app/nn/{l}/{NM[o['i']]}.json") for l in LAB)]
    with mp.Pool(4) as P:R=[r for r in P.map(w2,[(o,D[o['i']],K[o['i']],j) for j,o in enumerate(O)],chunksize=2) if r]
    pickle.dump(R,open('d1.pkl','wb'));H=[r['human'][0] for r in R];h=np.concatenate(H);print(len(R),h.shape)
    for l in LAB+['hum+he','hum+even']:
        A=[r[l][0] for r in R];a=np.concatenate(A);s=[]
        for j,n in enumerate(FN):
            g=np.isfinite(h[:,j]);g2=np.isfinite(a[:,j]);s.append((RA(np.r_[np.zeros(g.sum()),np.ones(g2.sum())],np.r_[h[g,j],a[g2,j]]),n,np.nanmedian(h[:,j]),np.nanmedian(a[:,j])))
        s.sort(key=lambda z:-abs(z[0]-.5));print(l,'AUC %.3f'%judge.auc(H,A,2),' '.join('%s %.2f(%.2f>%.2f)'%(n,v,x,y) for v,n,x,y in s[:14]),flush=True)
