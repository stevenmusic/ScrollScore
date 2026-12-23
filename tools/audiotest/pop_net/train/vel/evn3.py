import pickle,sys,numpy as np;sys.path.insert(0,'.')
from eval_gen import *
ex={l.split()[0] for l in open('/mnt/project-files/human_eval/pop_exclude.txt') if l.strip() and l[0]!='#'}
hum={l.split('\t')[0] for l in open('/mnt/project-files/human_eval/song_timing.tsv') if l.rstrip().endswith('真人速度')}
V=[r for r in pickle.load(open('val.pkl','rb')) if r['kind']=='base' and r['name'] not in ex]
for t in sys.argv[1:]:
    net=load(t)
    for nm,R in(('human',[r for r in V if r['name'] in hum]),('grid',[r for r in V if r['name'] not in hum])):
        P=predict(net,R);print(t,nm,len(R),'mse %.4f'%np.mean([((m-r['y'])**2).mean() for r,(m,_) in zip(R,P)]),table([corr(r,r['v'].astype(float),m) for r,(m,_) in zip(R,P)],CK),'sd ratio %.2f'%np.median([m.std()/r['y'].std() for r,(m,_) in zip(R,P)]))
