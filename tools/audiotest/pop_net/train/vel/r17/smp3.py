"""sample decoders on unseen songs and score them with the App pipeline (crit16 on nn/<label>). smp.py LIST label=tag[:scale z][:seed] ... ; tag r16/N128 or r17/X"""
import sys,os;LS,*SP=sys.argv[1:];sys.argv=['x'];sys.path[:0]=['/home/user/work/vel/r15','/home/user/work/vel/r17'];os.environ['RD']='r15'
_sp=SP;import smp15;from smp15 import *;SP=_sp
import lat,json,gen9,math
Z=pickle.load(open(f'{os.environ.get("DVD","r18")}/dv_{LS}.pkl','rb'));Q=[z[1] for z in Z];DV=[z[0] for z in Z]
def net17(t):
    c=torch.load(t+'.pt')
    if c['cfg'].get('att'):import att3;n=att3.ADec(**c['cfg']);n.oc.bias.data[:]=-30;n.load_state_dict(c['sd'],strict=False);n.eval();return n
    if 'zd' not in c['cfg']:return net(t)
    n=lat.LDec(**c['cfg']);n.load_state_dict(c['sd']);n.eval();n.NI=44;return n
def samp_att(net,r,seed):
    import att3 as att;g=np.random.default_rng(seed);r=dict(r,L=48);d=dict(r);att.prepP([d]);n=len(r['p']);o=np.lexsort((-np.arange(n),r['no']));inv=np.empty(n,int);inv[o]=np.arange(n);st=[None];K=net.K;U=torch.zeros(1,n)
    with torch.no_grad():
        N,f=net.keys(torch.tensor(np.asarray(r['H'],np.float32))[torch.tensor(o)][None],d['tP'][None]);I=d['tI'].long();ma=(I>=0).float();I=I.clamp(min=0);P=d['tP'][None];J_=att.cop(d['tP'].numpy(),48);mu_=np.asarray(r['mu'],float)[o];sd_=np.asarray(r['sd'],float)[o];cw=net.cw.detach().numpy().clip(-4,0).astype(float)
        def step(x,i):
            j=int(inv[i]);J=torch.cat([I[j],torch.tensor([j])]);k=len(J)   # gather only the remembered notes; the query is the last row
            m=net.mem(f[:,J],P[:,J],U[:,J],torch.arange(k-1)[None,None],ma[j][None,None]);y,st[0]=net.head(torch.tensor(x)[None,None],N[:,j:j+1],m,st[0]);q=y[0,0].numpy().astype(float)
            h=J_[j]>=0;lw=np.r_[q[:K],np.where(h,q[3*K:],-1e9)];w=np.exp(lw-lw.max());w/=w.sum();s=np.exp(q[2*K:3*K].clip(-3.5,1.5));c=g.choice(len(w),p=w);e=np.clip(g.standard_normal(),-2.5,2.5);v=q[K+c]+s[c]*e if c<K else (mu_[J_[j][c-K]]+sd_[J_[j][c-K]]*float(U[0,J_[j][c-K]])-mu_[j]+math.exp(cw[c-K])*e)/sd_[j];v=min(3.5,max(-3.5,v));U[0,j]=v;return v
        return gen9.ctx(r,r['mu'],r['sd'],None,step)[1]
def job(a):
    lb,t,zs,sd,i=a;n=NET[t];g=np.random.default_rng(1000*sd+i);n.z=torch.tensor(g.standard_normal((1,n.zd))*zs).float() if hasattr(n,'zd') else None;d=DV[i];r=Q[i]
    u=samp_att(n,d,i+1000*sd) if n.cfg.get('att') else sample([n],d,i+1000*sd);v=64+8.5*(d['mu']+d['sd']*u);J=json.load(open(f'/home/user/work/app/nn/X16Z/{r["name"]}.json'));V={(int(round(q/3)),int(p)):float(x) for q,p,x in zip(r['q'],r['p'],v)};A=J['notes']
    b=max(range(-32,33),key=lambda o:sum((round(a[0]*16)+o,a[1]) in V for a in A[:200]));J['notes']=[[a[0],a[1],V[(round(a[0]*16)+b,a[1])],a[3],0] for a in A if (round(a[0]*16)+b,a[1]) in V];J.pop('beats',None);json.dump(J,open(f'/home/user/work/app/nn/{lb}/{r["name"]}.json','w'));return 0
if __name__=='__main__':
    NET={};W=[]
    for s in SP:
        lb,x=s.split('=');t,*o=x.split(':');NET[t]=NET.get(t) or net17(t);os.makedirs(f'/home/user/work/app/nn/{lb}',exist_ok=True);W+=[(lb,t,float(o[0]) if o else 1.,int(o[1]) if len(o)>1 else 0,i) for i in range(len(DV))]
    with Pool(4) as p:p.map(job,W,chunksize=2)
