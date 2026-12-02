# 用法:python3 pop_cover_compare.py(在放 xml/ 與 out/ 的目錄執行):比 App 跟真人翻彈逐小節/逐音的力度相關,與關掉每條規則後的變化
import json,glob,os,numpy as np,sys
from collections import defaultdict
def pr(a,b):
    a=np.asarray(a,float);b=np.asarray(b,float)
    if len(a)<5 or a.std()<1e-9 or b.std()<1e-9: return np.nan
    return np.corrcoef(a,b)[0,1]
res=defaultdict(lambda: defaultdict(list))
for f in sorted(glob.glob('out/*.json')):
    h=json.load(open('xml/'+os.path.basename(f))); a=json.load(open(f))
    if a['p']>=0.5: continue
    H={(s,p):v for s,p,v,t in h['notes']}
    for var,notes in a['V'].items():
        m=[(s,p,v,mel,H[(s,p)]) for s,p,v,mel in notes if (s,p) in H]
        if len(m)<200: continue
        s=np.array([x[0] for x in m]); av=np.array([x[2] for x in m]); hv=np.array([x[4] for x in m],float); mel=np.array([x[3] for x in m])
        bar=s//16; bars=np.unique(bar)
        ab=[];hb=[];res_a=[];res_h=[]
        for b in bars:
            k=bar==b
            if k.sum()<4: continue
            ab.append(av[k].mean()); hb.append(hv[k].mean())
            res_a+=list(av[k]-av[k].mean()); res_h+=list(hv[k]-hv[k].mean())
        ab=np.array(ab);hb=np.array(hb)
        R=res[var]
        R['小節大小聲相關'].append(pr(ab,hb))
        # 平滑後(前後各 2 小節)的段落走向相關
        def sm(x,w=2): return np.array([x[max(0,i-w):i+w+1].mean() for i in range(len(x))])
        R['段落走向相關(5小節平滑)'].append(pr(sm(ab),sm(hb)))
        R['小節內每個音相關'].append(pr(res_a,res_h))
        R['小節起伏 App/真人'].append(ab.std()/hb.std())
        R['旋律−其他 App'].append(av[mel==1].mean()-av[mel==0].mean())
        R['旋律−其他 真人'].append(hv[mel==1].mean()-hv[mel==0].mean())
        R['全部音相關'].append(pr(av,hv))
vars_=list(res.keys()); n=len(res['full']['小節大小聲相關'])
print('歌曲數',n)
keys=list(res['full'].keys())
for k in keys:
    x=np.array(res['full'][k]); print(f"{k:22s} 中位 {np.nanmedian(x):6.3f} 平均 {np.nanmean(x):6.3f}")
print('\n== 關掉一條規則後的變化(跟 full 比;正 = 關掉反而更像真人)')
for k in ['小節大小聲相關','段落走向相關(5小節平滑)','小節內每個音相關']:
    print('--',k)
    base=np.array(res['full'][k])
    for v in vars_:
        if v=='full': continue
        x=np.array(res[v][k]); d=x-base
        ok=~np.isnan(d)
        print(f"   {v:26s} 平均差 {np.nanmean(d):+.4f}  更好的歌 {np.mean(d[ok]>0)*100:4.0f}%")
