import sys
from appj import *
if __name__=='__main__':
    import ong;O=[ong.prep(o) for o in pickle.load(open('o.pkl','rb')) if o['split']=='test'];D={o['i']:o for o in pickle.load(open('d.pkl','rb'))};K={k['i']:k for k in pickle.load(open('k.pkl','rb'))}
    with mp.Pool(4) as P:R=[r[0] for r in P.map(work,[(o,D[o['i']],K[o['i']],j) for j,o in enumerate(O) if o['i'] in K]) if r[0]]
    for l in ['human']+LA:
        v=[]
        for r in R:y=r[l][2][4:-8];b=y[:len(y)//2*2].reshape(-1,2).mean(1);v.append(np.diff(b).max()*100)
        print(l,'max bar-to-bar speedup %%: median %.1f p90 %.1f max %.1f'%(np.median(v),np.percentile(v,90),max(v)))
