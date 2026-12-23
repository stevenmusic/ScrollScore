import json,sys,numpy as np,os
sys.path.insert(0,'/mnt/project-files/human_eval/tool/human_eval');import pop_metrics as M
def seqs(keys):
    top=M.skyline(keys);m=[top[x] for x in sorted(top)];return m,[(a,b) for a,b in zip(m,m[1:]) if keys[b][0]-keys[a][0]<=8]
def st(keys,v):
    m,pr=seqs(keys);d=np.array([v[b]-v[a] for a,b in pr]);mv=v[m]
    # high-pass melody: minus running mean of 9
    hp=mv-np.array([mv[max(0,i-4):i+5].mean() for i in range(len(mv))])
    ac=lambda x,k:np.corrcoef(x[:-k],x[k:])[0,1]
    dp=np.array([keys[b][1]-keys[a][1] for a,b in pr]);up=np.polyfit(dp,d,1)[0]
    r=np.array([keys[b][1]==keys[a][1] for a,b in pr])
    return dict(melstd=mv.std(),hp=hp.std(),adj=d.std(),adjmean=abs(d).mean(),p90=np.percentile(abs(d),90),ac1=ac(mv,1),hpac1=ac(hp,1),hpac2=ac(hp,2),slope=up,allstd=v.std())
if __name__=='__main__':
    L=open(sys.argv[1]).read().split();out={}
    for n in L:
        H={(s,p):v for s,p,v,t in json.load(open(f'xml/{n}.json'))['notes']};P={}
        for a in sys.argv[2:]:
            d=json.load(open(f'nn/{a}/{n}.json'));P[a]={(round(x[0]*16),x[1]):x[2] for x in d['notes']}
        k=sorted(set(H).intersection(*P.values()));hv=np.array([H[x] for x in k],float);out.setdefault('human',[]).append(st(k,hv))
        for a in P:
            v=np.array([P[a][x] for x in k]);s=st(k,v);m,pr=seqs(k);hd=np.array([hv[b]-hv[c] for c,b in pr]);dd=np.array([v[b]-v[c] for c,b in pr]);s['adjcorr']=np.corrcoef(hd,dd)[0,1];s['melcorr']=np.corrcoef(hv[m],v[m])[0,1];out.setdefault(a,[]).append(s)
    ks=list(out[sys.argv[2]][0]);print('%-10s'%'',*['%8s'%x for x in ks])
    for a in out:print('%-10s'%a,*['%8.3f'%np.nanmean([s.get(x,np.nan) for s in out[a]]) for x in ks])
