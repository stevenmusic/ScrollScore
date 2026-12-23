# Convert all fold 0 / fold 1 songs of pop.pkl with the App's existing converter (tools/audiotest/pop_cover_to_xml.py, all tempos).
# usage: venv/bin/python -I app/make_xml.py
import sys, pickle, json
sys.path.insert(0, '/home/user/work/app/repo/tools/audiotest')
import pop_cover_to_xml as C
D = '/home/user/work/data/Pop1K7/midi_analyzed/'
S = pickle.load(open('/home/user/work/pop.pkl', 'rb'))
n = fail = 0
for s in S:
    if s['fold'] not in (0, 1): continue
    src, num = s['name'].rsplit('_', 1)
    try:
        ok = C.convert(D + src + '/' + num + '.mid', '/home/user/work/app/xml/%s.musicxml' % s['name'], '/home/user/work/app/xml/%s.json' % s['name'], 'Pop cover ' + s['name'])
        n += bool(ok); fail += not ok
    except Exception as e:
        fail += 1; print(s['name'], repr(e))
print('converted', n, 'failed', fail)
