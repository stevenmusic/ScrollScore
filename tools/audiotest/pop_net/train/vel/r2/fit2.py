import sys;sys.path[:0]=['/home/user/work/vel','/home/user/work/vel/r2']
from eval_gen import *;import gen2
exec(open('r2/resid.py').read().split("MU={};Z={}")[0].split("R=[r for")[0].split("from harm")[0].replace('import ref;from features import simple_bars',''))
hum={l.split('\t')[0] for l in open('/mnt/project-files/human_eval/song_timing.tsv') if l.rstrip().endswith('真人速度')};ex={l.split()[0] for l in open('/mnt/project-files/human_eval/pop_exclude.txt') if l.strip() and l[0]!='#'}
R=[r for r in pickle.load(open('val.pkl','rb')) if r['kind']=='base' and r['name'] in hum and r['name'] not in ex];I=list(range(len(R)))
src=open('r2/resid.py').read();exec(src[src.index('def loo'):src.index('MU={};Z={}')])
P=predict(load('S6'),R);MU=[a for a,_ in P];SD=[b for _,b in P];print(len(R),flush=True);half=np.random.default_rng(0).permutation(len(R))%2
desc({i:R[i]['y']-MU[i] for i in I},'human');t=time.time();out={}
XYo=[];XYn=[]
for i in I:
    u=((R[i]['y']-MU[i])/SD[i]).clip(-3.5,3.5).astype(float);XYo.append((ctx_song(R[i],MU[i],SD[i],u)[0],u));XYn.append((gen2.ctx(R[i],MU[i],SD[i],u)[0],u))
print('ctx',time.time()-t,flush=True)
def nll(ar,i,XY):
    X,u=XY[i];h=np.tanh(((X-ar.m)/ar.s)@ar.W[0][0].T+ar.W[0][1]);f=h@ar.W[1][0].T+ar.W[1][1];return (.5*((u-f[:,0])/np.exp(f[:,1]))**2+f[:,1]).mean()
no,nn_=[],[]
for h in(0,1):
    fi=[i for i in I if half[i]!=h];te=[i for i in I if half[i]==h];ao=ARNet().fit([XYo[i] for i in fi],ep=12);an=gen2.fit([XYn[i] for i in fi],ep=12)
    no+=[nll(ao,i,XYo) for i in te];nn_+=[nll(an,i,XYn) for i in te]
    for i in te:
        for ta in(.7,1.):out.setdefault(('old',ta),{})[i]=sample_ar(R[i],MU[i],SD[i],ao,ta,i);out.setdefault(('new',ta),{})[i]=gen2.sample(R[i],MU[i],SD[i],an,ta,i)
    print('nll old',np.mean(no),'new',np.mean(nn_),time.time()-t,flush=True)
for k,z in out.items():desc({i:z[i]-MU[i] for i in I},k[0]+str(k[1]))
VAR={k[0]+str(k[1]):[z[i] for i in I] for k,z in out.items()};VAR['mean']=MU;report(R,VAR);pickle.dump((R,MU,SD,out),open('r2/fit2.pkl','wb'))
