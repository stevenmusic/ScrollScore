"""is the loudness of a line directed (swells along the phrase) or jumping from note to note? dirm.py label..."""
import sys;LB0=sys.argv[1:];sys.argv=['x','xa.txt'];sys.path.insert(0,'.')
src=open('/home/user/ScrollScore/tools/audiotest/pop_net/train/app/crit19.py').read().split('def one(a)')[0];exec(src)
LB=LB0
def line(X,hand):   # (t in 16ths, velocity, pitch) of one line, one note per onset
    d={}
    for s,p,v,r,h in X:
        if hand=='mel' and r or hand=='acc' and not r and p<60:
            if s not in d or (p>d[s][1] if hand=='mel' else p<d[s][1]):d[s]=(s,p,v,h)
    return np.array([d[s] for s in sorted(d)],float)
def met(t,p,v,runs=8):
    ok=np.diff(t)<=runs;D=np.diff(v);a,b=D[:-1],D[1:];k=ok[:-1]&ok[1:]
    if k.sum()<20:return None
    a,b=a[k],b[k];W=np.exp(-.5*((t[:,None]-t[None])/4)**2);S=(W@v)/W.sum(1);W2=np.exp(-.5*((t[:,None]-t[None])/16)**2);S2=(W2@v)/W2.sum(1);dp=np.diff(p)[ok];Do=D[ok]
    return dict(sd=v.std(),step=np.abs(Do).mean(),big=(np.abs(Do)>10).mean(),zig=((a*b<0)&(np.minimum(abs(a),abs(b))>4)).mean(),ac=np.corrcoef(a,b)[0,1],jit=(v-S).std(),swell=(S-S2).std(),long=S2.std(),ratio=(S-S2).std()/(v-S).std(),pit=np.corrcoef(dp,Do)[0,1])
def pr(a,n):
    A=ld(a,n);k0=min(s for s,_ in KV[n]);best=max(range(-32,33),key=lambda o:sum((s+o,p) in KV[n] for s,p,_,_ in A[:200]));return [(s,p,v,r,KV[n][(s+best,p)]) for s,p,v,r in A if (s+best,p) in KV[n]]
if __name__=='__main__':
    L=[n for n in L if all(os.path.exists(f'/home/user/work/app/nn/{l}/{n}.json') for l in LB)];print(LB,L[:2]);print(len(L),'songs')
    for h in('mel','acc'):
        T={}
        for l in LB:
            for n in L:
                X=line(pr(l,n),h)
                if len(X)<30:continue
                T.setdefault(l,[]).append(met(X[:,0],X[:,1],X[:,2]))
                if l==LB[0]:T.setdefault('human',[]).append(met(X[:,0],X[:,1],X[:,3]))
        print(h);K=list(next(x for x in T['human'] if x));print(' '*10,*['%6s'%k for k in K])
        for l in T:R=[x for x in T[l] if x];print('%-10s'%l,*['%6.2f'%np.nanmedian([x[k] for x in R]) for k in K])
