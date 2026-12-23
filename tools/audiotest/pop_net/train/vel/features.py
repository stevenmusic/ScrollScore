"""Score-only features for the velocity model. Written as plain loops over plain lists so that it ports 1:1 to JavaScript.
Units: 1 unit = 1/12 quarter note. See export/RUNTIME.md.
song_features(q, p, bpm, bars, compound=False)
  q: onset (units, sorted by (q,p), no duplicate (q,p)); p: MIDI pitch; bpm: QUARTER notes per minute
  bars: list of [start, length, beatLen] covering all onsets, in order (beatLen 12 for x/4, 18 for 6/8 9/8 12/8, 24 for x/2)"""
import math
def clip(x,a,b): return a if x<a else b if x>b else x
def lg(x): return math.log(1+x)
NOTE_F=['pitch','pRelMean','isTop','isBot','isSingle','fromTopN','fromBotN','toTop','toBot','gapUp','gapDn','octUp','octDn','sameAgo','sameNext','untilHigher','sinceHigher','untilLower','sinceLower','maxNear','minNear','rankNear','vlPrev','vlNext','topShare']
ONS_F=['lv0','lv1','lv2','lv3','lv4','barPos','sinB','cosB','sinBar','cosBar','comp','barQ','ioiPrevB','ioiNextB','ioiPrevS','ioiNextS','n','top','bot','span','topRel','botRel','dTopPrev','dTopNext','dBotPrev','dBotNext','topLoc','densPrev','densNext','densBar','repPrev','sim1','peakTop']
BAR_F=['empty','nNotes','nOns','perOns','meanP','topP','botP','zNotes','zTop','zBot','zMean','posRel','fromStart','fromEnd','s1','s2','s4','s8','sBest','sCount','sNext4','r1','r2','r4','r8','dNotes','dTop','dNotesN','dTopN','bpm','songN','secLen','lowShare']
PITCH_COLS=dict(note=[0],ons=[17,18],bar=[4,5,6]) # absolute-pitch columns: transposition by k adds k/12
def song_features(q,p,bpm,bars):
    n=len(q); spu=5.0/bpm                      # seconds per unit
    # --- onsets
    os=[];oe=[]                                # first note index / one past last
    i=0
    while i<n:
        j=i+1
        while j<n and q[j]==q[i]: j+=1
        os.append(i);oe.append(j);i=j
    m=len(os); oq=[q[a] for a in os]; top=[p[b-1] for b in oe]; bot=[p[a] for a in os]
    nb=len(bars); ob=[0]*m; k=0
    for o in range(m):
        while k<nb-1 and oq[o]>=bars[k+1][0]: k+=1
        ob[o]=k
    sp=0.0;st=0.0;sb=0.0
    for x in p: sp+=x
    for o in range(m): st+=top[o]; sb+=bot[o]
    mp=sp/n; mt=st/m; mb=sb/m
    # --- bars
    bn=[0]*nb;bo=[0]*nb;bs=[0.0]*nb;bt=[0.0]*nb;bb=[0.0]*nb;lo=[0]*nb;sets=[{} for _ in range(nb)];rh=[{} for _ in range(nb)]
    for o in range(m):
        b=ob[o];bo[b]+=1;bt[b]+=top[o];bb[b]+=bot[o];r=oq[o]-bars[b][0];rh[b][r]=1
        for i in range(os[o],oe[o]):
            bn[b]+=1;bs[b]+=p[i];sets[b][r*128+p[i]]=1
            if p[i]<48: lo[b]+=1
    def jac(A,B):
        if len(A)==0 or len(B)==0: return 0.0
        c=0
        for x in A:
            if x in B: c+=1
        return c/(len(A)+len(B)-c)
    ne=0;s=[0.0]*4;s2=[0.0]*4;V=[None]*nb
    for b in range(nb):
        if bn[b]==0: continue
        w=[lg(bn[b]*48.0/bars[b][1]),bt[b]/bo[b],bb[b]/bo[b],bs[b]/bn[b]];V[b]=w;ne+=1
        for j in range(4): s[j]+=w[j];s2[j]+=w[j]*w[j]
    mu=[x/ne for x in s];sd=[math.sqrt(max(0.0,s2[j]/ne-mu[j]*mu[j])) for j in range(4)]
    floor=[0.15,2.0,2.0,2.0]
    sd=[max(sd[j],floor[j]) for j in range(4)]
    def sim(D,a,b): return jac(D[a],D[b]) if 0<=a<nb and 0<=b<nb else 0.0
    BF=[]
    for b in range(nb):
        L=bars[b][1]
        best=0.0;cnt=0
        for a in range(b):
            x=jac(sets[a],sets[b])
            if x>best: best=x
            if x>=0.4: cnt+=1
        z=[0.0]*4
        if bn[b]: z=[(V[b][j]-mu[j])/sd[j] for j in range(4)]
        pv=V[b-1] if b>0 else None; nx=V[b+1] if b<nb-1 else None; me=V[b]
        d=lambda A,B,j:(A[j]-B[j])/sd[j] if A is not None and B is not None else 0.0
        e=bn[b]==0
        BF.append([1.0 if e else 0.0, lg(bn[b]*48.0/L), lg(bo[b]*48.0/L), 0.0 if e else bn[b]/bo[b],
          0.0 if e else (bs[b]/bn[b]-60)/12, 0.0 if e else (bt[b]/bo[b]-60)/12, 0.0 if e else (bb[b]/bo[b]-60)/12, z[0],z[1],z[2],z[3],
          b/max(1,nb-1), min(b,16)/16, min(nb-1-b,16)/16, sim(sets,b,b-1),sim(sets,b,b-2),sim(sets,b,b-4),sim(sets,b,b-8),best,lg(cnt),sim(sets,b,b+4),
          sim(rh,b,b-1),sim(rh,b,b-2),sim(rh,b,b-4),sim(rh,b,b-8), d(me,pv,0),d(me,pv,1),d(nx,me,0),d(nx,me,1), math.log(bpm/80.0), math.log(nb/80.0), math.log(L*spu/2.5), 0.0 if e else lo[b]/bn[b]])
    # --- onset features
    OF=[];lp=0;rp=0;lb=0;rb=0;l4=0;r4=0
    for o in range(m):
        t=oq[o];b=ob[o];S,L,B=bars[b];r=t-S;ph=r%B/B
        if r==0: lv=0
        elif r%B==0: lv=1 if (r*2==L or (B==12 and r==24 and L>36)) else 2
        elif (B!=18 and r*2%B==0) or (B==18 and r%6==0): lv=3
        else: lv=4
        f=[0.0]*5;f[lv]=1.0
        ip=t-oq[o-1] if o>0 else 48; inx=oq[o+1]-t if o<m-1 else 48
        c=oe[o]-os[o];T=top[o];W=bot[o]
        while oq[lp]<t-12: lp+=1                 # [t-12,t)
        while rp<m and oq[rp]<=t+12: rp+=1        # (t,t+12]
        while oq[lb]<t-48: lb+=1
        while rb<m and oq[rb]<=t+48: rb+=1
        sT=0.0;mx=0
        for j in range(lb,rb):
            sT+=top[j]
            if top[j]>mx: mx=top[j]
        while oq[l4]<t-24: l4+=1
        while r4<m and oq[r4]<=t+24: r4+=1
        rep=0
        if o>0:
            a=os[o-1];z=oe[o-1]
            for i in range(os[o],oe[o]):
                for j in range(a,z):
                    if p[i]==p[j]: rep+=1
        s1=0.0
        if b>0:
            for i in range(os[o],oe[o]):
                if (r*128+p[i]) in sets[b-1]: s1+=1
        wb=2*math.pi*ph;wl=2*math.pi*r/L
        OF.append(f+[r/L,math.sin(wb),math.cos(wb),math.sin(wl),math.cos(wl),1.0 if B==18 else 0.0,L/48.0,
          lg(min(ip,96)/3.0),lg(min(inx,96)/3.0),math.log(clip(ip*spu,.03,4.0)),math.log(clip(inx*spu,.03,4.0)),
          lg(c),(T-60)/12,(W-60)/12,(T-W)/12,(T-mt)/12,(W-mb)/12,
          clip(T-top[o-1],-24,24)/12 if o>0 else 0.0, clip(top[o+1]-T,-24,24)/12 if o<m-1 else 0.0,
          clip(W-bot[o-1],-24,24)/12 if o>0 else 0.0, clip(bot[o+1]-W,-24,24)/12 if o<m-1 else 0.0,
          (T-sT/(rb-lb))/12, lg(o-lp), lg(rp-o-1), lg((oe[rb-1]-os[lb])/8.0), rep/c, s1/c, 1.0 if T==mx else 0.0])
    # --- note features
    NF=[None]*n;H=48                            # horizon of role timers
    def cap(x): return lg(min(x,H)/3.0)
    lo_=0;hi_=0
    for o in range(m):
        t=oq[o];a=os[o];z=oe[o];c=z-a
        while oq[lo_]<t-12: lo_+=1
        while hi_<m and oq[hi_]<=t+12: hi_+=1
        na=os[lo_];nz=oe[hi_-1]
        mx=0;mn=200
        for i in range(na,nz):
            if p[i]>mx: mx=p[i]
            if p[i]<mn: mn=p[i]
        for i in range(a,z):
            P=p[i];below=0
            for j in range(na,nz):
                if p[j]<P: below+=1
            sa=H;sn=H;uh=H;sh=H;ul=H;sl=H
            j=o-1
            while j>=0 and t-oq[j]<H:
                dt=t-oq[j]
                if sh==H and top[j]>P: sh=dt
                if sl==H and bot[j]<P: sl=dt
                if sa==H:
                    for k in range(os[j],oe[j]):
                        if p[k]==P: sa=dt
                if sh<H and sl<H and sa<H: break
                j-=1
            j=o+1
            while j<m and oq[j]-t<H:
                dt=oq[j]-t
                if uh==H and top[j]>P: uh=dt
                if ul==H and bot[j]<P: ul=dt
                if sn==H:
                    for k in range(os[j],oe[j]):
                        if p[k]==P: sn=dt
                if uh<H and ul<H and sn<H: break
                j+=1
            v0=0;v1=0
            if o>0:
                g=99
                for k in range(os[o-1],oe[o-1]):
                    if abs(P-p[k])<g: g=abs(P-p[k]);v0=P-p[k]
            if o<m-1:
                g=99
                for k in range(os[o+1],oe[o+1]):
                    if abs(P-p[k])<g: g=abs(P-p[k]);v1=p[k]-P
            ou=0.0;od=0.0
            for k in range(a,z):
                if p[k]==P+12: ou=1.0
                if p[k]==P-12: od=1.0
            NF[i]=[(P-60)/12,(P-mp)/12,1.0 if i==z-1 else 0.0,1.0 if i==a else 0.0,1.0 if c==1 else 0.0,min(z-1-i,4)/4.0,min(i-a,4)/4.0,
              (top[o]-P)/12,(P-bot[o])/12,clip(p[i+1]-P,0,24)/12 if i<z-1 else 0.0,clip(P-p[i-1],0,24)/12 if i>a else 0.0,ou,od,
              cap(sa),cap(sn),cap(uh),cap(sh),cap(ul),cap(sl),(mx-P)/12,(P-mn)/12,below/max(1,nz-na-1),clip(v0,-12,12)/12,clip(v1,-12,12)/12,
              (i-a+0.5)/c]
    return NF,OF,BF,os,oe,ob
def simple_bars(q,L=48,B=12):
    nb=int(q[-1]//L)+1
    return [[b*L,L,B] for b in range(nb)]
