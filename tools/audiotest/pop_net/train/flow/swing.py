# 一句(16 拍)裡最快和最慢差多少:python3 swing.py 版本...;human = Pop1K7 真人拍點(先高斯平滑,拍點有雜訊)
import json,pickle,numpy as np,sys
from scipy.ndimage import gaussian_filter1d as G
H={s['name']:s for s in pickle.load(open('/home/user/work/pop.pkl','rb'))}
def sw(b,sg):
    v=-np.log(np.diff(np.asarray(b,float)))
    v=v[4:-12]
    if len(v)<32:return None
    m=np.median(v);v=np.clip(v,m-.25,m+.25);s=G(v,sg)
    r=[np.ptp(s[i:i+16]) for i in range(0,len(s)-16,4)];return np.percentile(r,[25,50,75,90])*100
N=open('/home/user/work/vv.txt').read().split()
for sg in(1.5,2.5):
    R={}
    for l in['human']+sys.argv[1:]:
        o=[]
        for n in N:
            try:b=H[n]['beats'] if l=='human' else json.load(open(f'/home/user/work/app/nn/{l}/{n}.json'))['beats']
            except Exception:continue
            x=sw(b,sg)
            if x is not None:o.append(x)
        o=np.array(o);print(sg,'%-8s'%l,len(o),'一句內最快-最慢%: 句 p25/50/75/90',np.round(np.median(o,0),1),'各歌中位數的 p25/75',np.round(np.percentile(o[:,1],[25,75]),1))
