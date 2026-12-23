"""gain form: observed = a_k + g_k * true ; compare on unseen songs by log likelihood; also is the leftover spread per key jagged?"""
import pickle,numpy as np
exec(open('r17/key5.py').read().split("one=lambda")[0].split("def ev")[0])
i=np.arange(36,92)
def sdk(S):
    P=np.concatenate([d[1] for d in S]);r=np.concatenate([d[2]-d[3] for d in S]);n=np.bincount(P,minlength=128);mu=np.bincount(P,r,128)/np.maximum(n,1);v=np.bincount(P,r*r,128)/np.maximum(n,1)-mu**2;return hp(np.sqrt(np.maximum(v,1e-6)),n),n
a,b,c=[sdk(S)[0][i] for S in(T,X_,AX)];print('residual sd per key, jagged part: corr',np.corrcoef([a,b,c]).round(2).tolist(),'sd',a.std().round(3),b.std().round(3))
def ml(S,w,lg=100,la=60,form='gain'):
    P=np.concatenate([d[1] for d in S]);W=np.concatenate([np.full(len(d[1]),w(d)) for d in S]);y=np.concatenate([d[2] for d in S]);m=np.concatenate([d[3] for d in S]);s2=(W*(y-m)**2).sum()/W.sum()
    n=np.bincount(P,W,128);A=np.zeros(128);G=np.zeros(128)   # log gain
    for j in k:
        q=P==j
        if q.sum()<20:continue
        yy,mm,ww=y[q],m[q],W[q];best=None
        for lgk in np.linspace(-.25,.25,51):
            g=np.exp(lgk);aa=(ww*(yy-g*mm)).sum()/(ww.sum()+la);l=-(ww*(yy-aa-g*mm)**2).sum()/(2*s2*g*g)-ww.sum()*lgk-la*aa**2/(2*s2)-lg*lgk**2*2
            if best is None or l>best[0]:best=(l,aa,lgk)
        A[j],G[j]=best[1:]
    return hp(A,n),hp(G,n),s2
def ll(S,f):
    r=n=0
    for d in S:
        A,G,s2=f(d);g=np.exp(G[d[1]]);r+=(-(d[2]-A[d[1]]-g*d[3])**2/(2*s2*g*g)-np.log(g)-.5*np.log(s2)).sum();n+=len(d[1])
    return r/n
s2=ml(T,lambda d:1.)[2];Z0=(np.zeros(128),np.zeros(128),s2);b0=ll(X_,lambda d:Z0)
t5=fit(T,lambda d:1.)
def llm(f):
    r=n=0
    for d in X_:
        t=f(d);e=d[2]-d[3]-(t[0][d[1]]+t[1][d[1]]*np.clip(d[3],-2,2))/8.5;r+=(-e**2/(2*s2)-.5*np.log(s2)).sum();n+=len(e)
    return r/n
S5={u:fit(T,lambda d,u=u:1. if src(d[0])==u else .2) for u in(1,2,3,4)}
print('mean form: all %.5f per source %.5f'%(llm(lambda d:t5)-b0,llm(lambda d:S5[src(d[0])])-b0))
for z in(1,.2):
    for lg in(100,1000):
        t={u:ml(T,lambda d,u=u:1. if src(d[0])==u else z,lg) for u in(1,2,3,4)};print('gain form z',z,'lg',lg,'%.5f'%(ll(X_,lambda d:t[src(d[0])])-b0),'sd logg',t[3][1][i].std().round(3))
