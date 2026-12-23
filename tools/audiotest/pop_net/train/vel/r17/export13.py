# put a decoder into an exported model: export3.py model.json tag out.json
import sys;sys.path[:0]=['/home/user/work/vel','/home/user/work/vel/r2','/home/user/work/vel/r3']
import json,torch,numpy as np,base64
J=json.load(open(sys.argv[1]));c=torch.load(sys.argv[2]+'.pt');Q=[];F=[];T=[];nq=nf=0
for k,v in c['sd'].items():
    if k in('Di','Do'):continue
    w=v.numpy().astype(np.float32)
    if w.ndim==2:
        s=(np.maximum(np.abs(w).max(1),1e-8)/127).astype(np.float32);q=np.clip(np.round(w/s[:,None]),-127,127).astype(np.int8);T.append(dict(name=k,dtype='int8',shape=list(w.shape),offset=nq,scale=nf));Q.append(q.ravel());F.append(s);nq+=q.size;nf+=len(s)
    else:T.append(dict(name=k,dtype='float32',shape=list(w.shape),offset=nf));F.append(w.ravel());nf+=w.size
J.pop('ar',None);J['dec']=dict(tag=sys.argv[2],K=c['cfg']['K'],h=c['cfg']['h'],tensors=T,int8=base64.b64encode(np.concatenate(Q).tobytes()).decode(),float32=base64.b64encode(np.concatenate(F).astype('<f4').tobytes()).decode())
J['dec']['copy']=int('cw' in c['sd']);J['dec']['bias']=json.loads(sys.argv[4]) if len(sys.argv)>4 else [0,0,0,0];json.dump(J,open(sys.argv[3],'w'),separators=(',',':'));print('int8',nq,'float',nf,'kB',len(json.dumps(J))//1000)
