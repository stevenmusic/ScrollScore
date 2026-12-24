"""what does the real player do systematically that the App does not? residual (human-App, bar means removed for 'in') by context; and is the residual predictable at all?  resid.py label"""
import sys;a0=sys.argv[1:];exec(open('/home/user/work/app/dirm.py').read().split("if __name__")[0]);l=a0[0]
from sklearn.ensemble import HistGradientBoostingRegressor as G
from sklearn.model_selection import GroupKFold
L=[n for n in L if os.path.exists(f'/home/user/work/app/nn/{l}/{n}.json')]
FN=['mel','below60','pitch','relpitch_bar','beatpos','q16','ioi_prev','ioi_next','dp_prev','dp_next','peak4','nchord','ix_from_top','ix_from_bot','rank_in_phrase','left_in_phrase','phrase_len','songpos','app_v','app_dev','same_prev','hi_in_phrase','dens','phrase_pos','barpos4','barpos8']
def song(n):
    X=sorted(pr(l,n),key=lambda x:(x[0],x[1]));m=np.mean([x[4]-x[2] for x in X]);g=defaultdict(list)
    for x in X:g[x[0]].append(x)
    bar=defaultdict(list)
    for x in X:bar[x[0]//16].append(x)
    Ms=line(X,'mel');Ls=line(X,'acc');idx={}
    for li,K in(('m',Ms),('a',Ls)):
        if len(K)==0:continue
        t=K[:,0];br=np.r_[True,np.diff(t)>=(7 if li=='m' else 12)];ph=np.cumsum(br)
        for i,k in enumerate(K):
            q=np.where(ph==ph[i])[0];w=K[(abs(t-t[i])<=16),1]
            idx[(int(k[0]),int(k[1]),li)]=[t[i]-t[i-1] if i else 99,t[i+1]-t[i] if i+1<len(t) else 99,k[1]-K[i-1,1] if i else 0,K[i+1,1]-k[1] if i+1<len(t) else 0,float(k[1]>=w.max()),i-q[0],q[-1]-i,len(q),float(i and K[i-1,1]==k[1]),k[1]-K[q,1].max(),(t[i]-t[q[0]])/max(1,t[q[-1]]-t[q[0]])]
    T=max(x[0] for x in X);F=[];y=[];key=[]
    for x in X:
        s,p,v,r,h=x;b=bar[s//16];c=g[s];e=idx.get((s,p,'m' if r else 'a'),[np.nan]*11);j=[z[1] for z in c].index(p)
        F.append([r,p<60,p,p-np.mean([z[1] for z in b]),(s%16)//4,s%4,e[0],e[1],e[2],e[3],e[4],len(c),len(c)-1-j,j,e[5],e[6],e[7],s/T,v,v-np.mean([z[2] for z in b]),e[8],e[9],len(b),e[10],(s//16)%4,(s//16)%8]);y.append(h-v-m);key.append(np.mean([z[4]-z[2] for z in b])-m)
    return np.array(F,float),np.array(y),np.array(key)
if __name__=='__main__':
    S=[song(n) for n in L];F=np.vstack([s[0] for s in S]);y=np.r_[tuple(s[1] for s in S)];k=np.r_[tuple(s[2] for s in S)];gr=np.r_[tuple(np.full(len(s[1]),i) for i,s in enumerate(S))];z=y-k
    print('sd residual',y.std(),'inside bars',z.std(),'n',len(y));D=dict(zip(FN,F.T));M=D['mel']==1
    def show(nm,c,t=z):
        r=[t[c&(gr==i)].mean() for i in range(len(S)) if (c&(gr==i)).sum()>4]
        if len(r)>15:print('%-34s n %6d mean %+5.2f  se %.2f songs+ %.2f'%(nm,c.sum(),np.mean(r),np.std(r)/len(r)**.5,np.mean(np.array(r)>0)))
    show('melody',M);show('first of phrase',M&(D['rank_in_phrase']==0));show('2nd',M&(D['rank_in_phrase']==1));show('last of phrase',M&(D['left_in_phrase']==0)&(D['phrase_len']>3));show('one before last',M&(D['left_in_phrase']==1)&(D['phrase_len']>3))
    show('phrase top note',M&(D['hi_in_phrase']==0)&(D['phrase_len']>3));show('local top (1 bar)',M&(D['peak4']==1));show('long note next>=8',M&(D['ioi_next']>=8));show('after long',M&(D['ioi_prev']>=8));show('16th run',M&(D['ioi_prev']<=1)&(D['ioi_next']<=1));show('leap up>=5',M&(D['dp_prev']>=5));show('leap down<=-5',M&(D['dp_prev']<=-5));show('same note',M&(D['same_prev']==1))
    for b in range(4):show(f'melody beat {b+1}',M&(D['beatpos']==b)&(D['q16']==0))
    show('melody 8th off',M&(D['q16']==2));show('melody 16th off',M&(D['q16']%2==1));show('syncop: off, held>=4',M&(D['q16']!=0)&(D['ioi_next']>=4))
    A=~M;show('acc',A)
    for b in range(4):show(f'LH beat {b+1}',A&(D['below60']==1)&(D['beatpos']==b)&(D['q16']==0))
    show('LH 8th off',A&(D['below60']==1)&(D['q16']==2));show('LH 16th off',A&(D['below60']==1)&(D['q16']%2==1))
    for lo,hi in((0,36),(36,43),(43,50),(50,60)):show(f'pitch {lo}-{hi}',(D['pitch']>=lo)&(D['pitch']<hi))
    for lo,hi in((60,66),(66,72),(72,78),(78,84),(84,110)):show(f'mel pitch {lo}-{hi}',M&(D['pitch']>=lo)&(D['pitch']<hi))
    for lo,hi in((0,.05),(.05,.15),(.15,.85),(.85,.95),(.95,1.01)):show(f'song pos {lo}-{hi} (bar level)',(D['songpos']>=lo)&(D['songpos']<hi),k)
    for b in range(4):show(f'bar {b+1} of 4 (bar level)',D['barpos4']==b,k)
    for nm,t in(('inside bars',z),('bar level',k)):
        P=np.zeros(len(t))
        for a,b in GroupKFold(6).split(F,t,gr):P[b]=G(max_iter=150,learning_rate=.05,max_leaf_nodes=15,min_samples_leaf=300,l2_regularization=5).fit(F[a],t[a]).predict(F[b])
        print(nm,'explained by context (held-out songs) R2 %.3f'%(1-((t-P)**2).mean()/t.var()),'size of the systematic part sd %.2f'%P.std())
