# inner line: voice below the top moving by step (<=2 semitones) same direction over >=3 successive onsets (gap<=8 sixteenths), top static or absent change
import json,pickle,sys,numpy as np
from collections import defaultdict
from multiprocessing import Pool
from feats import groups
W='/home/user/work/';names=open(W+'v76.txt').read().split()
def L(q,p,v):
    R=defaultdict(list);G=groups(q,p,v);Q=sorted(G)
    rt=[(k,[x for x in G[k] if x[0]>=60][-1:]) for k in Q]; rt=[(k,x[0]) for k,x in rt if x]
    tq=np.array([k for k,_ in rt]);tv=np.array([x[1] for _,x in rt]);tp=np.array([x[0] for _,x in rt])
    lq=np.array([k for k in Q for x in G[k] if x[0]<60]);lv=np.array([x[1] for k in Q for x in G[k] if x[0]<60])
    # overall level: LH vs RH top per bar
    for b in range(Q[-1]//16+1):
        a=tv[(tq>=b*16)&(tq<b*16+16)];c=lv[(lq>=b*16)&(lq<b*16+16)]
        if len(a)>1 and len(c)>3: R['lh_below_mel_allbars'].append(a.mean()-c.mean())
    used=set()
    for i,k in enumerate(Q):
        for x in G[k]:
            if (k,x[0]) in used: continue
            if x[0]==G[k][-1][0] and x[0]>=60: continue
            for s in(1,-1):
                ch=[(k,x)];kk,xx=k,x
                while True:
                    nx=None
                    for k2 in Q[Q.index(kk)+1:Q.index(kk)+17] if False else [z for z in range(kk+1,kk+9) if z in G]:
                        c=[y for y in G[k2] if 1<=s*(y[0]-xx[0])<=2 and not(y[0]==G[k2][-1][0] and y[0]>=60)]
                        st=[y for y in G[k2] if y[0]==xx[0]]
                        if c and not st: nx=(k2,c[0]);break
                        if st: kk2=k2
                    if not nx: break
                    ch.append(nx);kk,xx=nx
                # require clean: consecutive spacing equal
                if len(ch)>=4:
                    d=np.diff([c[0] for c in ch])
                    if d.max()<=8 and d.min()>=2 and len(set(d))==1:
                        for c in ch: used.add((c[0],c[1][0]))
                        T=np.array([c[0] for c in ch]);V=np.array([c[1][1] for c in ch]);P=[c[1][0] for c in ch]
                        o=[y[1] for (kq,y) in ch for y in []]
                        oth=[];
                        for kq,y in ch:
                            for z in G[kq]:
                                if z[0]!=y[0] and not(z[0]==G[kq][-1][0] and z[0]>=60): oth.append(z[1])
                        # nearby same register non-line notes
                        nr=[z[1] for kq in range(T[0],T[-1]+1) if kq in G for z in G[kq] if (kq,z[0]) not in used and abs(z[0]-np.mean(P))<=9 and not(z[0]==G[kq][-1][0] and z[0]>=60)]
                        t='bass' if np.mean(P)<48 else 'inner'
                        if len(nr)>=3: R[f'line_{t}_{"up" if s>0 else "dn"}_vs_near'].append(V.mean()-np.mean(nr))
                        if len(oth)>=2: R[f'line_{t}_vs_same_onset'].append(V.mean()-np.mean(oth))
                        R[f'line_{t}_slope_{"up" if s>0 else "dn"}'].append(np.polyfit(range(len(V)),V,1)[0])
    return {k:(np.mean(v),len(v)) for k,v in R.items()}
def one(a):
    k,x=a
    if k=='big': return L(np.round(np.asarray(x['q'])/3).astype(int),x['p'],x['v'])
    if k=='hum': j=np.array(json.load(open(W+f'app/xml/{x}.json'))['notes']);return L(j[:,0].astype(int),j[:,1],j[:,2])
    j=np.array(json.load(open(W+f'app/nn/{k}/{x}.json'))['notes']);return L(np.round(j[:,0]*16).astype(int),j[:,1],j[:,2])
if __name__=='__main__':
    S=[s for s in pickle.load(open(W+'pop.pkl','rb')) if s['fold']>=2 and s['tern']<.1][::3]
    with Pool(4) as P:
        r={'big':P.map(one,[('big',s) for s in S],4)}
        for k in('hum','old','nn'): r[k]=P.map(one,[(k,n) for n in names],2)
    for k in sorted({k for x in r['big'] for k in x}):
        o=k.ljust(26)
        for d in r:
            x=[y[k][0] for y in r[d] if k in y]
            o+=f'| {d} '+('%6.2f [%6.2f %6.2f] %3d'%(np.median(x),*np.percentile(x,[25,75]),len(x)) if len(x)>4 else '-')
        print(o)
