# note-derived beat times: penalised LS for B_b with t_g ~ interp(B, u_g/12); robust; penalty on 2nd differences
import numpy as np,pickle
from common import *
from scipy.linalg import solveh_banded
from multiprocessing import Pool
def fitB(x,t,w0,nb,per,tau,sn=.0125,it=6):
    """x in beats (0..nb), returns B[0..nb]. tau: sd of change of log period per beat"""
    b=np.minimum(np.floor(x).astype(int),nb-1);f=x-b;w=w0/sn**2;lam=1/(tau*per)**2
    for _ in range(it):
        A=np.zeros((3,nb+1));r=np.zeros(nb+1)
        np.add.at(A[2],b,w*(1-f)**2);np.add.at(A[2],b+1,w*f**2);np.add.at(A[1],b+1,w*f*(1-f));np.add.at(r,b,w*(1-f)*t);np.add.at(r,b+1,w*f*t)
        n=nb-1;A[2,:n]+=lam;A[2,1:n+1]+=4*lam;A[2,2:n+2]+=lam;A[1,1:n+1]-=2*lam;A[1,2:n+2]-=2*lam;A[0,2:n+2]+=lam
        A[2]+=1e-6;r+=1e-6*(np.arange(nb+1)*per+t[0]-x[0]*per)
        B=solveh_banded(A,r);e=t-(B[b]*(1-f)+B[b+1]*f);w=w0/sn**2/(1+(e/(3*sn))**2)
    return B,e
def one(s):
    q,t=s['q'],s['k']*F;u,i,c=np.unique(q,return_index=True,return_counts=True)
    tg=np.array([np.median(t[a:a+n]) for a,n in zip(i,c)]);b0=u[0]//12;x=(u-b0*12)/12;nb=int(np.ceil(x[-1]+1e-9))+0
    if nb<48:return None
    per=np.median(np.diff(s['beats']));w=np.sqrt(np.minimum(c,4))/1.4
    out=dict(i=s['i'],b0=b0,nb=nb,per=per,ng=len(u))
    for nm,tau in(('B',.02),('Bf',.05)):
        B,e=fitB(x,tg,w,nb,per,tau);out[nm]=B
        if nm=='B':out['e']=np.sqrt(np.convolve(np.bincount(np.minimum(x.astype(int),nb-1),np.minimum(np.abs(e),.12)**2,nb),np.ones(9),'same')/np.maximum(1,np.convolve(np.bincount(np.minimum(x.astype(int),nb-1),minlength=nb),np.ones(9),'same')))
    # split half reliability: disjoint sets of onset groups
    for z in(0,1):
        m=(np.arange(len(u))%2==z);out['H%d'%z]=fitB(x[m],tg[m],w[m],nb,per,.02)[0]
    out['cnt']=np.bincount(np.minimum(x.astype(int),nb-1),minlength=nb);out['trk']=np.diff(s['beats'])[b0:b0+nb]
    return out
if __name__=='__main__':
    S=[s for s in songs() if s['split']!='drop']
    with Pool(2) as P:R=[r for r in P.map(one,S,chunksize=8) if r]
    pickle.dump(R,open('a.pkl','wb'))
    ls=lambda B:-np.log(np.maximum(np.diff(B),.05))
    Z=[]
    for r in R:
        y=ls(r['B']);m=np.median(y);d=y-m;h0,h1=ls(r['H0'])-m,ls(r['H1'])-m;tr=-np.log(np.maximum(r['trk'],.05));L=len(tr)
        bar=lambda a:a[:len(a)//4*4].reshape(-1,4).mean(1)
        Z.append((d.std(),bar(d).std(),np.mean(np.abs(d)>.25),np.median(r['e'])*1000,np.percentile(r['e'],95)*1000,np.corrcoef(h0,h1)[0,1],np.corrcoef(bar(h0),bar(h1))[0,1],np.corrcoef(d[:L],tr)[0,1],np.abs(d).max()))
    Z=np.array(Z);np.save('az.npy',Z)
    for j,n in enumerate(['beat sd','bar sd','share |d|>.25','fit rms ms med','fit rms p95','split-half r beat','split-half r bar','r with tracker','max|d|']):print('%-20s'%n,np.nanpercentile(Z[:,j],[5,10,25,50,75,90,95]).round(4))
