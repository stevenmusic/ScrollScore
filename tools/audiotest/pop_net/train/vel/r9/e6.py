from base import *
import warnings;warnings.filterwarnings('ignore')
U=pickle.load(open('r3/u_N64_1.pkl','rb'));Z=[d['mu']+d['sd']*u for d,u in zip(D,U)]
FH=[mk(r,r['v'].astype(float)) for r in R];FA=[mk(r,np.clip(np.round(64+8.5*z),1,127)) for r,z in zip(R,Z)]
a,b,sc=strict(FA,FH,3,True);n=len(R);h=np.array([sc[i,0] for i in range(n)]);m=np.array([sc[i,1] for i in range(n)]);print(a,b,'human logits sd %.3f model sd %.3f, mean diff %.3f'%(h.std(),m.std(),m.mean()-h.mean()),'corr',np.corrcoef(h,m)[0,1])
# window-level stats that differ
def win(X,w):
    o=[]
    for u in np.unique(w):
        x=X[w==u]
        if len(x)<=15:continue
        c={}
        for r,nm in((0,'low'),(1,'in'),(2,'mel')):
            y=x[x[:,13]==r]
            if len(y)>5:
                c[nm+'_m']=y[:,0].mean();c[nm+'_sd']=y[:,0].std();d=y[:,1];d=d[~np.isnan(d)]
                if len(d)>4:c[nm+'_d']=np.sqrt((d**2).mean());c[nm+'_kurt']=((d**4).mean()/(d**2).mean()**2)
                if len(y)>7:c[nm+'_pit']=np.polyfit(y[:,16],y[:,0],1)[0] if y[:,16].std()>1 else np.nan
                e=y[:,7];e=e[~np.isnan(e)]
                if len(e)>4:c[nm+'_bar']=np.sqrt((e**2).mean())
                e=y[:,8];e=e[~np.isnan(e)]
                if len(e)>4:c[nm+'_same']=np.sqrt((e**2).mean())
        k=x[:,0];c['skew']=((k-k.mean())**3).mean()/k.std()**3;c['kurt']=((k-k.mean())**4).mean()/k.std()**4;c['uniq']=len(set(k.round(2)))/len(k)
        e=x[:,4];e=e[~np.isnan(e)&(x[:,15]<x[:,14]-1)];c['top_eq0']=(e==0).mean() if len(e) else np.nan;c['dprev0']=np.nanmean(x[:,1]==0);c['dprev_even']=np.nanmean(np.abs(x[:,1])%2==0)
        o.append(c)
    return o
WH=[win(*f) for f in FH];WA=[win(*f) for f in FA];K=sorted({k for s in WH for c in s for k in c})
for k in K:
    g=lambda W:np.array([c.get(k,np.nan) for s in W for c in s]);x,y=g(WH),g(WA);x=x[~np.isnan(x)];y=y[~np.isnan(y)];sg=lambda W:np.nanstd([np.nanmean([c.get(k,np.nan) for c in s]) for s in W if s])
    print('%-10s AUC %.3f  human %.2f±%.2f model %.2f±%.2f  song sd %.2f %.2f'%(k,AU([1]*len(x)+[0]*len(y),np.r_[x,y]),x.mean(),x.std(),y.mean(),y.std(),sg(WH),sg(WA)))
o=np.argsort(h)
for i in list(o[:8])+list(o[-4:]):print(R[i]['name'],'h %.2f m %.2f'%(h[i],m[i]),'v',np.percentile(R[i]['v'],[1,50,99]),'n',len(R[i]['v']),'bpm',R[i].get('bpm'))
