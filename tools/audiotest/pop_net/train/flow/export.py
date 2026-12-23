# export.py out.json "d+b" "B" : int8 (per output row) weights for flow.mjs
import torch,json,sys,base64,numpy as np
def q8(w):
    a=w.numpy();r=a.reshape(a.shape[0],-1);s=np.maximum(np.abs(r).max(1),1e-9)/127;return dict(b64=base64.b64encode(np.round(r/s[:,None]).astype(np.int8).tobytes()).decode(),shape=list(a.shape),scale=[float('%.4g'%v) for v in s])
f=lambda b:[float('%.4g'%v) for v in b.flatten().tolist()]
def net(t):
    s,c=torch.load(t);o={}
    for k,v in s.items():
        a,_,b=k.rpartition('.');a=a.replace('.','')
        if a=='g':o[{'weight_ih_l0':'ih','weight_hh_l0':'hh','bias_ih_l0':'bi','bias_hh_l0':'bh'}[b]]=q8(v) if b[0]=='w' else f(v)
        elif a=='o':o['o' if b=='weight' else 'ob']=q8(v) if b=='weight' else f(v)
        else:o[a+('.w' if b=='weight' else '.b')]=q8(v) if b=='weight' else f(v)
    return o,list(c[1])
if __name__=='__main__':
    T=[net(f'g_{t}.pt') for t in sys.argv[2].split('+')];O=[net(f'o_{t}.pt') for t in sys.argv[3].split('+')]
    J=dict(tempo=dict(dil=T[0][1],nets=[x[0] for x in T]),onset=dict(dil=O[0][1],nets=[x[0] for x in O]));json.dump(J,open(sys.argv[1],'w'),separators=(',',':'));import os;print(os.path.getsize(sys.argv[1])//1000,'kB')
