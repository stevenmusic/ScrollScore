import numpy as np,pickle
from common import *
from multiprocessing import Pool
FN=['v','v_minus_max','v_minus_top','v_minus_mean','pitch','below_top','above_bottom','is_top','is_bottom','n','span','gap_up','gap_dn','hand','same_hand_as_top','n_hand','span_hand','top_of_hand','bot_of_hand','rank_hand','dt_prev','dt_next','dt_prev_hand','dt_next_hand','rep_prev','leap_hand','phase_s','phase_c','downbeat','offbeat','logbpm','v_other_hand']
def one(s):
    q,p,v,k=s['q'],s['p'].astype(int),s['v'].astype(float),s['k'];spb=60/s['bpm']
    u,i,c=np.unique(q,return_index=True,return_counts=True);G=len(u);H=[hand_split(p[a:a+n]) for a,n in zip(i,c)]
    # per hand previous/next group containing that hand
    has=np.array([[np.any(h==0),np.any(h==1)] for h in H]);prv=np.full((G,2),-1);nxt=np.full((G,2),-1)
    for h in(0,1):
        l=-1
        for g in range(G):
            prv[g,h]=l
            if has[g,h]:l=g
        l=-1
        for g in range(G-1,-1,-1):
            nxt[g,h]=l
            if has[g,h]:l=g
    cen=np.array([[p[a:a+n][h==x].mean() if np.any(h==x) else 0 for x in(0,1)] for a,n,h in zip(i,c,H)])
    X=[];Y=[];M=[];rolls=0;multi=0;wide=0
    T=lambda d:np.log2(1+min(max(d,0),48)/3*1.)       # 1/12 beats
    for g in range(G):
        a,n=i[g],c[g]
        if n<2 or n>10:continue
        multi+=1;P=p[a:a+n];V=v[a:a+n];K=k[a:a+n];h=H[g]
        if is_roll(P,K):rolls+=1;continue
        if np.ptp(K)>2:wide+=1;continue
        prev=set(p[i[g-1]:i[g-1]+c[g-1]].tolist()) if g>0 and u[g]-u[g-1]<=6 else ()
        top=P[-1];ph=(u[g]%12)/12*2*np.pi;th=h[-1]
        for j in range(n):
            x=h[j];S_=P[h==x];r=(S_<P[j]).sum()
            oth=V[h!=x]
            X.append([V[j]/64-1,(V[j]-V.max())/20,(V[j]-V[-1])/20,(V[j]-V.mean())/20,(P[j]-60)/24,(top-P[j])/24,(P[j]-P[0])/24,j==n-1,j==0,n/5-.6,(top-P[0])/36,min(P[j+1]-P[j],24)/12 if j<n-1 else 0,min(P[j]-P[j-1],24)/12 if j else 0,x,x==th,len(S_)/3-.7,(S_[-1]-S_[0])/12,P[j]==S_[-1],P[j]==S_[0],r/max(1,len(S_)-1),
              T(u[g]-u[g-1]) if g else T(48),T(u[g+1]-u[g]) if g<G-1 else T(48),T(u[g]-u[prv[g,x]]) if prv[g,x]>=0 else T(48),T(u[nxt[g,x]]-u[g]) if nxt[g,x]>=0 else T(48),P[j] in prev,np.clip((cen[g,x]-cen[prv[g,x],x])/12,-2,2) if prv[g,x]>=0 else 0,np.sin(ph),np.cos(ph),u[g]%48==0,u[g]%12!=0,np.log2(s['bpm']/90),(V[j]-oth.mean())/20 if len(oth) else 0])
            Y.append(K[j]);M.append((s['i'],g,x,P[j],V[j],u[g]))
    return s['i'],np.array(X,np.float32),np.array(Y),np.array(M,np.float32),(multi,rolls,wide)
if __name__=='__main__':
    S=songs();print({x:sum(s['split']==x for s in S) for x in('train','val','test','drop')},flush=True)
    with Pool(2) as P:R=P.map(one,[s for s in S if s['split']!='drop'],chunksize=8)
    c=np.array([r[4] for r in R]).sum(0);print('multi groups',c[0],'rolls',c[1]/c[0],'too wide',c[2]/c[0])
    pickle.dump(dict(fn=FN,R=R,split={s['i']:s['split'] for s in S}),open('b.pkl','wb'));print('notes',sum(len(r[2]) for r in R))
