import json,numpy as np
S=json.load(open('/home/user/work/timing/r5/s.json'));P=json.load(open('/home/user/work/timing/r5/p.json'));R={'train':[],'val':[]};SK=[]
for s,p in zip(S,P):
    y=-np.log(np.maximum(np.diff(s['B']),.05));h=np.array(p['y']);n=min(len(y),len(h));y=y[:n];h=h[:n];o=(-p['b0'])%4;m=(n-o)//4
    if s['b0']!=p['b0'] or m<24:continue
    y=y[o:o+4*m].reshape(-1,4).mean(1);h=h[o:o+4*m].reshape(-1,4).mean(1);ref=np.median(y[2:-3]);y=(y-ref).clip(-.25,.25)
    b={}
    for q,a in zip(s['q'],s['p']):b.setdefault((q-(p['b0']+o)*12)//48,set()).add(((q-(p['b0']+o)*12)%48,a))
    W=[b.get(i,set()) for i in range(m)];J=lambda a,c:len(a&c)/max(1,len(a|c))
    slow=np.array([np.median(y[max(0,i-8):i+9]) for i in range(m)]) if 0 else 0
    r=y-h; r=(r-np.array([np.median(r[max(0,i-8):i+9]) for i in range(m)])).clip(-.12,.12)
    for i in range(3,m-3):
        k=max(range(i-3),key=lambda j:(J(W[i],W[j])+.5*J(W[i+1],W[j+1]),j)) if i>3 else -1
        sim=J(W[i],W[k]) if k>=0 and len(W[i])>5 else 0
        R[s['sp']].append((r[i],h[i],r[i-1],r[i-2],r[i-3],sim,r[k] if sim>.4 else 0,r[k-1] if sim>.4 and k>0 else 0,p['s'][o+4*i],r[i-1] if sim>.4 else 0,y[i],W[i] is not None))
    SK.append((y[2:-3].std(),r[2:-3].std(),np.percentile(y[2:-3],5),np.percentile(y[2:-3],95),np.abs(np.diff(y[2:-3])).mean(),np.diff(y[2:-3]).max()))
T,V=[np.array(R[k],float) for k in('train','val')];print(len(T),len(V),'bar sd / resid sd / p5 / p95 / mean|step| / max up step',np.median(SK,0).round(4))
def F(Z,c):return np.c_[tuple(Z[:,j] for j in c)+((np.ones(len(Z)),))]
for nm,c in(('none',[]),('ar1',[2]),('ar3',[2,3,4]),('repeat only',[6]),('ar3+rep',[2,3,4,6,7,9])):
    X=F(T,c);w=np.linalg.lstsq(X,T[:,0],rcond=None)[0];e=V[:,0]-F(V,c)@w;g=V[:,5]>.4
    print('%-12s'%nm,'R2 all %.3f  on repeats %.3f (n %d)'%(1-(e**2).mean()/V[:,0].var(),1-(e[g]**2).mean()/V[g,0].var(),g.sum()),w.round(3))
for s,l in((T,'train'),):
    g=s[:,5]>.4;print('sd',s[:,0].std(),'kurt',((s[:,0]/s[:,0].std())**4).mean(),'skew',((s[:,0]/s[:,0].std())**3).mean(),'sim distr',np.percentile(s[:,5],[25,50,75]))
    for a,b in((0,.02),(.02,.03),(.03,.04),(.04,.06),(.06,.2)):
        z=(s[:,8]>=a)&(s[:,8]<b);print('sigma',a,b,z.sum(),'resid sd',s[z,0].std())
