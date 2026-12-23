"""sequence judge on model outputs: sj_u.py tag... (g/p dvals share mu/sd)"""
from base import *
import torch,seqj,pickle,sys
torch.multiprocessing.set_sharing_strategy('file_system')
DV=pickle.load(open('r9/dvalg.pkl','rb'))
def mk2(r,v):top,_=topbot(r);return[(int(round(q/3)),int(p),float(x),2 if t and p>=60 else int(p>=60)) for q,p,x,t in zip(r['q'],r['p'],v,top)]
H=[mk2(r,gz(r['v'])) for r in R]
if __name__=='__main__':
    with Pool(4) as p:
        for t in sys.argv[1:]:
            U=pickle.load(open(f'r9/u_{t}.pkl','rb'));print('%-30s seq judge %.3f'%(t,seqj.judge(p,[mk2(r,gz(64+8.5*(d['mu']+d['sd']*u))) for r,d,u in zip(R,DV,U)],H,seeds=1)),flush=True)
