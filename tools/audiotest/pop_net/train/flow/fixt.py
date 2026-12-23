import sys,re,pickle
NM=[s['name'] for s in pickle.load(open('/home/user/work/pop.pkl','rb'))]
W=open(f'/home/user/work/{sys.argv[1]}.txt').read().split()
for o in pickle.load(open('/home/user/work/t2/d.pkl','rb')):
    n=NM[o['i']]
    if n in W:
        f=f'/home/user/work/app/xml/{n}.musicxml';s=open(f).read();b='%.2f'%(60/o['per']);s=re.sub(r'(<sound[^>]*tempo=")[\d.]+',r'\g<1>'+b,s);s=re.sub(r'(<per-minute>)[\d.]+',r'\g<1>'+b,s);open(f,'w').write(s)
