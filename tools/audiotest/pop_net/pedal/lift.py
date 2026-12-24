"""踩著踏板時哪些音先收小(glue.js 的 nnLiftNotes)的訓練程式 → lift.json。
路徑照 lab.py / data.py:在 /root/work 執行,要有 pop.pkl(build.py)、pd2/pop.pkl(data.py)、
o0.35/*.json(驗證 60 首用 dump.mjs 產生,只拿檔名排除、不參與訓練)。
目標:弦真正停下來的時間比放踏板早 2 格(八分音符)以上,而且貼近同一手的下一個起音。"""
import glob, json, os, pickle
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier


# 每個音的樂譜特徵,順序要跟 glue.js 的 nnLiftNotes 一樣;q = 十六分音符格、rel = 踏板放開的格
def ctx(q, p, rel):
    on={}
    for a,b in zip(q,p):on.setdefault(a,[]).append(b)
    ks={h:np.array(sorted({a for a,b in zip(q,p) if (b>=60)==h})) for h in(0,1)}
    F=[]
    for i in range(len(q)):
        k=ks[p[i]>=60];z=np.searchsorted(k,q[i]+1);kn=k[z:z+4]
        g=min(32,kn[0]-q[i]) if len(kn) else 32;g2=min(32,kn[1]-q[i]) if len(kn)>1 else 32
        nx=[a for a in on.get(kn[0],[]) if (a>=60)==(p[i]>=60)] if len(kn) else []
        iv=min([a-p[i] for a in nx],key=abs,default=24);lo=min(nx,default=127)-p[i] if nx else 60
        c=on[q[i]]
        # same-pitch class returns before release? lower note arriving before release
        sm=min([a-q[i] for a in k[z:z+40] if p[i] in on[a]],default=99);same=min(sm,33);T=min(64,rel[i]-q[i],sm)
        F.append((p[i],T,g,g2,iv,lo,p[i]+12 in c,p[i]-12 in c,p[i]==min(c),p[i]==max(c),len(c),q[i]%4,(q[i]//4)%4,same,sum(1 for a in range(q[i]+1,min(q[i]+17,rel[i])) if a in on)))
    return np.array(F,float)


def export(M):   # 樹節點 [特徵, 門檻, 左(<=), 右],葉子是數字;跟 lift.json 同一個格式
    def node(N, i):
        n = N[i]
        if n['is_leaf']: return round(float(n['value']), 4)
        return [int(n['feature_idx']), float(n['num_threshold']), node(N, n['left']), node(N, n['right'])]
    return {'b': round(float(np.ravel(M._baseline_prediction)[0]), 4), 't': [node(t[0].nodes, 0) for t in M._predictors]}


if __name__ == '__main__':
    songs = {s['name'] for s in pickle.load(open('pop.pkl', 'rb'))}
    val = {os.path.basename(f)[:-5] for f in glob.glob('o0.35/*.json')}
    X, Y = [], []
    for r in pickle.load(open('pd2/pop.pkl', 'rb')):
        if r['name'] in val or r['name'].startswith('src_004') or r['name'] not in songs: continue
        y = np.where(r['y'] > 0)[0]; j = np.searchsorted(y, r['q'] + 1); ok = j < len(y)
        rel = np.where(ok, y[np.minimum(j, len(y) - 1)], r['q'] + 16)
        F = ctx(r['q'], r['p'], rel)
        m = ok & ~r['cut'].astype(bool) & (F[:, 1] >= 4) & (F[:, 13] > F[:, 2])
        end = r['ke'] - r['q']
        X.append(F[m]); Y.append(((end - F[:, 1] <= -2) & (end <= np.minimum(F[:, 2], 32) + 3))[m])
    M = HistGradientBoostingClassifier(max_iter=40, learning_rate=.2, max_leaf_nodes=8).fit(np.concatenate(X), np.concatenate(Y))
    json.dump(export(M), open('lift.json', 'w'), separators=(',', ':'))
