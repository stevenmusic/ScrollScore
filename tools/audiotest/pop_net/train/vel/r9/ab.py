"""which groups of relations does the strict critic need? only-group and without-group AUC (1 seed), plus critic trained on H80 vs human"""
import sys;T=sys.argv[1];sys.argv=['x']
from base import *;import warnings;warnings.filterwarnings('ignore')
DV=pickle.load(open('r9/dvalg.pkl','rb'));U=pickle.load(open(f'r9/u_{T}.pkl','rb'))
FA=[mk(r,gz(64+8.5*(d['mu']+d['sd']*u))) for r,d,u in zip(R,DV,U)];FH=[mk(r,gz(r['v'])) for r in R]
C=['itv','itvnext','gap','pos','role','nch','rank','pitch','dens','fast','downbeat']
G=dict(v=['v'],line=['dprev','dprev2','dnext'],chord=['dtop','dbot','dother'],mem=['dlastbar','dsamepitch'])
def sub(a):
    n,k=a;ix=[NM.index(x) for x in k];g=lambda F:[(x[:,ix],w) for x,w in F];a,b=strict(g(FA),g(FH),seeds=1);return n,a,b
J=[('all',NM)]+[('only '+g,k+C) for g,k in G.items()]+[('no '+g,[x for x in NM if x not in k]) for g,k in G.items()]+[('no ctx',[x for x in NM if x not in C]),('v only',['v'])]
with Pool(4) as p:
    for r in p.imap(sub,J):print('%-12s note %.3f strict %.3f'%r,flush=True)
