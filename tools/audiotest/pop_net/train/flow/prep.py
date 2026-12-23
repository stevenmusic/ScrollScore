import sys,pickle,numpy as np;sys.path.insert(0,'/home/user/work/timing')
from common import *;import feata
from multiprocessing import Pool
rd=lambda f:[l.split()[0] for l in open(f) if l.strip() and l[0]!='#']
hum={l.split('\t')[0] for l in open('/mnt/project-files/human_eval/song_timing.tsv') if l.rstrip().endswith('真人速度')}
ex=set(rd('/mnt/project-files/human_eval/pop_exclude.txt'));te=set(rd('/mnt/project-files/human_eval/pop_test.txt'));vs=set(rd('/home/user/work/vs.txt'));vf=set(rd('/home/user/work/vf.txt'))
def one(a):
    s,r=a;o=feata.one((s,r));nb=r['nb'];q=s['q']-r['b0']*12;b=np.minimum(q//12,nb-1);v=s['v'].astype(float)
    # velocity per beat (z in song): all notes, melody, lowest; carried over empty beats
    z=(v-v.mean())/(v.std()+1e-6);V=np.zeros((nb,3),np.float32);p=s['p']
    for k in range(nb):
        i=np.nonzero(b==k)[0]
        if len(i):V[k]=(z[i].mean(),z[i[p[i].argmax()]],z[i[p[i].argmin()]])
        elif k:V[k]=V[k-1]
    o.update(nb=nb,V=V,split=s['sp2'],q=q.astype(np.int32),p=p,v=v,t=s['t'],B=r['B'],Bf=r['Bf'],per=r['per'],b0=r['b0'],e=r['e'],bpm=60/r['per']);return o
if __name__=='__main__':
    S={}
    for s in songs():
        n=s['name']
        if n not in hum:continue
        s['sp2']='test' if n in te else 'drop' if n in ex or s['split']=='drop' else 'vs' if n in vs else 'vf' if n in vf else 'x' if s['fold']==1 else 'train';S[s['i']]=s
    R=pickle.load(open('/home/user/work/timing/a.pkl','rb'));T=[(S[r['i']],r) for r in R if r['i'] in S and S[r['i']]['sp2']!='drop']
    with Pool(4) as P:O=P.map(one,T,chunksize=8)
    O=[o for o in O if o['ok'].mean()>=.5]
    import collections;print(collections.Counter(o['split'] for o in O));pickle.dump(O,open('/home/user/work/t2/d.pkl','wb'))
