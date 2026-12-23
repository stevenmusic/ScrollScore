import pickle,json,sys,numpy as np
sys.path.insert(0,'/home/user/work/timing')
from common import *
hum={l.split('\t')[0] for l in open('/mnt/project-files/human_eval/song_timing.tsv') if l.rstrip().endswith('真人速度')}
A={r['i']:r for r in pickle.load(open('/home/user/work/timing/a.pkl','rb'))};O=[]
for s in songs():
    if s['name'] in hum and s['split'] in('train','val') and s['i'] in A:
        r=A[s['i']];o=np.lexsort((s['p'],s['q']))
        O.append(dict(n=s['name'],sp=s['split'],q=np.array(s['q'])[o].tolist(),p=np.array(s['p'])[o].tolist(),bpm=60/float(r['per']),b0=int(r['b0']),B=np.round(r['B'],4).tolist()))
json.dump(O,open('/home/user/work/timing/r5/s.json','w'));print(len(O))
