import torch,json,base64,numpy as np
W='/home/user/work/timing/'
def Q(t):
    a=t.numpy();s=np.abs(a).reshape(len(a),-1).max(1)/127+1e-12;i=np.clip(np.round(a/s.reshape([-1]+[1]*(a.ndim-1))),-127,127).astype(np.int8);return dict(shape=list(a.shape),scale=[float('%.7g'%x) for x in s],b64=base64.b64encode(i.tobytes()).decode())
B=lambda t:[float('%.7g'%x) for x in t.numpy()]
N=[];np_=0
for sd_ in(0,1):
    sd,ch,dil=torch.load(W+f'a_m16_{sd_}.pt');d={}
    for a,b in [('i','i'),('o','o')]+[(f'c.{l}',f'c{l}') for l in range(len(dil))]+[(f'p.{l}',f'p{l}') for l in range(len(dil))]:d[b+'.w']=Q(sd[a+'.weight']);d[b+'.b']=B(sd[a+'.bias'])
    N.append(d);np_+=sum(x.numel() for x in sd.values())
from feata import FN as FA
json.dump(dict(kind='tcn',params=np_,data='Pop1K7 (CC BY 4.0)',channels=ch,dilations=list(dil),features=FA,nets=N),open(W+'export/tempo.json','w'))
from prepb import FN as FB
sd,_,h=torch.load(W+'h_Hfull80.pt');d={}
for a in 'abc':d[a+'.w']=Q(sd[a+'.weight']);d[a+'.b']=B(sd[a+'.bias'])
pn=sum(x.numel() for x in sd.values());json.dump(dict(kind='group mlp',params=pn,data='Pop1K7 (CC BY 4.0)',hidden=h,unit_ms=32,features=FB,nets=[d]),open(W+'export/async.json','w'));print('params',np_,pn)
