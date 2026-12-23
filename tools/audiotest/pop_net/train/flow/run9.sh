for i in ${SEEDS:-0 1 2}; do SD=$i python3 d9.py > /tmp/n$i || exit 1; done; python3 - <<'E'
import glob,os
R={}
for i in os.environ.get('SEEDS','0 1 2').split():
    for l in open('/tmp/n'+i):
        if l.startswith('ROW'):a,b=l[4:].split('|');v=[float(x) for x in b.split()];R.setdefault(a,[]).append(v)
print('%-26s human: half onset | even: half onset | ac1'%'')
for a,v in R.items():m=[sum(x)/len(v) for x in zip(*v)];print('%-26s %.3f %.3f | %.3f %.3f | %.2f'%(a,*m),[x[3] for x in v])
E
