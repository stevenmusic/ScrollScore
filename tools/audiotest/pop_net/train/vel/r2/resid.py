import sys;sys.path[:0]=['/home/user/work/vel','/home/user/work/vel/r2','/home/user/work/vel/export']
from eval_gen import *;import ref;from features import simple_bars
from harm import FN
hum={l.split('\t')[0] for l in open('/mnt/project-files/human_eval/song_timing.tsv') if l.rstrip().endswith('真人速度')}
R=[r for r in pickle.load(open('val.pkl','rb')) if r['kind']=='base'];MU0,F=pickle.load(open('r2/val_probe.pkl','rb'))
I=[i for i,r in enumerate(R) if r['name'] in hum][:45];M=ref.Model('export/model.json')
def loo(e,g):  # leave-one-out group mean correlation: how much of e is shared by the group
    u,ix=np.unique(g,return_inverse=True);n=np.bincount(ix);s=np.bincount(ix,e);k=n[ix]>=3;m=(s[ix]-e)[k]/(n[ix][k]-1);return m,e[k]
def desc(E,lab):
    out={}
    for nm in('pos','role','posrole','pospitch','samebar','prev','mel1','chord'):
        a=[];b=[]
        for i in I:
            r=R[i];e=E[i];bar=r['ob'][r['no']];e=e-(np.bincount(bar,e)/np.maximum(1,np.bincount(bar)))[bar]
            top,bot=topbot(r);role=np.where(top&(r['p']>=60),0,np.where(bot&(r['p']<60),1,np.where(r['p']>=60,2,3)));pos=r['q']%48
            if nm in('mel1','prev','chord'):
                if nm=='mel1': k=np.flatnonzero(role==0)
                elif nm=='prev': k=np.flatnonzero(role==3)
                else: k=np.arange(len(e))
                if nm=='chord': j=k[:-1][r['no'][1:]==r['no'][:-1]];x,y=e[j],e[j+1]
                else: x,y=e[k[:-1]],e[k[1:]]
            elif nm=='samebar':
                S={};x=[];y=[]
                for b0 in np.unique(bar):
                    k=np.flatnonzero(bar==b0)
                    if len(k)>=6:S.setdefault(tuple(zip(pos[k],r['p'][k])),[]).append(k)
                for g in S.values():
                    for u,w in zip(g,g[1:]):x.append(e[u]);y.append(e[w])
                if not x: continue
                x,y=map(np.concatenate,(x,y))
            else: x,y=loo(e,{'pos':pos,'role':role,'posrole':pos*8+role,'pospitch':pos*128+r['p']}[nm])
            a.append(x);b.append(y)
        a,b=map(np.concatenate,(a,b));out[nm]=round(np.corrcoef(a,b)[0,1],3)
    print('%-8s'%lab,'sd',round(np.concatenate([E[i] for i in I]).std(),3),out,flush=True)
MU={};Z={}
for i in I:
    r=R[i];q=r['q'].tolist();p=r['p'].astype(int).tolist();mu,ls,z=ref.perform(M,q,p,r['bpm'],simple_bars(q),1.,1);MU[i]=np.array(mu);Z[i]=np.array(z)
print('mse',np.mean([((MU[i]-R[i]['y'])**2).mean() for i in I]))
desc({i:R[i]['y']-MU[i] for i in I},'human');desc({i:Z[i]-MU[i] for i in I},'sampler')
pickle.dump((I,MU,Z),open('r2/resid.pkl','wb'))
