import sys;sys.path.insert(0,'.');sys.path.insert(1,'export')
from eval_gen import *;import base64,shutil,hashlib
tag=sys.argv[1];TAU=float(sys.argv[2]);shutil.copy('features.py','export/features.py');c=torch.load(f'ck_{tag}.pt',weights_only=True);net=load(tag);cfg=c['cfg']
_x={l.split()[0] for l in open('/mnt/project-files/human_eval/pop_exclude.txt') if l.strip() and l[0]!='#'};_h={l.split('\t')[0] for l in open('/mnt/project-files/human_eval/song_timing.tsv') if l.rstrip().endswith('真人速度')}
R=[r for r in pickle.load(open('val.pkl','rb')) if r['kind']=='base' and r['name'] in _h and r['name'] not in _x];P=predict(net,R);MU=[a for a,_ in P];SD=[b for _,b in P];g=fit_gain(R,MU);XY=[]
for r,m,s in zip(R,MU,SD):
    u=((r['y']-m)/s).clip(-3.5,3.5);X,_=ctx_song(r,m,s,u);XY.append((X,u))
ar=ARNet().fit(XY);Q=[];F=[];T=[];nq=nf=0;sd={k:v.clone() for k,v in net.state_dict().items()}
rd=lambda a:[[float('%.6g'%x) for x in r] for r in np.atleast_2d(a)]
for k,v in net.state_dict().items():
    w=v.numpy().astype(np.float32)
    if w.ndim>=2 and k!='att.rel':
        s=np.maximum(np.abs(w).reshape(len(w),-1).max(1),1e-8)/127;s=s.astype(np.float32);q=np.clip(np.round(w/s.reshape((-1,)+(1,)*(w.ndim-1))),-127,127).astype(np.int8)
        T.append(dict(name=k,dtype='int8',shape=list(w.shape),offset=nq,scale=nf));Q.append(q.ravel());F.append(s);nq+=q.size;nf+=len(s);sd[k]=torch.tensor(q.astype(np.float32)*s.reshape((-1,)+(1,)*(w.ndim-1)))
    else: T.append(dict(name=k,dtype='float32',shape=list(w.shape),offset=nf));F.append(w.ravel());nf+=w.size
J=dict(format='scrollscore-velocity-1',source=tag,params=int(sum(p.numel() for p in net.parameters())),tau=TAU,gain=[float(x) for x in g[:2].round(4)],dilations={n:getattr(net,n).dil for n in('g1','g2','gb')},att=[net.att.h,net.att.k,net.att.R],
  ar=dict(mean=rd(ar.m)[0],std=rd(ar.s)[0],W1=rd(ar.W[0][0]),b1=rd(ar.W[0][1])[0],W2=rd(ar.W[1][0]),b2=rd(ar.W[1][1])[0]),tensors=T,int8=base64.b64encode(np.concatenate(Q).tobytes()).decode(),float32=base64.b64encode(np.concatenate(F).astype('<f4').tobytes()).decode())
json.dump(J,open('export/model.json','w'),separators=(',',':'));print('params',J['params'],'int8',nq,'float32',nf,'gain',g.round(3),'file kB',os.path.getsize('export/model.json')/1000 if 'os' in globals() else '')
qn=Net(**cfg);qn.load_state_dict(sd);qn.eval();P2=predict(qn,R)
print('quantisation: max |mu diff|',max(np.abs(a[0]-b[0]).max() for a,b in zip(P,P2)),'rms',np.sqrt(np.mean([((a[0]-b[0])**2).mean() for a,b in zip(P,P2)])));
for n,p in(('float',P),('int8',P2)): print(n,'val mse',np.mean([((a[0]-r['y'])**2).mean() for a,r in zip(p,R)]).round(5),table([corr(r,r['v'],a[0]) for a,r in zip(p,R)],CK))
import ref;from features import simple_bars,song_features
M=ref.Model('export/model.json');G=[]
o=sorted(range(len(R)),key=lambda i:len(R[i]['q']))
for i in(o[8],o[len(o)//4],o[len(o)//2]):
    r=R[i];q=r['q'].tolist();p=r['p'].astype(int).tolist();bars=simple_bars(q);bpm=round(r['bpm'],3);FE=song_features(q,p,bpm,bars);seed=12345;mu,ls,z=ref.perform(M,q,p,bpm,bars,TAU,seed,FE);d=lambda a:np.round(np.array(a,float),7).tolist()
    G.append(dict(name=r['name'],bpm=bpm,barLen=48,beatLen=12,bars=bars,q=q,p=p,humanV=r['v'].tolist(),noteFeat=d(FE[0]),onsetFeat=d(FE[1]),barFeat=d(FE[2]),mu=d(mu),logsigma=d(ls),tau=TAU,seed=seed,z=d(z)))
json.dump(dict(songs=G),open('export/golden.json','w'),separators=(',',':'))
