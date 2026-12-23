import base
from base import *
import warnings;warnings.filterwarnings('ignore')
H0=[r['v'].astype(float) for r in R]
def go(V,H):
    FH=[mk(r,h) for r,h in zip(R,H)];SH=[split_feats(r,h) for r,h in zip(R,H)]
    def one(k):
        a,b=strict([mk(r,v) for r,v in zip(R,V[k])],FH);return k,a,b,auc([split_feats(r,v) for r,v in zip(R,V[k])],SH)
    base._one=one
    with Pool(4) as p:
        for k,a,b,c in p.imap(base._call,list(V)):print('%-16s note %.3f strict %.3f judge %.3f'%(k,a,b,c),flush=True)
if __name__=='__main__':
    P={}
    for t in('N64','V2','P96'):
        U=pickle.load(open(f'r3/u_{t}_1.pkl','rb'));P[t]=[gz(64+8.5*(d['mu']+d['sd']*u)) for d,u in zip(D,U)]
    go(P,[gz(h) for h in H0])
