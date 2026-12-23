import pickle,numpy as np,torch,time,sys,json,argparse
torch.set_num_threads(2);sys.path.insert(0,'/home/user/work/vel')
from net import *;from common import *
P=argparse.ArgumentParser();P.add_argument('--tag');P.add_argument('--arch',default='gru');P.add_argument('--ep',type=int,default=12);P.add_argument('--sub',type=float,default=1.);P.add_argument('--lr',type=float,default=3e-3)
for k,v in dict(ne=48,d=96,h=64,att=0,head=64,bs=12,deep=0).items():P.add_argument('--'+k,type=int,default=v)
P.add_argument('--drop',type=float,default=.1);P.add_argument('--aug',type=int,default=1);P.add_argument('--wb',type=float,default=.5);P.add_argument('--wd',type=float,default=1e-2);P.add_argument('--seed',type=int,default=0);P.add_argument('--maxmin',type=float,default=200);P.add_argument('--loss',default='nll');P.add_argument('--teach',default='');P.add_argument('--lam',type=float,default=1.)
P.add_argument('--mode',default='all');P.add_argument('--grid',type=float,default=1.);P.add_argument('--init',default='');P.add_argument('--pct',type=float,default=.15);P.add_argument('--th',type=int,default=1);a=P.parse_args();torch.set_num_threads(a.th);torch.manual_seed(a.seed);rng=np.random.default_rng(a.seed)
TR=pickle.load(open('train.pkl' if a.mode=='grid' else 'r13/train.pkl','rb'));VA=pickle.load(open('r13/val.pkl','rb'))
if a.teach:
    for r,t in zip(TR,pickle.load(open(a.teach,'rb'))):r['t']=t
ex={l.split()[0] for l in open('/mnt/project-files/human_eval/pop_exclude.txt') if l.strip() and l[0]!='#'}
hum={l.split('\t')[0] for l in open('/mnt/project-files/human_eval/song_timing.tsv') if l.rstrip().endswith('真人速度')}
import hashlib
FO=lambda n:int(hashlib.md5(('x15'+n).encode()).hexdigest(),16)%4
if a.mode=='grid':OK=lambda n:n not in hum
elif a.mode=='all':OK=lambda n:n in hum
else:OK=lambda n:n in hum and FO(n)!=int(a.mode)      # held out: fold a.mode
TR=[r for r in TR if r['name'] not in ex and OK(r['name'])];VA=[r for r in VA if r['name'] not in ex]
names=sorted({r['name'] for r in TR});keep=set(rng.permutation(names)[:int(a.sub*len(names))]);G={}
for r in TR:
    if r['name'] in keep:G.setdefault(r['name'],[]).append(r)
del TR;VB=[r for r in VA if r['kind']=='base' and r['name'] in hum];VG=[r for r in VA if r['kind']=='base' and r['name'] not in hum]
net=Net(a.arch,a.ne,a.d,a.h,a.att,a.drop,head=a.head,deep=a.deep)
al=[r for g in G.values() for r in g]
for k,c in(('n','N'),('o','O'),('b','A')):
    X=np.concatenate([r[c][::3] for r in al]);getattr(net,k+'m').copy_(torch.tensor(X.mean(0)));getattr(net,k+'s').copy_(torch.tensor(np.maximum(X.std(0),.05)))
if a.init: net.load_state_dict(torch.load(a.init)['sd'])
nhum=sum(n in hum for n in G);print('human',nhum,'val human/grid',len(VB),len(VG));print(a,'songs',len(G),'params',sum(p.numel() for p in net.parameters()),flush=True)
opt=torch.optim.AdamW(net.parameters(),a.lr,weight_decay=a.wd,betas=(.9,.98));per=len(G);steps=a.ep*(per//a.bs);sch=torch.optim.lr_scheduler.OneCycleLR(opt,a.lr,total_steps=steps+1,pct_start=a.pct,final_div_factor=100)
def pred(R,net):
    out=[];net.eval();o=np.argsort([len(r['O']) for r in R]);res=[None]*len(R)
    with torch.no_grad():
        for i in range(0,len(o),16):
            j=o[i:i+16];b=collate([R[k] for k in j]);y=net(b);z=torch.split(y,b['nn'])
            for k,x in zip(j,z):res[k]=x.numpy()
    net.train();return res
def ev(R,net):
    z=pred(R,net);t=table([corr(r,r['v'],x[:,0].astype(float)) for r,x in zip(R,z)],['bar','contour','within','all']);mse=np.mean([((x[:,0]-r['y'])**2).mean() for r,x in zip(R,z)]);return t,mse
best=1e9;t0=time.time();st=0;ema={k:v.clone() for k,v in net.state_dict().items()};en=Net(**net.cfg);e0=0;RS=f'r15/rs_{a.tag}.pt'
import os
if os.path.exists(RS):                                     # resume after a machine restart
    c=torch.load(RS,weights_only=False);net.load_state_dict(c['net']);opt.load_state_dict(c['opt']);sch.load_state_dict(c['sch']);ema=c['ema'];rng=c['rng'];st=c['st'];best=c['best'];e0=c['ep']+1;t0-=c['t'];print('resume at',e0,flush=True)
for ep in range(e0,a.ep):
    ch=[]
    for nm,g in G.items():
        
        w=np.array([2.5 if r['kind']=='base' else 1. for r in g]) if a.aug else np.array([float(r['kind']=='base') for r in g]);ch.append(g[rng.choice(len(g),p=w/w.sum())])
    o=np.argsort([len(r['O'])*(1+.15*rng.random()) for r in ch]);BT=[o[i:i+a.bs] for i in range(0,len(o)-a.bs+1,a.bs)];rng.shuffle(BT);ls=[]
    for j in BT:
        R=[ch[k] for k in j];b=collate(R,rng.integers(-6,6,len(R)));y=net(b);mu,s=y[:,0],y[:,1].clamp(-3,2);e=b['y']-mu
        if a.teach: ed=torch.from_numpy(np.concatenate([r['t'] for r in R]))-mu
        ln=(.5*(e/s.exp())**2+s).mean() if a.loss=='nll' else .5*(e**2).mean()
        if a.loss=='nll': ln=ln+.5*(e**2).mean()                # keeps the mean honest
        # error of the bar means (bar-level loudness), weighted by note count
        bi=b['ob'].new_zeros(b['O'].shape[0]*b['O'].shape[1]);bi[b['sel']]=b['ob'];nb=bi[b['no']];K=b['A'].shape[0]*b['A'].shape[1];be=seg_mean(e[:,None],nb,K)[:,0]
        l=ln+a.wb*(be**2).sum()/(be!=0).sum()
        if a.teach:
            bd=seg_mean(ed[:,None],nb,K)[:,0];l=l+a.lam*(.5*(ed**2).mean()+a.wb*(bd**2).sum()/(be!=0).sum())
        opt.zero_grad();l.backward();gn=torch.nn.utils.clip_grad_norm_(net.parameters(),1.);opt.step();(sch.step() if st<steps else None);ls.append((ln.item(),(e**2).mean().item()));st+=1
        dc=min(.998,st/(st+20.))
        with torch.no_grad():
            for k,v in net.state_dict().items():ema[k].lerp_(v,1-dc)
    en.load_state_dict(ema);t,m=ev(VB,en);print(f'ep {ep} {time.time()-t0:.0f}s train nll/mse',np.mean(ls,0).round(4),f'val mse {m:.4f}',t,flush=True)
    if 1: best=m;torch.save(dict(cfg=net.cfg,sd=ema,args=vars(a),mse=float(m),ep=ep),f'r15/ck_{a.tag}.pt')
    torch.save(dict(net=net.state_dict(),opt=opt.state_dict(),sch=sch.state_dict(),ema=ema,rng=rng,st=st,best=best,ep=ep,t=time.time()-t0),RS+'.tmp');os.replace(RS+'.tmp',RS)
    if time.time()-t0>a.maxmin*60: print('time stop');break
en.load_state_dict(torch.load(f'r15/ck_{a.tag}.pt')['sd'])
print('grid val',*ev(VG,en))
for k in('base','thin','34','68','crop8'):print(k,*ev([r for r in VA if r['kind']==k and r['name'] in hum],en))
print('DONE',best)
