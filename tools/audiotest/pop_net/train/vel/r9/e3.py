from base import *
import warnings;warnings.filterwarnings('ignore')
U=pickle.load(open('r3/u_N64_1.pkl','rb'));Z=[d['mu']+d['sd']*u for d,u in zip(D,U)]
FH=[mk(r,r['v'].astype(float)) for r in R];FA=[mk(r,np.clip(np.round(64+8*z),1,127)) for r,z in zip(R,Z)]
a,b,sc=strict(FA,FH,2,True);x=[sc[i,1] for i in range(len(R))];y=[sc[i,0] for i in range(len(R))];print('all',a,b,'song-level AUC',AU([1]*len(x)+[0]*len(y),x+y))
G={'self':[0],'melodyseq':[1,2,3],'chord':[4,5,6],'repeat':[7,8]}
T={}
for k,c in G.items():T['drop '+k]=[j for j in range(20) if j not in c]
for k,c in G.items():T['only '+k]=[j for j in range(20) if j in c or j>8]
def one(k):
    c=T[k];return k,strict([(X[:,c],w) for X,w in FA],[(X[:,c],w) for X,w in FH],1)
with Pool(4) as p:
    for k,s in p.imap(one,T):print(k,s.round(3),flush=True)
