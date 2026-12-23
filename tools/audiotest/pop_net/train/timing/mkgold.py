import sys,json,numpy as np;sys.path.insert(0,'/home/user/work/timing/export');import ref
R=np.random.default_rng(7);G=[]
def song(bpb,nbar,sub,bpm):
    q=[];prog=[(48,52,55),(43,50,59),(45,52,60),(41,48,57)]
    for b in range(nbar):
        c=prog[b%4];t0=b*bpb*12
        for k in range(bpb):
            for j,s in enumerate(sub):
                n=c[(k*len(sub)+j)%3]-(12 if k==0 and j==0 else 0);q.append((t0+k*12+s,n,int(R.integers(38,56))))
                if k==0 and j==0:q.append((t0,n+12,int(R.integers(38,56))))
        if b<nbar-1:
            for k in range(bpb):
                if R.random()<.8:
                    s=t0+k*12+(6 if len(sub)!=3 and R.random()<.4 else 0);n=c[int(R.integers(0,3))]+24;q.append((s,n,int(R.integers(65,85))))
                    if R.random()<.4:q.append((s,n-5,int(R.integers(48,62))))
        else:q+=[(t0,c[0]+24,60),(t0,c[1]+24,50),(t0,c[2]+24,64)]
    q=sorted({(a,b):v for a,b,v in q}.items());return [k[0] for k,_ in q],[k[1] for k,_ in q],[v for _,v in q],bpm
for nm,bpb,nbar,sub,bpm in(('4/4 ballad',4,12,(0,3,6,9),72),('3/4 waltz',3,10,(0,6),100),('6/8 (felt beat = dotted quarter = 12 units)',2,12,(0,4,8),58)):
    q,p,v,b=song(bpb,nbar,sub,bpm);T=ref.tempo(q,p,b,bpb);m=ref.asynchrony(q,p,v,b,spread=0);s=ref.asynchrony(q,p,v,b,seed=1);f=ref.async_features(q,p,v,b)
    f3=lambda a:np.round(np.asarray(a,float),6).tolist()
    G.append(dict(name=nm,q=q,p=p,v=v,bpm=b,beats_per_bar=bpb,tempo=dict(first_beat=T['first_beat'],log_tempo=f3(T['log_tempo']),sigma=f3(T['sigma']),confidence=f3(T['confidence']),song_confidence=T['song_confidence'],raw=f3(T['raw']),features_beat5=f3(T['X'][:,5])),async_mean_ms=f3(m),async_ms_seed1=f3(s),first_groups_features=[dict(start=int(a),n=int(n),hand=h.tolist(),X=f3(X)) for a,n,h,X,_ in f[:3]]))
    print(nm,len(q),'notes tempo % ',(100*T['log_tempo']).round(1).tolist()[::max(1,len(T['log_tempo'])//16)],'| last4',(100*T['log_tempo'][-4:]).round(1),'async ms p5/50/95 mean-only',np.percentile(m[m!=0],[5,50,95]).round(1),'with spread',np.percentile(s[s!=0],[5,50,95]).round(1),'songconf',round(T['song_confidence'],2))
r=ref.Rng(1);G.append(dict(name='rng mulberry32 seed 1',uniform=[r() for _ in range(5)]));json.dump(G,open('/home/user/work/timing/export/golden.json','w'))
print(G[-1]['uniform'][:3])
