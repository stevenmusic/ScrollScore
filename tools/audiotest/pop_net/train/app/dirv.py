"""vertical balance and repeats: dirv.py label..."""
import sys;a0=sys.argv[1:];exec(open('/home/user/work/app/dirm.py').read().split("if __name__")[0]);LB=a0
L=[n for n in L if all(os.path.exists(f'/home/user/work/app/nn/{l}/{n}.json') for l in LB)]
def m(X,i):
    g=defaultdict(list)
    for x in X:g[x[0]].append((x[1],x[i],x[3]))
    tb=[];inn=[];tl=[];bot=[]
    for s in g:
        c=sorted(g[s])
        if len(c)>1:tb.append(c[-1][1]-c[0][1]);tl.append(c[-1][1]-np.mean([v for _,v,_ in c[:-1]]))
        if len(c)>3:inn.append(np.std([v for _,v,_ in c[1:-1]]));bot.append(c[0][1]-np.mean([v for _,v,_ in c[1:-1]]))
    b=defaultdict(dict)
    for x in X:b[x[0]//16][(x[0]%16,x[1])]=x[i]
    k=sorted(b);r=[];ab=[]
    for i_,q in enumerate(k):
        for w in k[max(0,i_-32):i_]:
            C=set(b[q])&set(b[w])
            if len(C)>=8 and len(C)>=.95*max(len(b[q]),len(b[w])):
                x=np.array([b[q][c] for c in C]);y=np.array([b[w][c] for c in C]);r.append(np.corrcoef(x,y)[0,1]);ab.append(np.std(x-y)/2**.5);break
    M=[x[i] for x in X if x[3]];O=[x[i] for x in X if not x[3]]
    return [np.mean(tl),np.mean(inn) if inn else np.nan,np.mean(bot) if bot else np.nan,np.mean(M)-np.mean(O),np.median(r) if len(r)>3 else np.nan,np.median(ab) if len(ab)>3 else np.nan,np.percentile(np.abs([x[i]-np.mean([y[i] for y in X]) for x in X]),99)]
print(' '*8,'top-rest inner_sd bass-inner mel-acc repeat_corr repeat_sd p99')
print('human   ',*['%8.2f'%v for v in np.nanmedian([m(pr(LB[0],n),4) for n in L],0)])
for l in LB:print('%-8s'%l,*['%8.2f'%v for v in np.nanmedian([m(pr(l,n),2) for n in L],0)],flush=True)
