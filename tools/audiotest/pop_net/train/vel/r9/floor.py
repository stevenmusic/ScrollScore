import sys;sys.argv=['x','g','r9/G80']
import smp9,e9;from base import *
def j(a):return smp9.sample([smp9.NET['r9/G80']],smp9.DV[a],a+500)
with Pool(4) as p:U=p.map(j,range(75),chunksize=2)
W=pickle.load(open('r9/u_r9_G80.pkl','rb'));f=lambda U:[gz(64+8.5*(d['mu']+d['sd']*u)) for d,u in zip(smp9.DV,U)]
e9.go({'model vs model':f(U)},f(W))
