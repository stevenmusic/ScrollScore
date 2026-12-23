import json,pickle,sys,os,numpy as np
from multiprocessing import Pool
from feats import feats
W='/home/user/work/';names=open(W+'v76.txt').read().split()
def bias():  # per-key transcription bias estimated from all songs: leave 0
    return 0
def one(a):
    kind,x=a
    if kind=='big':
        s=x;q=np.round(np.asarray(s['q'])/3).astype(int);o=feats(q,s['p'],s['v'])
    elif kind=='hum':
        j=np.array(json.load(open(W+f'app/xml/{x}.json'))['notes']);o=feats(j[:,0].astype(int),j[:,1],j[:,2])
    else:
        f=W+f'app/nn/{kind}/{x}.json'
        if not os.path.exists(f): return None
        j=np.array([z[:5] for z in json.load(open(f))['notes']]);o=feats(np.round(j[:,0]*16).astype(int),j[:,1],j[:,2])
    return {k:(np.mean(v),len(v)) for k,v in o.items()}
if __name__=='__main__':
    kinds=['hum']+(sys.argv[1].split(',') if len(sys.argv)>1 else ['old','nn'])
    res={}
    with Pool(4) as P:
        if os.path.exists('big.pkl') and '-f' not in sys.argv: big=pickle.load(open('big.pkl','rb'))
        else:
            S=[s for s in pickle.load(open(W+'pop.pkl','rb')) if s['fold']>=2 and s['tern']<.1]
            big=P.map(one,[('big',s) for s in S],8);pickle.dump(big,open('big.pkl','wb'));print('big',len(big))
        for k in kinds: res[k]=P.map(one,[(k,n) for n in names],2)
    keys=sorted({k for r in res['hum'] if r for k in r})
    def st(L,k,mn=3):
        x=[r[k][0] for r in L if r and k in r and r[k][1]>=mn]
        return (np.median(x),np.percentile(x,25),np.percentile(x,75),len(x)) if len(x)>=6 else None
    print('%-34s %-28s'%('measure','human big med [q1 q3] n'),' '.join('%-24s'%k for k in kinds))
    for k in keys:
        b=st(big,k,2)
        if not b: continue
        r='%-34s %6.2f [%6.2f %6.2f] %4d '%(k,*b)
        for d in kinds:
            s=st(res[d],k,1 if 'ost' in k or 'rot' in k or 'run' in k else 2);r+='| %6.2f [%6.2f %6.2f] %3d'%s if s else '|'+' '*26
        print(r)
