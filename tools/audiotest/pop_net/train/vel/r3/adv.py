"""round 8: critic as training signal. sample the train songs, let the note-level critic (cross-fitted by song) say which 32-note stretches sound human,
raise the likelihood of those and lower the rest, together with the human data. usage: adv.py base_tag out_tag rounds lam"""
import sys,pickle,numpy as np,torch
base,out,RD,LAM=sys.argv[1],sys.argv[2],int(sys.argv[3]),float(sys.argv[4]);A0=sys.argv;sys.argv=['x']
import smp,dec,gen3
from crit import *
from multiprocessing import Pool
s=open('/home/user/work/app/ncrit.py').read();exec(s[s.index('def F(N)'):s.index('def load')])
hum={l.split('\t')[0] for l in open('/mnt/project-files/human_eval/song_timing.tsv') if l.rstrip().endswith('真人速度')};ex={l.split()[0] for l in open('/mnt/project-files/human_eval/pop_exclude.txt') if l.strip() and l[0]!='#'}
RR=pickle.load(open('r3/dec32.pkl','rb'))['train'];T=[r for r in pickle.load(open('train.pkl','rb')) if r['name'] in hum and r['name'] not in ex and r['kind'] in('base','thinr','34','68','128')]
assert len(T)==len(RR);I=[i for i,r in enumerate(T) if r['kind']=='base'];T=[T[i] for i in I];D=[{**RR[i],'L':48,'ob':RR[i]['ob']} for i in I];del RR
def feat(r,v):
    top,_=topbot(r);N=[(int(round(q/3)),int(p),float(round(x)),bool(t and p>=60)) for q,p,x,t in zip(r['q'],r['p'],v,top)]
    o=sorted(range(len(N)),key=lambda i:N[i]);X,_=F(N);Z=np.empty_like(X);Z[o]=X;return Z       # back to array order
def gen(a):
    i,seed=a;torch.set_num_threads(1);u=smp.sample(NET,D[i],1.,seed);return u.astype(np.float32),feat(T[i],tov(T[i],D[i]['mu']+D[i]['sd']*u)).astype(np.float32),gen3.ctx(D[i],D[i]['mu'],D[i]['sd'],np.asarray(u,float))[0].astype(np.float32)
def hf(i):return feat(T[i],T[i]['v'].astype(float)).astype(np.float32)
NET=smp.net(base);n=len(D);print('songs',n,flush=True)
with Pool(4) as p:FH=p.map(hf,range(n),chunksize=4)
keys=('X','H','y','mu','sd','no','ob');HDt=[{k:d[k] for k in keys} for d in D];dec.prep(HDt);fold=np.random.default_rng(0).permutation(n)%4;VAL=dec.HD
Vd=[{k:d[k] for k in keys} for d in pickle.load(open('r3/dec32.pkl','rb'))['val']];dec.prep(Vd);rng=np.random.default_rng(1);torch.manual_seed(1)
for rd in range(RD):
    with Pool(4) as p:G=p.map(gen,[(i,1000*rd+i) for i in range(n)],chunksize=4)
    S=[]
    for k in range(4):
        tr=np.nonzero(fold!=k)[0];X=np.concatenate([G[i][1] for i in tr]+[FH[i] for i in tr]);y=np.r_[np.ones(sum(len(G[i][1]) for i in tr)),np.zeros(sum(len(FH[i]) for i in tr))];j=rng.choice(len(y),min(len(y),500000),replace=False)
        m=HG(max_iter=200,max_depth=6,learning_rate=.08,min_samples_leaf=100,l2_regularization=5,random_state=0).fit(X[j],y[j])
        for i in np.nonzero(fold==k)[0]:S.append((i,m.decision_function(G[i][1]),m.decision_function(FH[i])))
    print('round',rd,'train note AUC',round(AU(np.r_[np.ones(sum(len(a) for _,a,_ in S)),np.zeros(sum(len(b) for *_,b in S))],np.concatenate([a for _,a,_ in S]+[b for *_,b in S])),4),flush=True)
    SD=[None]*n
    for i,a,_ in S:
        d={**{k:D[i][k] for k in keys},'X':G[i][2],'y':D[i]['mu']+D[i]['sd']*G[i][0]};o=np.lexsort((-np.arange(len(a)),d['no']));w=np.convolve(-a[o],np.ones(32)/32,'same');dec.prep([d]);d['ta']=w;SD[i]=d
    al=np.concatenate([d['ta'] for d in SD]);
    for d in SD:d['ta']=torch.tensor(((d['ta']-al.mean())/al.std()).clip(-2,2),dtype=torch.float32)
    NET.train();opt=torch.optim.AdamW(NET.parameters(),3e-4,weight_decay=1e-2);torch.set_num_threads(4);C=192;w=np.array([len(d['tu']) for d in SD],float);w/=w.sum()
    for st in range(250):
        ix=rng.choice(n,24,p=w);tot=0
        for DD,adv in((HDt,0),(SD,1)):
            b=[(DD[i],int(rng.integers(0,max(1,len(DD[i]['tu'])-C)))) for i in ix];f=lambda k:torch.nn.utils.rnn.pad_sequence([d[k][a:a+C+32] for d,a in b],batch_first=True)
            mk=torch.nn.utils.rnn.pad_sequence([torch.ones(min(C+32,len(d['tu'])-a)) for d,a in b],batch_first=True);mk[:,:32]=0;o,_=NET(f('tX'),f('tH'));l=dec.nll(o,f('tu'),NET.K)
            tot=tot+(LAM*(l.clamp(max=4)*f('ta')*mk).sum()/mk.sum() if adv else (l*mk).sum()/mk.sum())
        opt.zero_grad();tot.backward();torch.nn.utils.clip_grad_norm_(NET.parameters(),1.);opt.step()
    NET.eval();torch.save(dict(cfg=NET.cfg,sd=NET.state_dict()),f'r3/{out}{rd+1}.pt');print('  val nll',dec.ev(NET,Vd).mean().round(4),flush=True);NET.eval()
