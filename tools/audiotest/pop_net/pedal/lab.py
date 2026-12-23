# 每個十六分格:踏板有沒有在這一格放開(= 還在響的弦大多在這一格被收掉),放開比這一格的起音晚幾秒
import pickle,numpy as np
def bars(s):
    b=s['beats'];sl=np.interp(np.arange(len(b)*4-3)/4,np.arange(len(b)),b);return sl
def lab(s,early=.03):
    sl=bars(s);n=len(sl)-1;t=s['t'];e=t+s['dur'];p=s['p'];nx={};cut=np.zeros(len(t),bool)
    for i in np.argsort(-t,kind='stable'):
        if p[i] in nx and nx[p[i]]<=e[i]+.05:cut[i]=1
        nx[p[i]]=t[i]
    q=np.clip(np.round(s['q']/3).astype(int),0,n-1)
    ke=np.clip(np.searchsorted(sl,e+early,side='right')-1,0,n-1)
    snd=np.zeros(n);end=np.zeros(n);dl=[[] for _ in range(n)]
    for i in range(len(t)):
        a,b=q[i]+1,ke[i]
        if cut[i]:snd[a:b]+=1          # 被同音重彈切掉:只算到前一格
        else:
            snd[a:b+1]+=1
            if b>=a:end[b]+=1;dl[b].append(e[i])
    return sl,n,q,ke,cut,snd,end,np.array([np.median(x)-sl[k] if len(x) else np.nan for k,x in enumerate(dl)])
if __name__=='__main__':
    T={l.split('\t')[0]:l.strip().split('\t')[1:] for l in open('/mnt/project-files/human_eval/song_timing.tsv') if not l.startswith('#')}
    S=[s for s in pickle.load(open('/root/work/pop.pkl','rb')) if s['fold']>1 and s['name'][:7]!='src_004'];print(len(S))
    H=np.zeros(11);D=[];rate=[];Dt=[]
    for s in S[::3]:
        sl,n,q,ke,cut,snd,end,d=lab(s);k=snd>=3;f=end[k]/snd[k];H+=np.histogram(f,np.linspace(0,1.0001,12))[0]
        r=(snd>=2)&(end/np.maximum(snd,1)>=.5)&(end>=2);has=np.zeros(n,bool);has[q]=1
        D+=list(d[r&has]);rate.append((r.sum()/n*16,np.mean(has[r]),np.median(d[r&has]),np.median(np.diff(sl)),np.mean(end[r].sum()/max(1,end.sum()))))
    print('收掉比例分布',(H/H.sum()).round(3));print('延遲(秒)',np.percentile(D,[5,10,25,50,75,90]).round(3))
    r=np.array(rate);print('每首:放開/小節, 落在有起音的格, 延遲, 格長, 放鍵裡有多少在放開格',np.percentile(r,[10,50,90],0).round(3));print('延遲 vs 格長 r',np.corrcoef(r[:,2],r[:,3])[0,1])
