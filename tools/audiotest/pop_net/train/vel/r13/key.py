"""per-key loudness offsets of the transcriber (same for every song), from 607 training songs: residual after the mean network, minus its smooth trend over pitch"""
import sys;sys.argv=['x'];exec(open('/home/user/work/vel/r12/res.py').read().split("if __name__")[0])
torch.set_num_threads(4);MT=pred('r12/ck_F2.pt',TR);sd=[np.std(r['v'].astype(float)) for r in TR];off=np.zeros(128)
P=np.concatenate([np.asarray(r['p']).astype(int) for r in TR]);S=np.repeat(sd,[len(r['p']) for r in TR]);e=np.concatenate([r['y']-m for r,m in zip(TR,MT)])*S;SRC=np.concatenate([np.full(len(r['p']),int(r['name'].split('_')[1])) for r in TR]);n=np.bincount(P,minlength=128)
raw=lambda m:np.bincount(P[m],e[m],128)/(np.bincount(P[m],minlength=128)+60)
a=raw(P>0);k=np.arange(128);W=np.exp(-.5*((k[:,None]-k)/5)**2)*np.sqrt(n);tr=(W@a)/np.maximum(W.sum(1),1e-9);off=a-tr
ok=(k>=33)&(k<=93);print('sd of offsets',off[ok].std().round(2),'raw sd of songs',np.mean(sd).round(2))
g=[s for s in np.unique(SRC) if (SRC==s).sum()>60000];print('same table in every source? corr between sources:',np.corrcoef([raw(SRC==s)[ok] for s in g]).round(2).tolist(),g)
for q in((0,45),(45,60),(60,128)):
    v=np.concatenate([r['v'] for r in TR]);m=(v>=q[0])&(v<q[1]);print('velocity',q,'corr with table',np.corrcoef(raw(m)[ok],off[ok])[0,1].round(2))
np.save('r13/key.npy',off)
