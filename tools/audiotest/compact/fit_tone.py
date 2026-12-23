# tone.mjs 印的 H/M 行(存成 tone.txt)→ index.html 的 compactToneFix:python3 fit_tone.py tone.txt
import sys, numpy as np
K=np.arange(21,109); D=[np.full((88,4),np.nan) for _ in (0,1)]
for l in open(sys.argv[1]):
  if l[0]!='M': continue
  h,k,v=l.split(); v=v.split(','); D[int(h[1])][int(k)-21]=[float(v[j])/10 if v[j] else np.nan for j in (0,1,6,7)]
def trend(y,W=9.):
  ok=np.isfinite(y); y=np.where(ok,y,0); w=ok*1.; T=np.zeros(88)
  for _ in range(7):
    for i in range(88):
      d=np.abs(K-K[i])/W; k=np.clip(1-d**3,0,1)**3*w; A=np.c_[np.ones(88),K-K[i]]
      T[i]=np.linalg.lstsq(A*np.sqrt(k)[:,None],y*np.sqrt(k),rcond=None)[0][0]
    r=y-T; s=max(1.5,np.median(np.abs(r[ok]))); w=np.clip(1-(r/(6*s))**2,0,1)**2*ok
  return T
soft=lambda x,d:np.sign(x)*np.maximum(np.abs(x)-d,0)
#      修幾成 不動的範圍 上限dB 從哪個鍵開始淡出(8 鍵)
P=[(.5,1.5,3,97),(.5,1.5,3.5,97),(.5,2.5,2.5,95),(.5,2.5,3,92)]
for p in (0,1):
  for j,(a,t,c,end) in enumerate(P):
    e=np.nan_to_num(D[p][:,j]-trend(D[p][:,j])); g=np.clip(-a*soft(e,t),-c,c)*np.clip((end+8-K)/8,0,1)
    if j==1: g*=np.clip((K-44)/6,0,1)   # 左右寬度:低音 250 Hz 以下本來就收窄,不動
    g=np.round(g*2)/2
    if p==0: g[39]=0                    # C4 不踩踏板是音量基準
    print('踏板',p,('亮度','左右','1.5 秒','3.5 秒')[j],'離鄰鍵 >3 dB:',int((abs(e)>3).sum()),'→',int((abs(e+g)>3).sum()),' std %.2f → %.2f'%(e.std(),(e+g).std()),file=sys.stderr)
    print('  "'+''.join(chr(109+int(x*2)) for x in g)+'",')
