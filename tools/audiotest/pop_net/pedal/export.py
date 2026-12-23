"""python3 export.py model.pt H out.json:權重轉 int8(每個輸出通道一個比例),只留「放踏板」那一個輸出"""
import sys,json,base64,numpy as np,torch
S=torch.load(sys.argv[1]);H=int(sys.argv[2]);w={};b={}
for k,v in S.items():
    n,t=k.rsplit('.',1);n=n.replace('.','');v=v.numpy()
    if n=='o':v=v[:1]
    if t=='bias':b[n]=[float('%.6g'%x) for x in v]
    else:
        R=v.reshape(len(v),-1);s=np.abs(R).max(1)/127;q=np.round(R/s[:,None]).astype(np.int8)
        w[n]=dict(shape=list(v.shape),scale=[float('%.7g'%x) for x in s],b64=base64.b64encode(q.tobytes()).decode())
json.dump(dict(format='scrollscore-pedal-1',data='Pop1K7 (CC BY 4.0)',params=sum(v.numel() for v in S.values()),hidden=H,dilations=[1,2,4,8,16,1],w=w,bias=b),open(sys.argv[3],'w'),separators=(',',':'))
