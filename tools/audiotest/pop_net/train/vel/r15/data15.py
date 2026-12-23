# like data13, but every training song is seen through a network that never trained on it (4 folds); the 75 validation songs go through the network trained on all training songs
import sys;s=open('/home/user/work/vel/r13/data13.py').read().split("if __name__")[0];exec(s);import hashlib,os
FO=lambda n:int(hashlib.md5(('x15'+n).encode()).hexdigest(),16)%4
def netf(t):c=torch.load(f'r15/ck_X{t}.pt',weights_only=False);n=Net(**c['cfg']);n.load_state_dict(c['sd']);n.eval();return n
def job(a):
    torch.set_num_threads(1);m,R=a;n=netf(m);P=hid(n,R);o=[]
    for r,(mu,sd,h) in zip(R,P):r['y']=np.asarray(r['y'],float);o.append(dict(name=r['name'],kind=r['kind'],X=one((r,mu,sd)),H=h.astype(np.float16),mu=mu,sd=sd,y=r['y'],no=r['no'],ob=r['ob'],q=r['q'],p=r['p']))
    return o
if __name__=='__main__':
    T=[r for r in pickle.load(open('r13/train.pkl','rb')) if r['name'] in hum and r['name'] not in ex and r['kind'] in('base','thinr','34','68','128')];V=[r for r in pickle.load(open('r13/val.pkl','rb')) if r['name'] in hum and r['name'] not in ex and r['kind']=='base']
    J=[('all',V[i:i+19]) for i in range(0,75,19)];nt=len(J)
    for m in range(4):q=[r for r in T if FO(r['name'])==m];J+=[(str(m),q[i:i+40]) for i in range(0,len(q),40)]
    with Pool(4) as p:O=p.map(job,J,chunksize=1)
    f=lambda L:[dict(d,H=d['H'].astype(np.float32)) for o in L for d in o];D=dict(val=f(O[:nt]),train=f(O[nt:]))
    for k in D:print(k,len(D[k]),'mse',np.mean([((d['y']-d['mu'])**2).mean() for d in D[k] if d['kind']=='base']),'u sd',np.concatenate([(d['y']-d['mu'])/d['sd'] for d in D[k]]).std(),flush=True)
    pickle.dump(D,open('r15/dec.pkl','wb'),5);pickle.dump(D['val'],open('r15/dval.pkl','wb'),5)
