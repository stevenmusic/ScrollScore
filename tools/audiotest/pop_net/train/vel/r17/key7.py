"""write the second-pass tables (songs outside xa/xb only) and the re-cleaned humans of xa/xb: r17/hvx2.pkl ; also: is the per-key gain the same an octave higher (musical) or not (transcriber)?"""
exec(open('r17/key6.py').read().split("s2=ml(T")[0].split("a,b,c=[sdk")[0]+"\ndef ml"+open('r17/key6.py').read().split("def ml")[1].split("s2=ml(T")[0])
from scipy.stats import norm,rankdata
t={u:ml(T,lambda d,u=u:1. if src(d[0])==u else .2,100) for u in(1,2,3,4)};pickle.dump(t,open('r17/keygain_T.pkl','wb'))
g=t[2][1];q=np.arange(40,84);print('gain k vs k+12 corr %.2f, offset %.2f'%(np.corrcoef(g[q],g[q+12])[0,1],np.corrcoef(t[2][0][q],t[2][0][q+12])[0,1]))
pc=np.array([g[[p+12*o for o in range(3,8)]].mean() for p in range(12)]);print('pitch class mean',pc.round(3))
print({int(j):round(float(np.exp(g[j])),2) for j in range(40,92)})
H=pickle.load(open('r16/hvx.pkl','rb'));N={}
D=pickle.load(open('r16/valx.pkl','rb'))
for r in D:
    n=r['name']
    if n not in H:continue
    p=np.asarray(r['p']).astype(int);v=np.asarray(H[n],float);rr=np.random.default_rng(len(v)).random(len(v))-.5;z=norm.ppf((rankdata(v+rr)-.5)/len(v));A,G,_=t[src(n)];N[n]=64+8.5*(z-A[p])/np.exp(G[p])
print(len(N));pickle.dump(N,open('r17/hvx2.pkl','wb'))
