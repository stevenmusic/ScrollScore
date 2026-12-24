"""balance between hands/voices: per song level of each voice relative to the melody, App vs the same song's real player. dirb.py label..."""
import sys;a0=sys.argv[1:];exec(open('/home/user/work/app/dirm.py').read().split("if __name__")[0]);LB=a0
L=[n for n in L if all(os.path.exists(f'/home/user/work/app/nn/{l}/{n}.json') for l in LB)]
def cat(X):
    g=defaultdict(list)
    for x in X:g[x[0]].append(x)
    out=[]
    for s in g:
        c=sorted(g[s],key=lambda x:x[1]);lo=[x for x in c if x[1]<60];hi=[x for x in c if x[1]>=60];M=any(x[3] for x in c)
        for x in c:
            if x[3]:k='mel'
            elif x[1]>=60:k='rh_under' if M else 'rh_alone'
            elif len(lo)==1:k='lh_with' if M else 'lh_alone'
            elif x is lo[0]:k='lh_bot'
            else:k='lh_up'
            out.append((k,x))
    return out
C=['rh_under','rh_alone','lh_with','lh_alone','lh_bot','lh_up'];T={}
for l in LB+['human']:
    for n in L:
        i=4 if l=='human' else 2;c=cat(pr(LB[0] if l=='human' else l,n));d=defaultdict(list)
        for k,x in c:d[k].append(x[i])
        T.setdefault(l,[]).append([np.mean(d[k])-np.mean(d['mel']) if len(d[k])>9 and len(d['mel'])>9 else np.nan for k in C]+[np.mean([x[i] for _,x in c if x[1]<60])-np.mean([x[i] for _,x in c if x[1]>=60])])
print('level vs melody',*C,'LH-RH');H=np.array(T['human'])
for l in T:
    A=np.array(T[l]);print('%-8s'%l,*['%8.2f'%v for v in np.nanmedian(A,0)])
    if l!='human':
        print('  corr  ',*['%8.2f'%np.corrcoef(A[ok,j],H[ok,j])[0,1] for j in range(7) for ok in [~np.isnan(A[:,j]+H[:,j])]]);print('  abserr',*['%8.2f'%v for v in np.nanmean(abs(A-H),0)],'slope',*['%.2f'%np.polyfit(A[ok,j],H[ok,j],1)[0] for j in range(7) for ok in [~np.isnan(A[:,j]+H[:,j])]])
