# nn/<label>/<song>.json -> human_eval format: to_eval.py <outdir> <label> [label ...]
import json,sys,os,glob
out=sys.argv[1];os.makedirs(out,exist_ok=True)
for f in glob.glob(f'nn/{sys.argv[2]}/*.json'):
    n=os.path.basename(f);V={}
    for l in sys.argv[2:]:
        d=json.load(open(f'nn/{l}/{n}'));V[l]=[[round(x[0]*16),*x[1:]] for x in d['notes']]
    json.dump(dict(V=V,beats=d['beats']),open(f'{out}/{n}','w'))
