from d3b import *
def cap(o,e,c,a=260,b=400,it=6,soft=False):
    """evenness guarantee: in equal fast runs neighbouring intervals differ by at most c (log ratio); slow notes free"""
    u=o['u'];f=np.exp2(o['X'][:,23]*2)*.25;d=e.copy();n=len(e);g=np.zeros(n,bool);g[1:-1]=(u[2:]-u[1:-1]==u[1:-1]-u[:-2]);z=f.copy();z=np.where(z>0,z,1);lim=c*z/2*np.interp(z*1e3,[a,b],[1,8]);g&=z<b/1e3
    k0=[np.nonzero(g&(np.arange(n)%2==p))[0] for p in(0,1)]
    for _ in range(it):
        for k in k0:m=(d[k-1]+d[k+1])/2;x=d[k]-m;L=lim[k];d[k]=m+(L*np.tanh(x/L) if soft else x.clip(-L,L))
    return d
def g_(a):
    torch.set_num_threads(1);sd,o=a;e,y,out=base(o);h=o['e'].clip(-.09,.09);z=np.random.default_rng(sd+99).normal();p=lvhat(o)
    for c in(.05,.08,.12,.16):put(o,out,f'hum cap{c}',cap(o,h,c),sd)
    r=lambda x:even_r(o,x,260,400)[0]
    N={'.8 (App now)':.8,'draw':.3+.45*z,'pred+n':p+.2+.3*z}
    for n,l in N.items():
        D=OR.roll(F,o,y,S=1,seed=sd,lv=float(np.clip(l,-1.2,.9)),noise=False)[0][0]
        for x in((.25,) if l==.8 else (.25,.5,.7)):put(o,out,f'{n} mult{x}',D*r(x),sd)
        for c in(.05,.08,.12,.16):put(o,out,f'{n} cap{c}',cap(o,D,c),sd)
    return out
if __name__=='__main__':L=load();bench(L,g_,top=4)
