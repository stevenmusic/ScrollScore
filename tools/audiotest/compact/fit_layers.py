# export.mjs 的輸出 → index.html 的 compactLayerFix、compactDamperFix:python3 fit_layers.py export.txt
# 每個字母 = 一層的 dB 修正(m = 0,每格 0.5 dB,l = −0.5、n = +0.5);一串 12 層,琴鍵 21 起
import sys, numpy as np
HI=[11,22,32,43,53,64,74,85,95,106,116,127]
L={0:np.full((88,11),np.nan),1:np.full((88,11),np.nan)}; D=np.full((88,12),np.nan)
for l in open(sys.argv[1],encoding='utf8'):
  p=l.split()
  if len(p)<3: continue
  k=int(p[1])-21
  if p[0] in('L0','L1'): L[int(p[0][1])][k]=[float(x)/10 if x else np.nan for x in p[2].split(',')]
  if p[0]=='D':
    for q in p[2:]:
      h,v=q.split(':')
      if v and int(h) in HI: D[k,HI.index(int(h))]=float(v)/10
soft=lambda x,d:np.sign(x)*np.maximum(np.abs(x)-d,0)
rnd=lambda C:np.round(C*2)/2+0.
enc=lambda C:[''.join(chr(109+int(round(x*2))) for x in r) for r in C]
show=lambda n,C:print(n+'"'+' '.join(enc(C))+'"')
for p in (0,1):
  J=np.nan_to_num(L[p]); c=np.c_[np.zeros(88),J.cumsum(1)]; c-=np.median(c,1)[:,None]   # 這個鍵由弱到強的曲線比鄰鍵平均高/低多少
  C=rnd(np.clip(-.7*soft(c,.5),-4,4))
  if p==0: C[39]=0   # C4 不踩踏板是整套音源的音量基準
  R=J+np.diff(C,axis=1); f=lambda x:'rms %.2f >1.5:%d >3:%d'%(np.sqrt((x**2).mean()),(abs(x)>1.5).sum(),(abs(x)>3).sum())
  print('踏板',p,'換層跳動',f(J),'→',f(R),' 曲線起伏',f(c),'→',f(c+C)); show('L%d '%p,C)
if np.isfinite(D).any():
  E=np.full_like(D,np.nan)
  for k in range(88):
    for j in range(12):
      if np.isnan(D[k,j]): continue
      n=[D[a,b] for a in range(max(0,k-5),min(88,k+6)) for b in range(max(0,j-1),min(12,j+2)) if a!=k and not np.isnan(D[a,b])]
      if len(n)>=6: E[k,j]=D[k,j]-np.median(n)
  E=np.nan_to_num(E); C=rnd(np.clip(-.7*soft(E,2),-7,3)); f=lambda x:'rms %.2f >4:%d'%(np.sqrt((x**2).mean()),(abs(x)>4).sum())
  print('制音器聲 跟鄰鍵差',f(E),'→',f(E+C)); show('D ',C)
