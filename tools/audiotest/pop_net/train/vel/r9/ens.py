"""validation NLL of single decoders and of their mixture (average of the predicted densities). ens.py dir data tags..."""
import sys,pickle,torch,numpy as np;sys.path[:0]=['r3'];torch.set_num_threads(1)
dr,data,*T=sys.argv[1:]
import builtins;o=builtins.open;import types;s=open('r3/dec.py').read().replace("HD=pickle.load(open('/home/user/work/vel/r3/dec32.pkl','rb'))",'HD=None');dec=types.ModuleType('dec');exec(s,dec.__dict__)
V=pickle.load(open(data,'rb'));V=V['val'] if isinstance(V,dict) else V;dec.HD=V[0]['H'].shape[1];dec.prep(V)
A=[]
for t in T:
    c=torch.load(f'{dr}/{t}.pt');n=dec.Dec(**c['cfg']);n.load_state_dict(c['sd']);n.eval()
    with torch.no_grad():A.append([dec.nll(n(d['tX'][None],d['tH'][None])[0][0],d['tu'],n.K).numpy() for d in V])
    print(t,round(np.mean([x.mean() for x in A[-1]]),4),flush=True)
print('ensemble',round(np.mean([(-np.log(np.mean([np.exp(-a[i]) for a in A],0))).mean() for i in range(len(V))]),4))
