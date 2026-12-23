# keys.tsv(samples.mjs)→ index.html 的 compactKeys:python3 fit_keys.py keys.tsv
import sys, numpy as np
rows=[l.rstrip("\n").split("\t") for l in open(sys.argv[1])]; H=rows[0]
D={p:{f:[float(r[H.index(f)]) for r in rows[1:] if r[1]==str(p)] for f in ("kl","h1","h2")} for p in (0,1)}
K=np.arange(21,109)
def trend(y,W=9.):
  w=np.ones(88);T=y.copy()
  for _ in range(6):
    for i in range(88):
      d=np.abs(K-K[i])/W;k=np.clip(1-d**3,0,1)**3*w
      A=np.c_[np.ones(88),K-K[i]];T[i]=np.linalg.lstsq(A*np.sqrt(k)[:,None],y*np.sqrt(k),rcond=None)[0][0]
    r=y-T;s=max(1.5,np.median(np.abs(r)));w=np.clip(1-(r/(6*s))**2,0,1)**2
  return T
soft=lambda x,d:np.sign(x)*np.maximum(np.abs(x)-d,0)
out={}
for p in (0,1):
  v={k:np.array(D[p][k]) for k in D[p]};assert all(len(x)==88 for x in v.values())
  e={k:v[k]-trend(v[k]) for k in v}
  g0=np.clip(-.4*soft(e['kl'],1),-4,4)
  f=np.clip((K-36)/6,0,1); g1=np.clip(-.65*soft(e['h1'],1.5)-g0,-5,5)*f*np.clip((107-K)/4,0,1)
  f2=np.clip((K-28)/6,0,1)*np.clip((88-K)/8,0,1); g2=np.clip(-.4*soft(e['h2'],3),-3,3)*f2
  G=np.round(np.c_[g0,g1,g2]*2)/2+0.
  if p==0: G[39]=0
  out[p]=G
  for i in range(88):
    if max(abs(e['kl'][i]),0)>3: print(p,K[i],'kl %.1f h1 %.1f h2 %.1f'%(e['kl'][i],e['h1'][i],e['h2'][i]),G[i])
  print('std kl',e['kl'].std(),'h1',e['h1'][19:].std())
f=lambda x:('%g'%x)
for p in (0,1): print('  ['+',\n   '.join('['+','.join(f(x) for x in out[p][:,j])+']' for j in range(3))+']')
