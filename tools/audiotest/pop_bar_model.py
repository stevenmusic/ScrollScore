# 用法:python3 pop_bar_model.py <pop_cover_to_xml 輸出目錄(真人 json)> <pop_bar_dump 輸出目錄> [--cv]:訓練每小節大小聲模型(BAR_MODEL),輸出 bar_model.json(貼到 index.html 的 BAR_MODEL_TREES)
# 特徵要跟 index.html 的 popBarRaw / popBarFeatures 一模一樣;--cv 先做 5 份交叉驗證(依歌曲分)
import json,glob,os,numpy as np
NRAW=18
def sm(x,w):
    return np.array([x[max(0,i-w):i+w+1].mean() for i in range(len(x))])
def song_feats(raw):
    """raw: (n, NRAW) valid bars in order. returns (n, F)"""
    R=np.asarray(raw,float); n=len(R)
    mu=R.mean(0); sd=R.std(0); sd[sd<1e-6]=1
    Z=(R-mu)/sd
    cols=[Z]
    for w in (1,3): cols.append(np.stack([sm(Z[:,j],w) for j in range(NRAW)],1))
    prv=np.vstack([Z[:1],Z[:-1]]); nxt=np.vstack([Z[1:],Z[-1:]])
    cols.append(Z-prv); cols.append(nxt-Z)
    i=np.arange(n)
    pos=np.stack([i/max(1,n-1), np.minimum(i,16)/16, np.minimum(n-1-i,16)/16, (i%4)/3, (i%8)/7],1)
    song=np.tile([mu[2],mu[5],mu[8],mu[0],sd[0],n/100],(n,1))
    return np.hstack(cols+[pos,song])
def load(xdir,odir):
    S=[]
    for f in sorted(glob.glob(odir+"/*.json")):
        a=json.load(open(f))
        if a['p']>=0.5: continue
        h=json.load(open(xdir+"/"+os.path.basename(f)))
        hb={}
        for s,p,v,t in h['notes']: hb.setdefault(s//16,[]).append(v)
        rows=[];hv=[];ks=[]
        for m,r in zip(a['F']['bars'],a['F']['raw']):
            if r is None or len(hb.get(m,[]))<4: continue
            rows.append(r); hv.append(np.mean(hb[m])); ks.append(m)
        if len(rows)<16: continue
        S.append(dict(name=os.path.basename(f),raw=np.array(rows),hum=np.array(hv),bars=ks,notes=a['notes'],H=h['notes']))
    return S
if __name__=='__main__':
    import sys,json
    from sklearn.ensemble import HistGradientBoostingRegressor as HGB
    from sklearn.model_selection import GroupKFold
    S=load(sys.argv[1],sys.argv[2]); X=[];Y=[];G=[]
    for gi,s in enumerate(S):
        F=song_feats(s['raw']); h=s['hum']; X.append(F);Y.append((h-h.mean())/(h.std()+1e-9));G+=[gi]*len(h)
    X=np.vstack(X);Y=np.concatenate(Y);G=np.array(G); NF=X.shape[1]
    cols=[j for j in range(NF) if (j<5*NRAW and j%NRAW not in (0,1)) or (j>=5*NRAW and j not in (5*NRAW+8,5*NRAW+9))]   # 不用 App 自己的力度
    mk=lambda: HGB(max_iter=100,max_depth=3,learning_rate=0.1,min_samples_leaf=40,l2_regularization=1.0,random_state=0)
    if '--cv' in sys.argv:
        P=np.zeros(len(Y))
        for tr,te in GroupKFold(5).split(X,Y,G): P[te]=mk().fit(X[tr][:,cols],Y[tr]).predict(X[te][:,cols])
        r=[np.corrcoef(P[G==g],Y[G==g])[0,1] for g in range(len(S))]; a=[np.corrcoef(X[G==g][:,0],Y[G==g])[0,1] for g in range(len(S))]
        print('歌曲',len(S),'模型 vs 真人 中位 %.3f;App 現在 %.3f'%(np.nanmedian(r),np.nanmedian(a)))
    m=mk().fit(X[:,cols],Y); trees=[]
    for (p,) in m._predictors:
        f=[];t=[];L=[];R=[];v=[]
        for nd in p.nodes:
            leaf=bool(nd['is_leaf'])
            f.append(-1 if leaf else int(cols[nd['feature_idx']])); t.append(0 if leaf else float(nd['num_threshold']))
            L.append(-1 if leaf else int(nd['left'])); R.append(-1 if leaf else int(nd['right'])); v.append(round(float(nd['value']),5))
        trees.append([f,t,L,R,v])
    json.dump({'init':round(float(m._baseline_prediction.ravel()[0]),6),'trees':trees},open('bar_model.json','w'),separators=(',',':')); print('bar_model.json',len(S),'首')
