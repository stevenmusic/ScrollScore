# Human reference per converted song: app/ref/<name>.json = {name, fold, bpm, notes:[[s16, pitch, human_vel, q12, onset_sec]], beats:[tracker sec]}
# s16 = slot in sixteenths used by the MusicXML / App; q12 = the onset of the same note in pop.pkl (1/12 beat), or null.
import pickle, json, os
import numpy as np
S = pickle.load(open('/home/user/work/pop.pkl', 'rb'))
os.makedirs('/home/user/work/app/ref', exist_ok=True)
tot = miss = 0
for s in S:
    if s['fold'] not in (0, 1): continue
    h = json.load(open('/home/user/work/app/xml/%s.json' % s['name']))
    by = {}
    for q, p, t in zip(s['q'], s['p'], s['t']): by.setdefault(int(p), []).append((float(t), int(q)))
    notes = []
    for sl, p, v, t in h['notes']:
        c = min(by.get(p, []), key=lambda x: abs(x[0] - t), default=None)
        q = c[1] if c and abs(c[0] - t) < 0.002 else None
        tot += 1; miss += q is None
        notes.append([sl, p, v, q, round(t, 4)])
    notes.sort()
    json.dump(dict(name=s['name'], fold=s['fold'], bpm=h['bpm'], notes=notes, beats=[round(x, 4) for x in h['beats']]), open('/home/user/work/app/ref/%s.json' % s['name'], 'w'))
print('notes', tot, 'no pop.pkl match', miss)
