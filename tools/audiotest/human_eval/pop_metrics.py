"""流行鋼琴:App(或任何模型)的演奏 vs 同一份譜的真人翻彈。只算數字,run.py 會呼叫;也可以單獨用:
  python3 pop_metrics.py <真人 json 目錄> <名稱=輸出目錄[:變體]> [更多…] [--base 名稱] [--out 報告前綴]
輸出 json 格式跟 app_dump.mjs 一樣:{ "V": { "變體": [[十六分音符位置, 音高, 力度, 旋律旗標, 先後偏移秒], …] }, "beats": [每拍秒數] }
  後兩欄與 beats 可以省略(沒有 beats 就不算速度)。所有版本都只比「每一版都有對到」的歌與音,配對比較才公平。"""
import json, os, sys
from collections import defaultdict
import numpy as np

def corr(a, b):
    a = np.asarray(a, float); b = np.asarray(b, float)
    if len(a) < 5 or a.std() < 1e-9 or b.std() < 1e-9: return np.nan
    return float(np.corrcoef(a, b)[0, 1])

def smooth(x, w=2): return np.array([x[max(0, i - w):i + w + 1].mean() for i in range(len(x))])

def skyline(keys):
    """譜上旋律的代理:每個起音位置最高、而且在 C4 以上的音(只看譜,對每個版本都一樣)"""
    top = {}
    for i, (s, p) in enumerate(keys):
        if p >= 60 and (s not in top or p > keys[top[s]][1]): top[s] = i
    return top

def dynamics(keys, v, hv=None):
    """力度的樣子:v 自己的起伏;有 hv 時另外算跟真人的相關"""
    s = np.array([k[0] for k in keys]); bar = s // 16; r = {}
    top = skyline(keys); mel = np.zeros(len(keys), bool); mel[list(top.values())] = True
    groups = defaultdict(list)
    for i, k in enumerate(keys): groups[k[0]].append(i)
    r['力度標準差'] = v.std()
    ok = [b for b in np.unique(bar) if (bar == b).sum() >= 4]
    bm = np.array([v[bar == b].mean() for b in ok]); r['每小節力度標準差'] = bm.std()
    r['小節內力度標準差'] = np.sqrt(np.mean(np.concatenate([v[bar == b] - v[bar == b].mean() for b in ok]) ** 2))
    r['旋律−其他'] = v[mel].mean() - v[~mel].mean() if mel.any() and (~mel).any() else np.nan
    tb = []; tr = []
    for g in groups.values():
        if len(g) < 2: continue
        g = sorted(g, key=lambda i: keys[i][1]); tb.append(v[g[-1]] - v[g[0]]); tr.append(v[g[-1]] - v[g[:-1]].mean())
    r['同時音 最高−最低'] = np.mean(tb) if tb else np.nan
    r['同時音 最高−其他'] = np.mean(tr) if tr else np.nan
    m = [top[x] for x in sorted(top)]
    d = [v[b] - v[a] for a, b in zip(m, m[1:]) if keys[b][0] - keys[a][0] <= 8]
    r['相鄰旋律音差(標準差)'] = np.std(d) if len(d) > 10 else np.nan
    if hv is None: return r, None
    hb = np.array([hv[bar == b].mean() for b in ok]); c = {}
    c['每小節力度相關'] = corr(bm, hb); c['段落走向相關(5 小節平滑)'] = corr(smooth(bm), smooth(hb))
    c['小節內逐音力度相關'] = corr(np.concatenate([v[bar == b] - v[bar == b].mean() for b in ok]), np.concatenate([hv[bar == b] - hv[bar == b].mean() for b in ok]))
    c['全部音力度相關'] = corr(v, hv)
    c['旋律音力度相關'] = corr(v[mel], hv[mel])
    return r, c

def bar_tempo(slot, t):
    """每小節用所有起音擬合「秒/十六分音符」,取 log 再減掉整首中位數。轉譜的起音只有 32ms 解析度,用一整小節擬合才壓得住"""
    b = slot // 16; out = {}
    for x in np.unique(b):
        k = b == x
        if len(np.unique(slot[k])) < 4 or np.ptp(slot[k]) < 8: continue
        g = np.polyfit(slot[k] - slot[k].mean(), t[k], 1)[0]
        if g > 0: out[int(x)] = np.log(g)
    if len(out) < 8: return {}
    m = np.median(list(out.values())); return {k: v - m for k, v in out.items()}

def inner(human):
    """只留中間的小節:去掉開頭 2 小節、結尾 4 小節(前奏自由速度、曲尾漸慢會主導相關),還有偏離 25% 以上的(多半是自動拍點抓錯,不是演奏)"""
    if not human: return {}
    L = max(human); return {k: v for k, v in human.items() if 2 <= k <= L - 4 and abs(v) < 0.25}

def ending(t):
    """最後 2 小節比整首中位數慢多少 %"""
    if not t: return np.nan
    L = max(t); return 100 * np.mean([v for k, v in t.items() if k >= L - 1])

def pair(a, b):
    k = sorted(set(a) & set(b)); return np.array([a[x] for x in k]), np.array([b[x] for x in k])

def beat_tempo(beats):
    d = np.diff(np.asarray(beats, float)); d[d <= 0] = np.nan
    d = np.log(d); return d - np.nanmedian(d)

def song(human, preds):
    """preds: 名稱 → (音, beats)。回傳 { '真人': {...}, 名稱: {...} };對到的音太少回 None"""
    H = {(s, p): (v, t) for s, p, v, t in human['notes']}
    P = {n: {(int(x[0]), int(x[1])): x for x in notes} for n, (notes, _) in preds.items()}
    keys = sorted(set(H).intersection(*[set(p) for p in P.values()]))
    if len(keys) < 200: return None
    hv = np.array([H[k][0] for k in keys], float); hs = np.array([k[0] for k in keys]); ht = np.array([H[k][1] for k in keys])
    R = {'真人': dynamics(keys, hv)[0]}
    htempo = bar_tempo(hs, ht); hin = inner(htempo)
    R['真人']['小節速度起伏(標準差 %)'] = 100 * np.std(list(hin.values())) if hin else np.nan
    R['真人']['曲尾 2 小節放慢(%)'] = ending(htempo)
    # 測量可靠度:上下手各自的起音獨立擬合出來的小節速度像不像。低 = 真人速度本身就量不準,相關的上限也低
    hand = np.array([k[1] >= 60 for k in keys]); a, b = pair(inner(bar_tempo(hs[hand], ht[hand])), inner(bar_tempo(hs[~hand], ht[~hand])))
    R['真人']['真人小節速度的可靠度(左右手各算一次的相關)'] = corr(a, b)
    hb = beat_tempo(human['beats']); R['真人']['拍速度起伏(標準差 %)'] = 100 * np.nanstd(hb)
    for n, (_, beats) in preds.items():
        v = np.array([P[n][k][2] for k in keys], float); r, c = dynamics(keys, v, hv); r.update(c)
        r['對到的音(佔真人)'] = len(keys) / len(H)
        if beats:
            pt = np.interp(hs / 4, np.arange(len(beats)), beats); pb = bar_tempo(hs, pt)
            a, b = pair(pb, htempo); r['小節局部速度相關(含頭尾)'] = corr(a, b); r['曲尾 2 小節放慢(%)'] = ending(pb)
            a, b = pair(pb, hin); r['小節局部速度相關'] = corr(a, b); r['小節速度起伏(標準差 %)'] = 100 * a.std() if len(a) else np.nan
            q = beat_tempo(beats); m = min(len(q), len(hb)); ok = ~np.isnan(q[:m]) & ~np.isnan(hb[:m])
            r['拍局部速度相關(自動拍點,僅供對照舊數字)'] = corr(q[:m][ok], hb[:m][ok]); r['拍速度起伏(標準差 %)'] = 100 * np.nanstd(q[:m])
        if all(len(P[n][k]) > 4 for k in keys):
            by = defaultdict(list); r_ = []
            for k in keys: by[k[0]].append(P[n][k][4] * 1000)
            r_ = [max(g) - min(g) for g in by.values() if len(g) > 1]
            r['同時起音先後差 中位(ms)'] = np.median(r_); r['同時起音先後差 p90(ms)'] = np.percentile(r_, 90)
        R[n] = r
    return R

# 越高越像真人 / 離真人越近越好
CORR = ['每小節力度相關', '段落走向相關(5 小節平滑)', '小節內逐音力度相關', '旋律音力度相關', '全部音力度相關', '小節局部速度相關', '小節局部速度相關(含頭尾)', '拍局部速度相關(自動拍點,僅供對照舊數字)']
SHAPE = ['力度標準差', '每小節力度標準差', '小節內力度標準差', '旋律−其他', '同時音 最高−最低', '同時音 最高−其他', '相鄰旋律音差(標準差)', '小節速度起伏(標準差 %)', '曲尾 2 小節放慢(%)', '拍速度起伏(標準差 %)']
ONLY = ['同時起音先後差 中位(ms)', '同時起音先後差 p90(ms)', '對到的音(佔真人)']

def boot(x, n=5000):
    x = np.asarray(x, float); x = x[~np.isnan(x)]
    if len(x) < 3: return np.nan, np.nan, np.nan
    i = np.random.default_rng(0).integers(0, len(x), (n, len(x))); m = x[i].mean(1)
    return x.mean(), *np.percentile(m, [2.5, 97.5])

def evaluate(hdir, systems, names=None, base=None):
    """systems: 名稱 → (目錄, 變體)。回傳 (每首結果, 跳過的歌)"""
    res = {}; skipped = []
    for f in names or sorted(x[:-5] for x in os.listdir(hdir) if x.endswith('.json')):
        preds = {}
        for n, (d, var) in systems.items():
            p = os.path.join(d, f + '.json')
            if os.path.exists(p):
                a = json.load(open(p)); preds[n] = (a['V'][var], a.get('beats'))
        if len(preds) < len(systems): skipped.append((f, '缺輸出')); continue
        r = song(json.load(open(os.path.join(hdir, f + '.json'))), preds)
        if r is None: skipped.append((f, '對到的音少於 200')); continue
        res[f] = r
    return res, skipped

def report(res, systems, base):
    n = list(systems); L = []; js = {'songs': len(res), 'summary': {}, 'paired': {}}
    col = lambda s, k: np.array([r[s].get(k, np.nan) for r in res.values()], float)
    f = lambda t: '—' if np.isnan(t[0]) else f'{t[0]:.3f} [{t[1]:.3f}, {t[2]:.3f}]'
    def table(title, keys, human):
        L.extend(['', f'### {title}', '', '| 指標 | ' + ' | '.join((['真人'] if human else []) + n) + ' |', '|---' * (1 + len(n) + human) + '|'])
        for k in keys:
            cells = []
            for s in (['真人'] if human else []) + n:
                b = boot(col(s, k)); js['summary'].setdefault(s, {})[k] = b; cells.append(f(b))
            L.append(f'| {k} | ' + ' | '.join(cells) + ' |')
    table('像不像真人(每首歌的相關,平均 [95% 信賴區間];越高越像)', CORR, False)
    table('起伏大小(越接近「真人」欄越好)', SHAPE, True)
    table('其他', ONLY, False)
    rel = boot(col('真人', '真人小節速度的可靠度(左右手各算一次的相關)')); js['summary']['真人']['速度可靠度'] = rel
    L.append(f'\n真人小節速度的量測可靠度(左右手各算一次的相關):{f(rel)}。')
    if len(n) > 1:
        L.extend(['', f'### 跟「{base}」逐首配對比較', '', '相關類:正 = 比較像真人。起伏類:「離真人的距離」差,負 = 比較接近真人。區間不含 0 才算有差。', '', '| 指標 | ' + ' | '.join(x for x in n if x != base) + ' |', '|---' * len(n) + '|'])
        for k in CORR + SHAPE:
            cells = []
            for s in n:
                if s == base: continue
                if k in CORR: d = col(s, k) - col(base, k); good = d > 0
                else: h = col('真人', k); d = abs(col(s, k) - h) - abs(col(base, k) - h); good = d < 0
                ok = ~np.isnan(d); b = boot(d); js['paired'].setdefault(s, {})[k] = [*b, float(good[ok].mean()) if ok.any() else None]
                cells.append('—' if not ok.any() else f'{b[0]:+.3f} [{b[1]:+.3f}, {b[2]:+.3f}],{good[ok].mean() * 100:.0f}% 的歌較好')
            L.append(f'| {k} | ' + ' | '.join(cells) + ' |')
    return '\n'.join(L), js

if __name__ == '__main__':
    a = sys.argv[1:]; opt = lambda k, d=None: a[a.index(k) + 1] if k in a else d
    sysd = {}
    for x in a[1:]:
        if x.startswith('--'): break
        n, d = x.split('=', 1); d, _, v = d.partition(':'); sysd[n] = (d, v or 'current')
    base = opt('--base', next(iter(sysd))); res, sk = evaluate(a[0], sysd)
    md, js = report(res, sysd, base); print(f'{len(res)} 首;跳過 {len(sk)} 首 {sk[:5]}'); print(md)
    if opt('--out'): open(opt('--out') + '.md', 'w').write(md); json.dump(dict(js, per_song=res), open(opt('--out') + '.json', 'w'), ensure_ascii=False)
