"""how much of each scale of the line is shared with the real player of the same song"""
import sys;sys.argv0=sys.argv[:];exec(open('/home/user/work/app/dirm.py').read().split("if __name__")[0]);LB=sys.argv0[1:]
L=[n for n in L if all(os.path.exists(f'/home/user/work/app/nn/{l}/{n}.json') for l in LB)];print(len(L),'songs')
def sc(t,v):
    f=lambda w:(lambda W:(W@v)/W.sum(1))(np.exp(-.5*((t[:,None]-t[None])/w)**2))
    a,b,c=f(4),f(16),f(64);return dict(note=v-a,swell=a-b,phrase=b-c,section=c)
for h in('mel','acc'):
    print(h,'corr with the human / size relative to the human  note swell phrase section')
    for l in LB:
        R=[]
        for n in L:
            X=line(pr(l,n),h)
            if len(X)<60:continue
            A,B=sc(X[:,0],X[:,2]),sc(X[:,0],X[:,3]);R.append([np.corrcoef(A[k],B[k])[0,1] for k in A]+[A[k].std()/B[k].std() for k in A])
        print('%-8s'%l,*['%6.2f'%x for x in np.nanmedian(R,0)],flush=True)
