from base import *
U=pickle.load(open('r3/u_N64_1.pkl','rb'));Z=[d['mu']+d['sd']*u for d,u in zip(D,U)]
FH=[mk(r,r['v'].astype(float)) for r in R];FA=[mk(r,np.clip(np.round(64+8*z),1,127)) for r,z in zip(R,Z)]
q=[1,5,25,50,75,95,99]
def sh(nm,f):
    for l,Fs in(('h',FH),('m',FA)):
        v=np.concatenate([X[f(X),0] for X,_ in Fs]);per=np.array([[X[f(X),0].mean(),X[f(X),0].std()] for X,_ in Fs if f(X).sum()>30]);print('%-10s %s n%6d'%(nm,l,len(v)),np.percentile(v,q).round(1),'mean/sd %.2f %.2f | song mean sd %.2f, song sd: %.2f±%.2f'%(v.mean(),v.std(),per[:,0].std(),per[:,1].mean(),per[:,1].std()))
sh('all',lambda X:X[:,0]>-99)
for r,n in((0,'low'),(1,'inner'),(2,'mel')):sh(n,lambda X:X[:,13]==r)
for a,b in((0,40),(40,48),(48,55),(55,60),(60,65),(65,72),(72,79),(79,110)):sh('p%d-%d'%(a,b),lambda X:(X[:,16]>=a)&(X[:,16]<b))
for r in range(0,16,2):sh('pos%d'%r,lambda X:X[:,12]==r)
sh('odd',lambda X:X[:,12]%2==1)
