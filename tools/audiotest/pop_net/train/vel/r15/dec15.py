import sys
# round 7: same decoder, more regularisation. DROP dropout, XN noise on the memory inputs (own mistakes at generation), WD weight decay, GRID=1 adds the fixed-tempo songs at low rate
import os,sys;sys.path[:0]=['/home/user/work/vel/r3'];src=open('/home/user/work/vel/r3/dec.py').read();NI=int(os.environ.get('NI',44));src=src.replace('def prep(D):','def prep(D):\n    for d in D:d["X"]=d["X"][:,:NX]')
E=lambda k,d:float(os.environ.get(k,d))
src=src.replace('/home/user/work/vel/r3/dec32.pkl','/home/user/work/vel/r15/dec.pkl').replace('NX=32',f'NX={NI}').replace("f'r3/{tag}.pt'","f'r15/{tag}.pt'").replace('net=Dec(h,K,uh=uh,um=um,gru=gru)',f"net=Dec(h,K,uh=uh,um=um,gru=gru,drop={E('DROP',.1)})").replace('weight_decay=1e-2',f"weight_decay={E('WD',.01)}").replace("X=f('tX');mk","X=f('tX');X=X+torch.randn_like(X)*net.xs*%g;mk"%E('XN',0))
exec(compile(src,'dec7','exec'))
