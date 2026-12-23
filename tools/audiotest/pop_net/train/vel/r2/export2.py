# refit the residual sampler (with memory) for an exported model; usage: export2.py model.json out.json
import sys;sys.path[:0]=['/home/user/work/vel','/home/user/work/vel/r2','/home/user/work/vel/export']
import gen2,ref,json,pickle,numpy as np,math
from features import simple_bars
from rng import mulberry32,normal
hum={l.split('\t')[0] for l in open('/mnt/project-files/human_eval/song_timing.tsv') if l.rstrip().endswith('真人速度')};ex={l.split()[0] for l in open('/mnt/project-files/human_eval/pop_exclude.txt') if l.strip() and l[0]!='#'}
R=[r for r in pickle.load(open('val.pkl','rb')) if r['kind']=='base' and r['name'] in hum and r['name'] not in ex];M=ref.Model(sys.argv[1]);XY=[];K=[]
for r in R:
    q=r['q'].tolist();p=r['p'].astype(int).tolist();mu,ls,_=ref.perform(M,q,p,r['bpm'],simple_bars(q),0.,1);sd=np.exp(ls);K.append((mu,sd));u=((r['y']-mu)/sd).clip(-3.5,3.5).astype(float);XY.append((gen2.ctx(r,mu,sd,u)[0],u))
ar=gen2.fit(XY,ep=25);rd=lambda a:[[float('%.6g'%x) for x in y] for y in np.atleast_2d(a)]
J=json.load(open(sys.argv[1]));J['ar']=dict(mean=rd(ar.m)[0],std=rd(ar.s)[0],W1=rd(ar.W[0][0]),b1=rd(ar.W[0][1])[0],W2=rd(ar.W[1][0]),b2=rd(ar.W[1][1])[0]);json.dump(J,open(sys.argv[2],'w'),separators=(',',':'))
for k in('mean','std'):setattr(ar,k[0],np.array(J['ar'][k]))
ar.W=[(np.array(J['ar']['W1']),np.array(J['ar']['b1'])),(np.array(J['ar']['W2']),np.array(J['ar']['b2']))]
G=[]
for i in (5,20,40):
    r=R[i];q=r['q'].tolist();p=r['p'].astype(int).tolist();mu,sd=K[i];g=mulberry32(1)
    def step(x,_):f=ar(x.astype(float));return f[0]+math.exp(f[1])*.7*normal(g)
    _,u=gen2.ctx(r,mu,sd,None,step);no=r['no'].tolist();ob=r['ob'].tolist();nb=int(r['ob'].max())+1;C,B,Rm=ref.scales(no,ob,nb,mu);Re=ref.scales(no,ob,nb,(u*sd).tolist())[2];gc,gb=J['gain']
    G.append(dict(q=q,p=p,bpm=r['bpm'],bars=simple_bars(q),z=[gc*a+gb*b+c+d for a,b,c,d in zip(C,B,Rm,Re)]))
json.dump(G,open('r2/gold.json','w'))
