from gbt import *
ex={l.split()[0] for l in open('/mnt/project-files/human_eval/pop_exclude.txt') if l.strip() and l[0]!='#'}
hum={l.split('\t')[0] for l in open('/mnt/project-files/human_eval/song_timing.tsv') if l.rstrip().endswith('真人速度')}
TR=[r for r in pickle.load(open('train.pkl','rb')) if r['kind']=='base' and r['name'] not in ex];VA=[r for r in pickle.load(open('val.pkl','rb')) if r['kind']=='base' and r['name'] not in ex and r['name'] in hum];rng=np.random.default_rng(0);xs,ys=[],[]
for r in TR:
    x=X(r);k=rng.random(len(x))<(.55 if r['name'] in hum else .12);xs.append(x[k]);ys.append(r['y'][k])
xs,ys=np.concatenate(xs),np.concatenate(ys);del TR;print(xs.shape,flush=True);t=time.time()
with threadpool_limits(1):
    m=H(max_iter=500,learning_rate=.06,max_leaf_nodes=48,min_samples_leaf=200,l2_regularization=1.,early_stopping=False).fit(xs,ys)
    print('fit',time.time()-t,flush=True);pickle.dump(m,open('gbt2.pickle','wb'))
    z=[m.predict(X(r)) for r in VA];print(table([corr(r,r['v'],x) for r,x in zip(VA,z)],['bar','contour','within','all']),'mse',np.mean([((x-r['y'])**2).mean() for r,x in zip(VA,z)]).round(4),flush=True)
