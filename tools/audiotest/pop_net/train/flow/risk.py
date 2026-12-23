import sys;sys.argv=['x',sys.argv[1],sys.argv[2]];from appj import *
import ong
L=sys.argv[2];O={}
for s in('vs','vf'):
    pass
R=[]
D={o['i']:o for o in pickle.load(open('d.pkl','rb'))}
for o in pickle.load(open('o.pkl','rb')):
    if o['split']!=SETN:continue
    o=ong.prep(o);h=OR.refit(o,o['k'])[1];t,_=apptime(o,D[o['i']],L);a=OR.refit(o,np.floor((t+.013)/F))[1]
    def g(y):y=y[3:-6]-np.median(y);m=np.convolve(y,[.5,.5],'valid');return [100*x for x in(y.std(),(m[2:]-m[:-2]).max(),(m[2:]-m[:-2]).min(),(y>.05).mean(),(y<-.05).mean())]
    R.append(g(h)+g(a))
R=np.array(R);print('sd, biggest rise bar->bar, biggest drop, %fast>5, %slow>5');print('human',np.median(R[:,:5],0).round(1),'p90',np.percentile(R[:,:5],90,0).round(1));print('app  ',np.median(R[:,5:],0).round(1),'p90',np.percentile(R[:,5:],90,0).round(1));print('song looseness corr',np.corrcoef(np.log(R[:,0]),np.log(R[:,5]))[0,1])
