import json,numpy as np,pickle
Z={};[Z.update({int(k):np.array(v) for k,v in json.load(open(f'/home/user/work/t2/nz{j}.json')).items()}) for j in(0,1)]
D={o['i']:o for o in pickle.load(open('/home/user/work/t2/d.pkl','rb'))}
def beatV(i,z=None):
    o=D[i];z=Z[i] if z is None else z;z=(z-z.mean())/(z.std()+1e-6);nb=o['nb'];b=np.minimum(o['q']//12,nb-1);V=np.zeros((nb,3),np.float32);p=o['p']
    for k in range(nb):
        j=np.nonzero(b==k)[0]
        if len(j):V[k]=(z[j].mean(),z[j[p[j].argmax()]],z[j[p[j].argmin()]])
        elif k:V[k]=V[k-1]
    return V
def knotV(k):V=beatV(k['i']);return (V[k['ix']]+V[k['ix']+1])/2
def onsetV(i):
    o=D[i];from onf import onset,FN;SF=[FN.index(k) for k in('vel','vtop','dv','z_beat')];return onset({**o,'v':Z[i]})[1][:,SF].astype(np.float32)
