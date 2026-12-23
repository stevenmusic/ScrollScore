from base import *
U=pickle.load(open('r3/u_N64_1.pkl','rb'));Z=[d['mu']+d['sd']*u for d,u in zip(D,U)]
sd=np.array([r['v'].std() for r in R]);print('human song sd',np.percentile(sd,[5,25,50,75,95]).round(1),'z sd',np.percentile([z.std() for z in Z],[5,50,95]).round(2))
def wb(r,z):      # split bar mean / within
    b=r['ob'][r['no']];m=np.bincount(b,z)/np.maximum(1,np.bincount(b));return m[b],z-m[b]
V={'oracle':[tov(r,z) for r,z in zip(R,Z)]}
def fx(r,z,s,m=64):return np.clip(np.round(m+s*(z-z.mean())/z.std()*z.std()),1,127)
V['fixed7']=[np.clip(np.round(64+7*z),1,127) for z in Z];V['fixed8']=[np.clip(np.round(64+8*z),1,127) for z in Z]
# within-bar sd oracle: give each song the human within-bar sd
def orc(r,z):
    h=wb(r,r['v'].astype(float))[1].std();m,w=wb(r,z);return np.clip(np.round(64+7*m+w*h/w.std()),1,127)
V['orc_within']=[orc(r,z) for r,z in zip(R,Z)]
rng=np.random.default_rng(3);lw=np.log([wb(r,r['v'].astype(float))[1].std() for r in R]);lz=np.log([7*wb(r,z)[1].std() for r,z in zip(R,Z)]);print('log ratio human/fixed7 mean %.3f sd %.3f'%((lw-lz).mean(),(lw-lz).std()),'corr',np.corrcoef(lw,lz)[0,1].round(2))
g=(lw-lz).mean()+(lw-lz).std()*rng.standard_normal(len(R)).clip(-2,2)
V['rand_scale']=[np.clip(np.round(64+7*wb(r,z)[0]+7*np.exp(x)*wb(r,z)[1]),1,127) for r,z,x in zip(R,Z,g)]
run(V)
