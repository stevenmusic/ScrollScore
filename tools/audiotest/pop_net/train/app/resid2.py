import sys;exec(open('/home/user/work/app/resid.py').read().split("    def show(")[0].replace("if __name__=='__main__':","if 1:"))
def cv(cols,t):
    P=np.zeros(len(t))
    for a,b in GroupKFold(6).split(F,t,gr):P[b]=G(max_iter=150,learning_rate=.05,max_leaf_nodes=15,min_samples_leaf=300,l2_regularization=5).fit(F[a][:,cols],t[a]).predict(F[b][:,cols])
    return 1-((t-P)**2).mean()/t.var(),P.std()
ix=lambda *n:[FN.index(x) for x in n];sh=ix('mel','app_v','app_dev','below60');al=list(range(len(FN)));no=[i for i in al if i not in ix('app_v','app_dev')]
for nm,t in(('inside',z),('bar',k)):
    print(nm,'shrinkage only R2 %.3f sd %.2f'%cv(sh,t),'| score context only R2 %.3f sd %.2f'%cv(no,t),'| all R2 %.3f sd %.2f'%cv(al,t),flush=True)
