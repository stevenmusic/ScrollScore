# JS decoder vs Python on three validation songs, same random numbers. par3.py model.json tag
import sys;sys.path[:0]=['/home/user/work/vel','/home/user/work/vel/r2','/home/user/work/vel/r3','/home/user/work/vel/export']
import json,pickle,numpy as np,torch,subprocess,math,base64
import ref,types;sys.path.insert(0,'r9');import gen9 as gen3;dec=types.ModuleType('dec');exec(open('r3/dec.py').read().replace("HD=pickle.load(open('/home/user/work/vel/r3/dec32.pkl','rb'))",'HD=None'),dec.__dict__);dec.NX=44;from features import simple_bars,song_features;from rng import mulberry32
J=json.load(open(sys.argv[1]));M=ref.Model(sys.argv[1]);dec.HD=96
c=torch.load(sys.argv[2]+'.pt');sys.path.insert(0,'r17');_a=sys.argv;import att3 as att;n=att.ADec(**c['cfg']);sd={};q=np.frombuffer(base64.b64decode(J['dec']['int8']),np.int8);f=np.frombuffer(base64.b64decode(J['dec']['float32']),'<f4')
for t in J['dec']['tensors']:
    k=int(np.prod(t['shape']));sd[t['name']]=torch.tensor((q[t['offset']:t['offset']+k].reshape(t['shape'])*f[t['scale']:t['scale']+t['shape'][0]][:,None]) if t['dtype']=='int8' else f[t['offset']:t['offset']+k].copy()).float()
n.load_state_dict(sd,strict=False);n.double().eval();K=n.K
R=[r for r in pickle.load(open('val.pkl','rb')) if r['kind']=='base'][3:30:9];G=[]
for r in R:
    qq=r['q'].tolist();p=r['p'].astype(int).tolist();b=simple_bars(qq);F=song_features(qq,p,r['bpm'],b);H=[];o=M.lin
    def lin(nm,x):
        y=o(nm,x)
        if nm=='h1':H.append(np.maximum(y,0))
        return y
    M.lin=lin;mu,ls=M.forward(*F);M.lin=o;h=torch.tensor(H[0]).double()
    dd=dict(r,y=np.zeros(len(p)),mu=np.zeros(len(p)),sd=np.ones(len(p)),ob=np.asarray(r['ob']),no=np.asarray(r['no']),q=np.asarray(r['q']),p=np.asarray(r['p']),kind='base');att.prepP([dd]);N_=len(p);oo=np.lexsort((-np.arange(N_),dd['no']));inv=np.empty(N_,int);inv[oo]=np.arange(N_);PP=dd['tP'][None].double();II=dd['tI'].long();U=torch.zeros(1,N_).double()
    with torch.no_grad():NN,FF=n.keys(h[torch.tensor(oo)][None],PP)
    JC=att.cop(PP[0].numpy(),48);mus=np.asarray(mu,float).ravel()[oo];lss=np.asarray(ls,float).ravel()[oo]
    g=mulberry32(1);st=[None];n.z=torch.tensor([[math.sqrt(-2*math.log(1-g()))*math.cos(2*math.pi*g()) for _ in range(n.zd)]]).double()
    def step(x,i):
        j=int(inv[i]);J_=torch.cat([II[j].clamp(min=0),torch.tensor([j])]);kk=len(J_);mm=n.mem(FF[:,J_],PP[:,J_],U[:,J_],torch.arange(kk-1)[None,None],(II[j]>=0).double()[None,None]);y,st[0]=n.head(torch.tensor(x)[None,None].double(),NN[:,j:j+1],mm,st[0]);y=y[0,0].numpy();jj=[q_ for q_ in range(5) if JC[j][q_]>=0] if J['dec'].get('copy') else [];yy=lambda q_:mus[q_]+np.exp(lss[q_])*float(U[0,q_]);si=math.exp(lss[j]);LW=np.r_[y[:K],[y[3*K+q_] for q_ in jj]];ME=np.r_[y[K:2*K],[(yy(JC[j][q_])-mus[j])/si for q_ in jj]];SG=np.r_[np.exp(y[2*K:3*K].clip(-3.5,1.5)),[math.exp(min(0,max(-4,float(n.cw[q_]))))/si for q_ in jj]];w=np.exp(LW-LW.max());w/=w.sum();m=(w*ME).sum();u=g();k=0
        while k<len(w)-1 and u>=w[k]:u-=w[k];k+=1
        z=math.sqrt(-2*math.log(1-g()));z*=math.cos(2*math.pi*g());v=max(-3.5,min(3.5,m+.7*(ME[k]-m+SG[k]*max(-2.5,min(2.5,z)))));U[0,j]=v;return v
    with torch.no_grad():_,u=gen3.ctx(dict(r,L=48,ob=F[-1] if False else r['ob']),mu,np.exp(ls),None,step)
    G.append(dict(q=qq,p=p,bpm=r['bpm'],bars=b,u=u.tolist()))
json.dump(G,open('r18/gold.json','w'))
print(subprocess.run(['node','--input-type=module','-e','''import{loadModel,perform}from"/home/user/work/vel/r18/velmodel.mjs";import fs from"fs";const M=loadModel(JSON.parse(fs.readFileSync(process.argv[1])));for(const s of JSON.parse(fs.readFileSync("r18/gold.json"))){const t=performance.now(),r=perform(M,s.q,s.p,s.bpm,s.bars,.7,1),d=[...r.u].map((x,i)=>Math.abs(x-s.u[i]));console.log("notes",s.q.length,"max diff",Math.max(...d).toExponential(2),"ms",Math.round(performance.now()-t))}''',sys.argv[1]],capture_output=True,text=True))
