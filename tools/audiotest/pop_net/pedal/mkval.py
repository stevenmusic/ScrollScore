import sys,pickle,random
sys.path.insert(0,'/home/user/ScrollScore/tools/audiotest')
import pop_cover_to_xml as C
from multiprocessing import Pool
S=pickle.load(open('/root/work/pop.pkl','rb'))
T={l.split('\t')[0]:l.strip().split('\t')[1:] for l in open('/mnt/project-files/human_eval/song_timing.tsv') if not l.startswith('#')}
ex=set(open('/mnt/project-files/human_eval/pop_exclude.txt').read().split())
L=[s['name'] for s in S if s['fold']==1 and s['name'] not in ex and s['name'][:7]!='src_004' and T[s['name']][2]=='真人速度']
random.seed(7);random.shuffle(L);print(len(L))
def f(n):
    src,num=n.rsplit('_',1)
    return C.convert(f'/root/work/pop/Pop1K7/midi_analyzed/{src}/{num}.mid',f'/root/work/xml/{n}.musicxml',f'/root/work/xml/{n}.json','Pop cover '+n)
with Pool(4) as P:print(sum(P.map(f,L[:60])))
open('/root/work/val.txt','w').write('\n'.join(L[:60]))
