import sys;from nnv import *;import roll as LA,judge;from roll import *
import multiprocessing as mp,torch;torch.set_num_threads(1)
tr,dv,vs=data(0);Ks={'dv':dv,'vs':vs}
def pick(S,M,N=32,b=.8):
    f=lambda x:judge.sm(x,1)-judge.sm(judge.sm(x,1),8);Z=S-np.median(S,1,keepdims=True);m=M-np.median(M);c=[np.corrcoef(f(z),f(m))[0,1] for z in Z[:N]];return m+b*(Z[np.argmax(c)]-m)
def job(a):
    tags,mode,st=a;nets=[LA.load(t) for t in tags.split('+')];out=[]
    for j,k in enumerate(Ks[st]):
        V=k['V'] if mode=='human' else knotV(k) if mode=='nn' else k['V']*0
        S,M=LA.roll(nets,k,1.,32,j,V);y=pick(S,M);out.append((judge.corr(y,k),judge.corr(M,k),judge.feats(y,k),judge.shape(y,k)))
    H=[judge.feats(k['y'],k) for k in Ks[st]];return tags,mode,st,np.nanmean([o[0] for o in out],0),np.nanmean([o[1] for o in out],0),judge.auc(H,[o[2] for o in out],2),np.mean([o[3] for o in out],0)
if __name__=='__main__':
    J=[(t,m,s) for t in sys.argv[1:] for m in('human','nn') for s in('dv','vs')]
    with mp.Pool(2) as P:
        for r in P.imap(job,J):print(*r[:3],'pick r %.3f/%.3f  mean r %.3f/%.3f AUC %.3f'%(*r[3],*r[4],r[5]),r[6].round(1),flush=True)
