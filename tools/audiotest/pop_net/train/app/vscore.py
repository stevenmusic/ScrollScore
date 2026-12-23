"""validation scoring with the fixed evaluation's metrics: vscore.py list label=dir ... (first = base)"""
import sys,json,numpy as np
sys.path.insert(0,'/mnt/project-files/human_eval/tool/human_eval');import pop_metrics as M
L=open(sys.argv[1]).read().split();S=dict(a.split('=') for a in sys.argv[2:]);R=[]
def ld(p):
    d=json.load(open(p));return [[round(n[0]*16),n[1],n[2],n[3],n[4]] for n in d['notes']],d['beats']
for n in L:
    r=M.song(json.load(open(f'xml/{n}.json')),{k:ld(f'nn/{v}/{n}.json') for k,v in S.items()})
    if r:R.append(r)
b0=list(S)[0];print(len(R),'songs; mean, * = paired diff vs',b0,'CI excludes 0');print('%-34s'%'',*['%9s'%k[:9] for k in ['真人',*S]])
for k in M.CORR+M.SHAPE+M.ONLY[:2]:
    c=lambda s:np.array([x[s].get(k,np.nan) for x in R],float);o=[]
    for s in ['真人',*S]:
        d=c(s)-c(b0) if k in M.CORR else abs(c(s)-c('真人'))-abs(c(b0)-c('真人')) if s!='真人' else c(s)*np.nan
        m,l,h=M.boot(d) if s not in('真人',b0) else(0,0,0);f='+' if (m>0)==(k in M.CORR) else '-';o.append('%8.3f%s'%(np.nanmean(c(s)) if np.isfinite(c(s)).any() else np.nan,f if l>0 or h<0 else ' '))
    print('%-34s'%k[:26],*o)
