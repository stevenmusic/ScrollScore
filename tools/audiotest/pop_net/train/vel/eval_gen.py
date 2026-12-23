import os,pickle,numpy as np,torch,sys,time,json
torch.set_num_threads(1);sys.path.insert(0,'.')
from net import *;from common import *;from gen import *
def load(t):
    c=torch.load(f'ck_{t}.pt',weights_only=True);n=Net(**c['cfg']);n.load_state_dict(c['sd']);n.eval();return n
def predict(net,R):
    res=[None]*len(R);o=np.argsort([len(r['O']) for r in R])
    with torch.no_grad():
        for i in range(0,len(o),16):
            j=o[i:i+16];b=collate([R[k] for k in j])
            for k,x in zip(j,torch.split(net(b),b['nn'])):res[k]=(x[:,0].numpy().astype(float),np.exp(np.clip(x[:,1].numpy().astype(float),-3,2)))
    return res
def tov(r,z): return r['v'].mean()+max(2.,r['v'].std())*z
CK=['bar','contour','within','all']
SK=['sd','bar_sd','bar_p90_p10','contour_sd','bar_adj','within_sd','mel_acc_gap','top_minus_rest','mel_adj_sd','mel_adj_ge10','mel_lag1','inner_sd','bass_adj_sd','out_p99','out_hi12','out_lo12','out_max']
def report(R,var,out=None):
    hs=[spread(r,r['v'].astype(float)) for r in R];T={'human':{**{k:float('nan') for k in CK},**{k:boot([h[k] for h in hs]) for k in SK}}}
    for nm,Z in var.items():
        V=[tov(r,z) for r,z in zip(R,Z)];c=[corr(r,r['v'].astype(float),v) for r,v in zip(R,V)];s=[spread(r,v) for r,v in zip(R,V)]
        T[nm]={**{k:boot([x[k] for x in c]) for k in CK},**{k:boot([x[k] for x in s]) for k in SK}}
    print('%-14s'%'',*['%-13s'%k[:13] for k in T])
    for k in CK+SK: print('%-14s'%k,*['%-13s'%('-' if not isinstance(T[n][k],tuple) else '%.2f'%T[n][k][0] if k in SK else '%.3f'%T[n][k][0]) for n in T],flush=True)
    if out: json.dump(T,open(out,'w'))
    return T
if __name__=='__main__':
    tag=sys.argv[1];net=load(tag);R=[r for r in pickle.load(open('val.pkl','rb')) if r['kind']=='base'];P=predict(net,R);MU=[a for a,_ in P];SD=[b for _,b in P]
    z=np.concatenate([(r['y']-m)/s for r,m,s in zip(R,MU,SD)]);print('normalised residual sd',z.std().round(3),'kurt',((z**4).mean()/(z**2).mean()**2).round(2),'mean sigma',np.concatenate(SD).mean().round(3))
    half=np.random.default_rng(0).permutation(len(R))%2;VAR={k:[None]*len(R) for k in('mean','rescaled','gains','struct1','struct.6','ar1','ar.7','ar.5')};t=time.time()
    for h in(0,1):
        fi=[i for i in range(len(R)) if half[i]!=h];te=[i for i in range(len(R)) if half[i]==h];f=lambda A:[A[i] for i in fi]
        g=fit_gain(f(R),f(MU));fs=fit_struct(f(R),f(MU),f(SD))
        XY=[];
        for i in fi:
            u=((R[i]['y']-MU[i])/SD[i]).clip(-3.5,3.5);X,_=ctx_song(R[i],MU[i],SD[i],u);XY.append((X,u))
        ar=ARNet().fit(XY);print('gain',g.round(2),{k:round(v,3) for k,v in fs.items()},'t',round(time.time()-t),flush=True)
        e=[];e0=[]
        for i in te[:30]:
            u=((R[i]['y']-MU[i])/SD[i]).clip(-3.5,3.5);X,_=ctx_song(R[i],MU[i],SD[i],u);F=np.array([ar(x) for x in X]);e.append((.5*((u-F[:,0])/np.exp(F[:,1]))**2+F[:,1]).mean());e0.append((.5*(u/u.std())**2+np.log(u.std())).mean())
        print('AR nll',np.mean(e).round(3),'iid',np.mean(e0).round(3))
        for i in te:
            r,m,s=R[i],MU[i],SD[i];VAR['mean'][i]=m;VAR['rescaled'][i]=m/max(.1,m.std());VAR['gains'][i]=apply_gain(r,m,g)
            VAR['struct1'][i]=sample_struct(r,m,s,fs,1.,i);VAR['struct.6'][i]=sample_struct(r,m,s,fs,.6,i)
            for k,ta in(('ar1',1.),('ar.7',.7),('ar.5',.5)):VAR[k][i]=sample_ar(r,m,s,ar,ta,i)
    print('t',time.time()-t);report(R,VAR,f'gen_{tag}.json')
