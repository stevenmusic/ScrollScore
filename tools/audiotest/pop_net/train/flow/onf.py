import sys,pickle,numpy as np;sys.path.insert(0,'/home/user/work/timing')
FN='slot48 slot12 bar4 bar8 ioi_prev ioi_next ioi_prev2 ioi_next2 ioi_ratio n nlow span top bot dtop dtopn dbot mel_ioi mel_prev topmel ngroups_beat nb4 logbpm vel vtop dv z_beat samepc rep4 rep8 perms posb relpos endd beatfrac isbeat ioims oct_bass runl runr triplet'.split()
def onset(o):
    """one row per onset group; q in 1/12 beat relative to b0"""
    q,p,v=o['q'],o['p'].astype(int),o['v'];z=(v-v.mean())/(v.std()+1e-6)
    u,i,c=np.unique(q,return_index=True,return_counts=True);G=len(u);ab=u+o['b0']*12;per=o['per'];e=i+c
    top=np.array([p[a:b].max() for a,b in zip(i,e)]);bot=np.array([p[a:b].min() for a,b in zip(i,e)]);nl=np.array([(p[a:b]<60).sum() for a,b in zip(i,e)])
    vm=np.array([z[a:b].mean() for a,b in zip(i,e)]);vt=np.array([z[a+p[a:b].argmax()] for a,b in zip(i,e)])
    sh=lambda a,k,f:np.r_[np.full(k,f),a[:-k]] if k>0 else np.r_[a[-k:],np.full(-k,f)]
    d=np.diff(u);ip=np.r_[48,d].clip(0,48);inx=np.r_[d,48].clip(0,48);ip2=sh(ip,1,48);in2=sh(inx,-1,48)
    mel=top>=60;li=np.full(G,-1);last=-1;prevm=np.zeros(G);
    for k in range(G):
        prevm[k]=min(48,u[k]-u[last]) if last>=0 else 48
        if mel[k]:last=k
    nxt=np.zeros(G);last=-1
    for k in range(G-1,-1,-1):
        nxt[k]=min(48,u[last]-u[k]) if last>=0 else 48
        if mel[k]:last=k
    nb=o['nb'];bt=np.minimum(u//12,nb-1);cnt=np.bincount(bt,minlength=nb);cb=np.r_[0,np.cumsum(cnt)];k4=(cb[np.minimum(bt+3,nb)]-cb[np.maximum(bt-2,0)])/5
    sets=[frozenset((p[a:b]%12+12*(p[a:b]<60)).tolist()) for a,b in zip(i,e)];mp=dict(zip(u.tolist(),range(G)))
    def rep(L):
        r=np.zeros(G)
        for k in range(G):
            j=mp.get(int(u[k]-L));r[k]=len(sets[k]&sets[j])/max(len(sets[k]),len(sets[j])) if j is not None else 0
        return r
    # equal-spacing run lengths left/right
    rl=np.zeros(G)
    for k in range(2,G):rl[k]=rl[k-1]+1 if d[k-1]==d[k-2] else 0
    rr=np.zeros(G)
    for k in range(G-3,-1,-1):rr[k]=rr[k+1]+1 if d[k]==d[k+1] else 0
    dt=np.r_[0,np.diff(top)].clip(-24,24);db=np.r_[0,np.diff(bot)].clip(-24,24)
    X=np.stack([ab%48,ab%12,(ab//48)%4,(ab//48)%8,ip,inx,ip2,in2,np.log2((inx+1)/(ip+1)),c,nl,top-bot,top,bot,dt,np.r_[np.diff(top),0].clip(-24,24),db,nxt,prevm,mel,cnt[bt],k4,np.full(G,np.log2(o['bpm']/90)),vm,vt,np.r_[0,np.diff(vm)],sh(vm,-1,0)-vm,
        np.r_[0,(np.diff(top)==0)*1],rep(48),rep(192),bot<48,np.maximum(0,60-bot),u/u[-1],np.minimum(u[-1]-u,384)/48,(ab%12)/12,ab%12==0,ip*per/12*1000,(nl>=2)*1,rl.clip(0,16),rr.clip(0,16),np.isin(ab%12,(4,8))*1],1).astype(np.float32)
    return u,X,sets
