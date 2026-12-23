#!/usr/bin/env python3
"""產生固定的流行曲目清單(已經產生好放在 repo;平常不用跑,約 5~8 分鐘)。規則完全不看 App 的結果。
用法:python3 make_lists.py <run.py 的資料目錄>/pop_midi <輸出目錄>
  pop_test.txt      int(md5("src_00X_編號"),16) % 10 == 0;第二欄 = 真人速度 / 固定拍
  pop_exclude.txt   旋律跟某首測試曲相近的其他歌(可能是同一首歌的另一個翻彈),訓練時也要排除
  song_timing.tsv   全部的歌:bpm、固定格程度、分類
固定拍:只用起音秒數,找一個整首不變的十六分格(八分、三十二分也試),起音相位的向量長 > 0.6 就算。真人彈的速度會飄,整首疊起來相位會散掉。
相近:半拍一格的旋律音名(C4 以上最高音),24 拍一窗,12 個調都比;最像的 3 窗平均 ≥ 0.80,或 ≥ 0.72 而且兩成以上的窗 > 0.6。"""
import hashlib, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import pop_cover_to_xml as pc
W = 48
key = lambda n: (n[:7], int(n[8:]))
is_test = lambda n: int(hashlib.md5(n.encode()).hexdigest(), 16) % 10 == 0

def load(f):
    notes, _, bpm, b2s = pc.load(str(f)); u = np.unique(np.round([float(b2s(n[0])) for n in notes], 3)); grid = 0.0
    for m in (1, 2, .5):
        f0 = bpm * m * 4 / 60
        if 3 < f0 < 14: grid = max(grid, float(np.abs(np.exp(2j * np.pi * np.outer(np.arange(f0 * .97, f0 * 1.03, .12 / (u[-1] - u[0])), u)).mean(1)).max()))
    top = {}
    for b, p, *_ in notes: h = round(float(b) * 4) // 2; top[h] = max(top.get(h, 0), p)
    M = np.zeros((max(top) + 1, 12), np.float32)
    for h, p in top.items():
        if p >= 60: M[h, p % 12] = 1
    return f.stem, bpm, grid, M

def windows(M, hop):
    X = np.stack([np.pad(M[i:i + W], ((0, W - len(M[i:i + W])), (0, 0))) for i in range(0, max(1, len(M) - W + 1), hop)]); return X[X.sum((1, 2)) >= 16]
def unit(X): X = X.reshape(len(X), W * 12); return X / np.maximum(np.linalg.norm(X, axis=1, keepdims=True), 1e-6)

if __name__ == '__main__':
    src, out = Path(sys.argv[1]), Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor() as ex: S = sorted(ex.map(load, sorted(src.glob('*.mid')), chunksize=20), key=lambda s: key(s[0]))
    lab = {n: '固定拍' if g > 0.6 else '真人速度' for n, _, g, _ in S}; test = [s for s in S if is_test(s[0])]
    (out / 'song_timing.tsv').write_text('# 曲目\tbpm\t固定格程度(0~1)\t分類\n' + ''.join(f'{n}\t{b}\t{g:.2f}\t{lab[n]}\n' for n, b, g, _ in S), encoding='utf8')
    (out / 'pop_test.txt').write_text('# 固定測試曲:不能用在訓練、驗證、挑模型或調參數(規則見 make_lists.py)\n' + ''.join(f'{s[0]}\t{lab[s[0]]}\n' for s in test), encoding='utf8')
    D = [unit(windows(M, 1)) for *_, M in S]; near = {}
    for tn, _, _, M in test:
        q = windows(M, 24)
        if not len(q): continue
        Q = np.concatenate([unit(np.roll(q, r, 2)) for r in range(12)])
        for (n, *_), d in zip(S, D):
            if is_test(n) or not len(d): continue
            b = (Q @ d.T).max(1).reshape(12, -1).max(0); s = float(np.sort(b)[-3:].mean()); r = float(np.mean(b > .6))
            if (s >= .80 or (s >= .72 and r >= .2)) and s > near.get(n, (0,))[0]: near[n] = (s, r, tn)
    (out / 'pop_exclude.txt').write_text('# 不是測試曲,但旋律跟某首測試曲相近(可能是同一首歌的另一個翻彈):訓練時也要排除\n# 曲目\t相近的測試曲\t最像 3 段的平均相似度\t相似度 > 0.6 的段落比例\n' + ''.join(f'{n}\t{near[n][2]}\t{near[n][0]:.2f}\t{near[n][1]:.2f}\n' for n in sorted(near, key=key)), encoding='utf8')
    print(len(test), '首測試曲;', len(near), '首排除;固定拍', sum(v == '固定拍' for v in lab.values()), '/', len(S))
