# Pop1K7 -> per-song arrays. onset quantised to 1/12 beat per beat-grid choice; raw onset seconds kept.
import mido,os,glob,hashlib,numpy as np,pickle,sys
from multiprocessing import Pool
D='/home/user/work/data/Pop1K7/midi_analyzed/'
GR={4:[0,3,6,9],3:[0,4,8],6:[0,2,4,6,8,10],8:None}
def load(p):
    m=mido.MidiFile(p);tpb=m.ticks_per_beat;tk=0;tp=[];bpm=None;ch=[]
    for x in m.tracks[0]:
        tk+=x.time
        if x.type=='set_tempo':tp.append((tk/tpb,x.tempo))
        if x.type=='marker':
            if x.text.startswith('global_bpm'):bpm=int(x.text.split('_')[-1])
            elif x.text.count('_')==2: ch.append((tk/tpb,x.text))
    B=[0.];S=[0.];T=[5e5]
    for b,t in tp:
        s=S[-1]+(b-B[-1])*T[-1]/1e6
        if b==B[-1]:T[-1]=t
        else:B.append(b);S.append(s);T.append(t)
    B,S,T=map(np.array,(B,S,T))
    f=lambda b:(lambda i:S[i]+(b-B[i])*T[i]/1e6)(np.searchsorted(B,b,side='right')-1)
    tk=0;on={};N=[]
    for x in m.tracks[1]:
        tk+=x.time;b=tk/tpb
        if x.type=='note_on' and x.velocity>0:on.setdefault(x.note,[]).append((b,x.velocity))
        elif x.type in('note_off','note_on') and on.get(x.note):
            b0,v=on[x.note].pop(0);N.append((b0,x.note,v,b))
    N.sort();a=np.array(N,float);return a,f,bpm,ch
def quant(b):
    q=np.zeros(len(b),int);res=np.zeros(len(b));bi=np.floor(b+1/8).astype(int);kinds={}
    for k in np.unique(bi):
        ix=np.where(bi==k)[0];x=(b[ix]-k)*12
        best=None
        for g,pen in((4,0.),(3,.35),(6,.6)):
            G=np.array(GR[g]+[12]);d=np.abs(x[:,None]-G[None]);j=d.argmin(1);e=np.sqrt((d.min(1)**2).mean())+pen
            if best is None or e<best[0]:best=(e,G[j],g)
        q[ix]=k*12+best[1];res[ix]=x-best[1];kinds[k]=best[2]
    return q,res/12,kinds
def one(p):
    n='_'.join(p.split('/')[-2:])[:-4]
    try:
        a,f,bpm,ch=load(p)
        if len(a)<200:return None
        q,res,kinds=quant(a[:,0]);t=f(a[:,0]);e=f(a[:,3]);nb=int(a[:,0].max())+2
        beats=f(np.arange(nb+1.))
        # merge duplicate (q,pitch): keep loudest
        o=np.lexsort((-a[:,2],a[:,1],q));k=np.ones(len(o),bool);qq,pp=q[o],a[o,1];k[1:]=(np.diff(qq)!=0)|(np.diff(pp)!=0);o=o[k]
        key=n.split('_')  # src_001_12
        name=key[0]+'_'+key[1]+'_'+key[2]
        h=int(hashlib.md5(name.encode()).hexdigest(),16)%10
        return dict(name=name,q=q[o].astype(np.int32),p=a[o,1].astype(np.int16),v=a[o,2].astype(np.float32),t=t[o].astype(np.float64),dur=(e-t)[o].astype(np.float32),res=res[o].astype(np.float32),beats=beats,bpm=bpm,ch=ch,fold=h,tern=np.mean([g!=4 for g in kinds.values()]))
    except Exception as x: return (p,repr(x))
if __name__=='__main__':
    fs=sorted(glob.glob(D+'*/*.mid'))
    with Pool(4) as P:R=P.map(one,fs,chunksize=16)
    bad=[r for r in R if isinstance(r,tuple)];S=[r for r in R if isinstance(r,dict)]
    print(len(fs),'ok',len(S),'bad',bad[:3],len(bad));pickle.dump(S,open('/home/user/work/pop.pkl','wb'))
    r=np.concatenate([s['res'] for s in S]);print('residual beats pct',np.percentile(np.abs(r),[50,75,90,99]).round(3),'notes',len(r))
    print('bpm',np.percentile([s['bpm'] for s in S],[5,25,50,75,95]),'ternary share',np.percentile([s['tern'] for s in S],[25,50,75,90]).round(2))
    print('test',sum(s['fold']==0 for s in S))
    sd=[];ac=[];sdn=[]
    for s in S:
        ib=np.diff(s['beats'])[4:-4]; 
        if len(ib)<40: continue
        y=np.log(ib);y=y-np.array([np.median(y[max(0,i-8):i+9]) for i in range(len(y))]);sd.append(y.std());ac.append(np.corrcoef(y[1:],y[:-1])[0,1])
    print('tracker IBI log sd',np.percentile(sd,[10,50,90]).round(3),'lag1',np.percentile(ac,[10,50,90]).round(2))
    v=[s['v'].std() for s in S];print('vel sd',np.percentile(v,[5,50,95]).round(1),'vel mean',np.percentile([s['v'].mean() for s in S],[5,50,95]).round(1))
    t=np.concatenate([(s['t']-1.5)/0.032 for s in S[:400]]);print('32ms grid err',np.abs(t-t.round()).mean().round(3),'(0.25=no grid)')
