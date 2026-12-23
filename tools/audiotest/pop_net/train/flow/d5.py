import d4,sys;from d4 import *;import d3b;d3b.F=[OR.load('F')]
V={}
for off in(.1,.3):
  for s in(.3,.6):
    for g in(1.,1.2,1.4):
      for t in(1.,1.25):V[f'o{off} s{s} g{g} t{t}']=(off,s,g,t)
def f5(a):
    torch.set_num_threads(1);sd,o=a;e,y,out=base(o);t,_,_,_=parts(o,'c5');rs=np.random.default_rng(sd).random();z=np.random.default_rng(sd+99).normal();p=lvhat(o);C={}
    def ob(n,x,tt=None):E,Y,K=OR.refit(o,np.floor(((t if tt is None else tt)+x+rs*F)/F));out[n]=(ofeats(o,E,Y,K),OR.runs(o,o['B'],x))
    h=o['e'].clip(-.09,.09);ob('hum cap5 @apptempo',cap(o,h,.05));ob('hum @apptempo',h)
    for n,(off,s,g,ta) in V.items():
        k=(off,s,ta)
        if k not in C:C[k]=OR.roll(d3b.F,o,y,S=1,seed=sd,lv=float(np.clip(p+off+s*z,-1.4,.75)),noise=False,tau=ta)[0][0]
        ob(n,cap(o,(C[k]*g).clip(-.09,.09),.05))
    return out
if __name__=='__main__':L=load();bench(L,f5,top=3)
