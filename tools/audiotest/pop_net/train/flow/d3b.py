from d3 import *
REF=sys.argv[-1]
def f(a):
    torch.set_num_threads(1);sd,o=a;e,y,out=base(o);h=o['e'].clip(-.09,.09);r,_=even_r(o,.25,260,400)
    E,Y,K=OR.observe(o,o['B'],h*r,sd);ev=(ofeats(o,E,Y,K),)
    if REF=='even':out['human']=ev
    G=np.random.default_rng(sd+99);p=lvhat(o);z=G.normal();N={'own':o['lv'],'c.1':.1,'c.35':.35,'c.5':.5,'c.8':.8,'pred':p,'pred+.2':p+.2,'pred+n':p+.3*z,'pred+n+.2':p+.2+.3*z,'draw':.1+.45*z,'draw+.2':.3+.45*z}
    for n,l in N.items():
        d=OR.roll(F,o,y,S=1,seed=sd,lv=float(np.clip(l,-1.2,.9)),noise=False)[0][0]
        put(o,out,n,d*r if REF=='even' else d,sd)
        if n in('c.1','pred+n'):put(o,out,n+' g1.2',(d*r if REF=='even' else d)*1.2,sd)
    return out
F=[OR.load('F')]
if __name__=='__main__':
    L=load();print('REF',REF,'pred resid',np.std([o['lv']-lvhat(o) for o in L]).round(2),'bias',np.mean([o['lv']-lvhat(o) for o in L]).round(2));bench(L,f,top=5)
