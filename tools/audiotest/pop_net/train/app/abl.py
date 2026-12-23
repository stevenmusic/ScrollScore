import sys;LBS=sys.argv[2:];sys.argv=['x',sys.argv[1]]+LBS;exec(open('crit18.py').read().split("if __name__")[0])
SC=['itv','itvnext','gap','pos','role','nch','rank','pitch','dens','fast','downbeat']
SETS={'v only':['v'],'v+dprev,dprev2,dnext':['v','dprev','dprev2','dnext'],'chord':['v','dtop','dbot','dother'],'memory':['v','dlastbar','dsamepitch'],'line':['dprev','dprev2','dnext'],'dprev2 ':['dprev','dprev2'],'dsame':['dsamepitch'],'dlast':['dlastbar'],'dtopbot':['dtop','dbot','dother'],'all':NM[:9]}
Z={l:[pair(l,n) for n in L] for l in LBS};FF={l:([F(z[0]) for z in Z[l]],[F(z[1]) for z in Z[l]]) for l in LBS}
def go(a):
    l,k=a;c=[NM.index(x) for x in SETS[k]+SC];A,H=FF[l];g=lambda S:[(np.asarray(f[0])[:,c],f[1]) for f in S];return l,k,*strict(g(A),g(H),seeds=2)[:2]
if __name__=='__main__':
    R_={}
    with Pool(3) as p:
        for l,k,a,b in p.imap_unordered(go,[(l,k) for k in SETS for l in LBS]):R_.setdefault(k,[]).append(b);print(f'{k:24s} {l} strict {b:.3f}',flush=True)
    print({k:round(float(np.mean(v)),3) for k,v in R_.items()})
