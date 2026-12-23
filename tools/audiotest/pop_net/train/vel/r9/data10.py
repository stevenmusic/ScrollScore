# targets = per-song Gaussianised velocity (removes the transcriber's ceiling at ~78-84). S6 mean/sd/hidden for train + val songs (human tempo), plus the 24 memory inputs of gen2 -> r9/decp.pkl
import sys;sys.path[:0]=['/home/user/work/vel','/home/user/work/vel/r2','/home/user/work/vel/r3']
from eval_gen import *;sys.path.insert(0,'/home/user/work/vel/r9');import gen9 as gen3
from multiprocessing import Pool
from scipy.stats import norm,rankdata
hum={l.split('\t')[0] for l in open('/mnt/project-files/human_eval/song_timing.tsv') if l.rstrip().endswith('真人速度')};ex={l.split()[0] for l in open('/mnt/project-files/human_eval/pop_exclude.txt') if l.strip() and l[0]!='#'}
def one(a):
    r,mu,sd=a;u=((r['y']-mu)/sd).clip(-3.5,3.5).astype(float);return gen3.ctx(r,mu,sd,u)[0]
def hid(net,R):
    H=[];net.h1.register_forward_hook(lambda m,i,o:H.append(torch.relu(o).detach().numpy().astype(np.float32)));out=[]
    with torch.no_grad():
        for r in R:H.clear();y=net(collate([r])).numpy();out.append((y[:,0].astype(float),np.exp(y[:,1].clip(-3,2)).astype(float),H[0]))
    return out
if __name__=='__main__':
    net=load('S6');D={}
    for f in('val','train'):
        R=[r for r in pickle.load(open(f+'.pkl','rb')) if r['name'] in hum and r['name'] not in ex and r['kind'] in(('base',) if f=='val' else ('base','thinr','34','68','128'))];P=hid(net,R);g=np.random.default_rng(1)
        for r in R:n=len(r['v']);r['y']=norm.ppf((rankdata(r['v']+g.random(n)-.5)-.5)/n)
        with Pool(4) as p:X=p.map(one,[(r,m,s) for r,(m,s,_) in zip(R,P)],chunksize=4)
        D[f]=[dict(name=r['name'],kind=r['kind'],X=x,H=h,mu=m,sd=s,y=r['y'],no=r['no'],ob=r['ob'],q=r['q'],p=r['p']) for r,x,(m,s,h) in zip(R,X,P)]
        z=np.concatenate([(d['y']-d['mu'])/d['sd'] for d in D[f]]);print(f,len(R),len(z),'mse',np.mean([((d['y']-d['mu'])**2).mean() for d in D[f]]),'u sd',z.std(),flush=True);del R
    pickle.dump(D,open('r9/decp.pkl','wb'),protocol=5)

    pickle.dump(D['val'],open('r9/dvalp.pkl','wb'))
