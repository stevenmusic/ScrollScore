import json,sys,numpy as np
L=open('vs.txt').read().split()
print('mid-song tempo per song median: sd%  min%  max%  %beats<-5  rise1max  rise8max(4-beat mean vs previous 4)')
for a in sys.argv[1:]:
    O=[]
    for n in L:
        j=json.load(open(f'nn/{a}/{n}.json'));b=np.array(j['beats'],float)
        if b.ndim>1:b=b[:,-1]
        v=-np.log(np.diff(b));v=v[2:-10];v-=np.median(v);m=np.convolve(v,np.ones(4)/4,'valid')
        O.append([v.std()*100,v.min()*100,v.max()*100,(v<-.05).mean()*100,np.diff(v).max()*100,(m[4:]-m[:-4]).max()*100])
    O=np.array(O);print('%-6s'%a,np.round(np.median(O,0),2),'worst',np.round([O[:,1].min(),O[:,2].max(),O[:,4].max(),O[:,5].max()],1))
