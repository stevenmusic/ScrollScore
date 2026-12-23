# technique measures on one performance: arrays q (16th), p, v. returns dict name->list of values (per occurrence)
import numpy as np
from collections import defaultdict
def groups(q,p,v):
    d=defaultdict(list)
    for a,b,c in zip(q,p,v): d[int(a)].append((int(b),float(c)))
    return {k:sorted(x) for k,x in d.items()}
def feats(q,p,v):
    R=defaultdict(list); add=lambda k,x:R[k].append(float(x))
    G=groups(q,p,v); Q=sorted(G); m0=np.mean(v)
    rh={k:[x for x in G[k] if x[0]>=60] for k in Q}; lh={k:[x for x in G[k] if x[0]<60] for k in Q}
    rh={k:x for k,x in rh.items() if x}; lh={k:x for k,x in lh.items() if x}
    top={k:x[-1] for k,x in rh.items()}
    nb=(Q[-1]//16)+1
    # local RH top level
    tk=np.array(sorted(top)); tv=np.array([top[k][1] for k in tk]) if len(tk) else np.zeros(0)
    def rlev(a,b):
        i,j=np.searchsorted(tk,[a,b]); return tv[i:j].mean() if j>i else None
    # ---- A ostinato: consecutive bars, LH same rhythm (>=4 onsets) ; strict = same shape too
    def pat(H,b,strict):
        ks=[k for k in range(b*16,b*16+16) if k in H]
        if len(ks)<4: return None
        lo=min(H[k][0][0] for k in ks)
        return tuple((k%16,)+(tuple(x[0]-lo for x in H[k]) if strict else ()) for k in ks)
    for nm,H in(('lh',lh),('rh',rh)):
      for st in(0,1):
        b=0
        while b<nb:
            P=pat(H,b,st); e=b+1
            if P is None: b+=1; continue
            while e<nb and pat(H,e,st)==P: e+=1
            n=e-b
            if n>=4:
                K=[k for (k,*_) in P]; M=np.array([[np.mean([x[1] for x in H[c*16+k]]) for k in K] for c in range(b,e)])
                t=f'ost_{nm}{"_strict" if st else ""}'
                add(t+'_runs',n)
                bm=M.mean(1); Z=M-bm[:,None]
                for i in range(n-1):
                    if Z[i].std()>.3 and Z[i+1].std()>.3: add(t+'_profcorr',np.corrcoef(Z[i],Z[i+1])[0,1])
                    add(t+'_barstep',abs(bm[i+1]-bm[i]))
                if n>=5:
                    for i in range(1,n-1): add(t+'_barrev',(bm[i+1]-bm[i])*(bm[i]-bm[i-1])<0)
                add(t+'_profsd',Z.mean(0).std()); add(t+'_resid',np.sqrt(((Z-Z.mean(0))**2).mean()))
                add(t+'_first_minus_rest',Z[:,0].mean()-Z[:,1:].mean())
                for i in range(1,min(n,8)):
                    if i in(1,3,7): add(t+f'_rep{i+1}_minus_1',bm[i]-bm[0])
                if nm=='lh':
                    for i in range(n):
                        r=rlev((b+i)*16,(b+i)*16+16)
                        if r is not None: add(t+'_below_mel',r-bm[i])
            b=e if n>=4 else b+1
    # LH single-note accompaniment while RH silent (>=1 beat since & until) vs active
    for b in range(nb):
        s=[];a=[]
        for k in range(b*16,b*16+16):
            if k in lh:
                i=np.searchsorted(tk,k,'right'); prev=tk[i-1] if i else -99
                (s if k-prev>=4 else a).append(np.mean([x[1] for x in lh[k]]))
        if len(s)>=2 and len(a)>=2: add('lh_when_mel_rests',np.mean(s)-np.mean(a))
    # RH fill: low rh notes during long note
    # ---- B voicing
    Tq=sorted(rh)
    for i,k in enumerate(Tq):
        x=rh[k]; n=len(x)
        if 2<=n<=5:
            add(f'rh{n}_top_minus_rest',x[-1][1]-np.mean([y[1] for y in x[:-1]]))
            if n>=3: add('rh_bottom_minus_inner',x[0][1]-np.mean([y[1] for y in x[1:-1]]))
            if i and k-Tq[i-1]<=8 and len(rh[Tq[i-1]])==n and n>=3:
                y=rh[Tq[i-1]]
                mv=[x[j][1] for j in range(n-1) if x[j][0]!=y[j][0]]; stl=[x[j][1] for j in range(n-1) if x[j][0]==y[j][0]]
                if mv and stl: add('inner_moving_minus_static',np.mean(mv)-np.mean(stl)); 
                if mv and stl and x[-1][0]==y[-1][0]: add('inner_moving_topheld',np.mean(mv)-np.mean(stl))
    for k,x in lh.items():
        if 3<=len(x)<=5: add('lh3_bottom_minus_inner',x[0][1]-np.mean([y[1] for y in x[1:-1]])); add('lh3_top_minus_inner',x[-1][1]-np.mean([y[1] for y in x[1:-1]]))
        if len(x)==2: add('lh2_bottom_minus_top',x[0][1]-x[1][1])
    # ---- D rotation: single notes in one hand, alternate direction, equal spacing
    for nm,H in(('rh',rh),('lh',lh)):
        ks=sorted(H); i=0
        while i<len(ks)-5:
            if len(H[ks[i]])>1: i+=1; continue
            d=ks[i+1]-ks[i]; j=i
            if d>2: i+=1; continue
            while j+1<len(ks) and len(H[ks[j+1]])==1 and ks[j+1]-ks[j]==d and (j==i or ((H[ks[j+1]][0][0]-H[ks[j]][0][0])*(H[ks[j]][0][0]-H[ks[j-1]][0][0])<0)) and H[ks[j+1]][0][0]!=H[ks[j]][0][0]: j+=1
            L=j-i+1
            if L>=6:
                P=np.array([H[k][0][0] for k in ks[i:j+1]]); V=np.array([H[k][0][1] for k in ks[i:j+1]]); K=np.array(ks[i:j+1])
                hi=np.arange(L)%2==(0 if P[0]>P[1] else 1)
                iv=np.median(abs(np.diff(P))); t='rot_'+nm
                add(t+'_n',L); add(t+'_hi_minus_lo',V[hi].mean()-V[~hi].mean())
                on=(K%(2*d)==0); add(t+'_on_minus_off',V[on].mean()-V[~on].mean())
                # hi-lo controlling on/off beat: which is on
                add(t+('_lo_on' if (on&~hi).any() else '_hi_on')+'_hi_minus_lo',V[hi].mean()-V[~hi].mean())
                if iv>=10: add(t+'_oct_hi_minus_lo',V[hi].mean()-V[~hi].mean())
                f=lambda z:np.mean(abs(np.diff(z)))
                add(t+'_samefinger_step',(f(V[hi])+f(V[~hi]))/2); add(t+'_step',f(V))
                # does moving line stand out: hi moves, lo pedal or reverse
                hm=np.ptp(P[hi])>0; lm=np.ptp(P[~hi])>0
                if hm and not lm: add(t+'_movingHi_minus_pedal',V[hi].mean()-V[~hi].mean())
                if lm and not hm: add(t+'_movingLo_minus_pedal',V[~hi].mean()-V[hi].mean())
            i=max(j,i+1)
    # Alberti-like / wave: 4-note cell lh  low-mid-high-mid or low-high-mid-high
    for nm,H in(('lh',lh),('rh',rh)):
        for b in range(nb*2):
            for d in(2,1):
                ks=[b*8+d*z for z in range(4)]
                if all(k in H and len(H[k])==1 for k in ks) and (d==1 or not any(k+1 in H for k in ks)):
                    P=[H[k][0][0] for k in ks];V=[H[k][0][1] for k in ks]
                    if P[0]<P[1]<P[2]>P[3]>P[0]: nm2='wave'
                    elif P[0]<P[1]>P[2]<P[3] and P[2]>P[0]: nm2='alberti'
                    elif P[0]<P[1]<P[2]<P[3]: nm2='up'
                    else: continue
                    for z in range(4): add(f'{nm}_{nm2}_pos{z}',V[z]-np.mean(V))
    # ---- E runs: >=5 single RH tops monotone, spacing<=2 equal
    for i0 in range(1):
        ks=sorted(rh); i=0
        while i<len(ks)-4:
            if len(rh[ks[i]])>1 or ks[i+1]-ks[i]>1: i+=1; continue
            s=np.sign(rh[ks[i+1]][0][0]-rh[ks[i]][0][0]); j=i
            while s and j+1<len(ks) and len(rh[ks[j+1]])==1 and ks[j+1]-ks[j]==1 and np.sign(rh[ks[j+1]][0][0]-rh[ks[j]][0][0])==s: j+=1
            L=j-i+1
            if L>=5:
                V=[rh[k][0][1] for k in ks[i:j+1]]; P=[rh[k][0][0] for k in ks[i:j+1]]
                t='run_'+('up' if s>0 else 'down'); add(t+'_slope',np.polyfit(range(L),V,1)[0]); add(t+'_total',V[-1]-V[0]); add(t+'_n',L)
                r=rlev(ks[i]-16,ks[i]); 
                if r is not None: add(t+'_vs_before',np.mean(V)-r)
            i=max(j,i+1)
    # repeated melody notes / chords
    for nm,H in(('rh',rh),('lh',lh)):
        ks=sorted(H); i=0
        while i<len(ks)-2:
            j=i; same=lambda a,b:[x[0] for x in H[a]]==[x[0] for x in H[b]]
            while j+1<len(ks) and same(ks[j],ks[j+1]) and ks[j+1]-ks[j]<=4: j+=1
            L=j-i+1
            if L>=4:
                t=f'rep_{nm}_'+('chord' if len(H[ks[i]])>1 else 'note'); V=[np.mean([x[1] for x in H[k]]) for k in ks[i:j+1]]; K=np.array(ks[i:j+1])
                add(t+'_slope',np.polyfit(range(L),V,1)[0]); add(t+'_step',np.mean(abs(np.diff(V)))); 
                on=K%4==0
                if on.any() and (~on).any(): add(t+'_beat_minus_off',np.mean(np.array(V)[on])-np.mean(np.array(V)[~on]))
            i=max(j,i+1)
    # syncopation: rh onset at odd 8th/16th, next rh onset skips the beat ; vs neighbours
    for i in range(1,len(Tq)-1):
        k=Tq[i]; nx=Tq[i+1]; bt=(k//4+1)*4
        w=(top[Tq[i-1]][1]+top[nx][1])/2
        if k%4 and nx>bt and nx-k>=3: add('syncop_vs_neigh',top[k][1]-w)
        elif k%4==0 and nx-k>=3: add('onbeat_long_vs_neigh',top[k][1]-w)
    # comping: LH chords by beat position in bars where LH chords on several beats
    for b in range(nb):
        L=[(k%16,np.mean([x[1] for x in lh[k]]),len(lh[k])) for k in range(b*16,b*16+16) if k in lh]
        d={k:v for k,v,_ in L if k%4==0}
        if len(d)==4: add('lh_beat24_minus_13',(d[4]+d[12]-d[0]-d[8])/2)
        o=[v for k,v,_ in L if k%4==2]; e=[v for k,v,_ in L if k%4==0]
        if len(o)>=2 and len(e)>=2: add('lh_offbeat_minus_beat',np.mean(o)-np.mean(e))
        # stride: bass at 0/8, chord at 4/12
        if 0 in d and 4 in d and len(lh[b*16+4])>=2 and lh[b*16][0][0]<=lh[b*16+4][0][0]-5: add('stride_bass_minus_chord',d[0]-d[4])
    # RH thumb fills: single rh note >=5 below both neighbour tops on weak 16th/8th
    for i in range(1,len(Tq)-1):
        a,k,c=Tq[i-1:i+2]
        if len(rh[k])==1 and k-a<=2 and c-k<=2 and top[a][0]-top[k][0]>=5 and top[c][0]-top[k][0]>=5: add('rh_thumb_minus_tops',top[k][1]-(top[a][1]+top[c][1])/2)
    # leap up in melody
    for i in range(1,len(Tq)):
        a,k=Tq[i-1],Tq[i]
        if k-a<=4:
            s=top[k][0]-top[a][0]
            if s>=7: add('leap_up',top[k][1]-top[a][1])
            if s<=-7: add('leap_down',top[k][1]-top[a][1])
            if 0<s<=2: add('step_up',top[k][1]-top[a][1])
            if -2<=s<0: add('step_down',top[k][1]-top[a][1])
    # broken-chord fill of bar end (LH pickup into next bar)
    for b in range(nb-1):
        ks=[k for k in range(b*16+12,b*16+16) if k in lh]
        if len(ks)>=3 and (b+1)*16 in lh and b*16 in lh:
            V=[np.mean([x[1] for x in lh[k]]) for k in ks]; add('lh_pickup_slope',V[-1]-V[0]); add('lh_downbeat_after_fill',np.mean([x[1] for x in lh[(b+1)*16]])-np.mean([x[1] for x in lh[b*16]]))
    return R
