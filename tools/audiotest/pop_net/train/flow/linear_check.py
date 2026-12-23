import json,numpy as np,sys
# 反轉率:最高音的實際每拍長度,相鄰兩拍變化(<th 不算)反向的比例;偏離:起音離平滑線
def go(lb,names,th=.01):
    A=[];M=[];I=[];D=[];W=[]
    for s in names:
        try:d=json.load(open(f'/home/user/work/app/nn/{lb}/{s}.json'))
        except:continue
        b=np.array(d['beats']);nm=240/d['bpm'];q=np.arange(len(b))*.25;on={}
        for n in d['notes']:
            if n[0] not in on or n[1]>on[n[0]][1]:on[n[0]]=n
        T=np.array(sorted(on));p=np.array([on[t][4] for t in T]);act=np.interp(T,q,b)+p;g=np.arange(np.ceil(T[0]*4)/4+1,T[-1]-2,.25)
        if len(g)<20:continue
        def f(z,th):
            v=np.log(np.diff(z)/(.25*nm));dv=np.diff(v);k=dv[np.abs(dv)>th];return np.mean(np.sign(k[1:])!=np.sign(k[:-1])) if len(k)>4 else np.nan,np.median(np.abs(dv))*100,np.percentile(np.abs(dv),90)*100,v
        r=f(np.interp(g,T,act),th);r2=f(np.interp(g,T,act),.001);r3=f(np.interp(g,q,b),.0005)
        v=r[3];A.append((r[0],r2[0],r3[0],r[1],r[2],np.std(v)*100,np.max(np.convolve(np.diff(v),[1],'same'))*100));D.append(np.percentile(np.abs(p)*1000,[50,90,99]))
        x=np.diff(T);io=np.diff(act)/x/nm;eq=(np.abs(x[1:]-x[:-1])<1e-5)&(x[1:]*nm<.26);I+=list(np.abs(np.diff(np.log(io)))[eq]*100)
    A=np.array(A);print(lb,len(A),'反轉>1%% %.2f >.1%% %.2f 線 %.2f | 相鄰拍差 med %.2f p90 %.2f | sd %.2f 最大加快 %.1f'%tuple(np.nanmedian(A,0)),'| 起音偏離 p50/90/99',np.round(np.median(D,0),1),'| 快速音 med/p90 %.2f %.2f'%tuple(np.percentile(I,[50,90])))
for l in sys.argv[2:]:go(l,open(sys.argv[1]).read().split())
