# 產生驗收用的固定樂譜(自己寫的,沒有版權問題):python3 gen.py
# classical.musicxml 會被判成古典(作曲者 + Sonata);pop.musicxml 會被判成非古典(和弦記號、段落記號、作詞者)
import os
HERE = os.path.dirname(os.path.abspath(__file__))
D = 4  # 每四分音符的 divisions
SC = ['C', 'D', 'E', 'F', 'G', 'A', 'B']

def pitch(i):  # 0 = C4,只用白鍵
    return SC[i % 7], 4 + i // 7

def note(i, d, staff, voice, chord=False, extra=''):
    t = {1: '16th', 2: 'eighth', 4: 'quarter', 8: 'half', 16: 'whole'}[d]
    s, o = pitch(i)
    return ('<note>' + ('<chord/>' if chord else '') + f'<pitch><step>{s}</step><octave>{o}</octave></pitch>'
            f'<duration>{d}</duration><voice>{voice}</voice><type>{t}</type><staff>{staff}</staff>{extra}</note>')

def attrs(bpm):
    return (f'<attributes><divisions>{D}</divisions><key><fifths>0</fifths></key><time><beats>4</beats><beat-type>4</beat-type></time>'
            '<staves>2</staves><clef number="1"><sign>G</sign><line>2</line></clef><clef number="2"><sign>F</sign><line>4</line></clef></attributes>'
            f'<direction placement="above"><direction-type><metronome><beat-unit>quarter</beat-unit><per-minute>{bpm}</per-minute></metronome></direction-type><sound tempo="{bpm}"/></direction>')

def direction(x, staff=1, place='below'):
    return f'<direction placement="{place}"><direction-type>{x}</direction-type><staff>{staff}</staff></direction>'

def doc(title, creators, measures):
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<score-partwise version="3.1">'
            f'<work><work-title>{title}</work-title></work><identification>{creators}</identification>'
            '<part-list><score-part id="P1"><part-name>Piano</part-name></score-part></part-list>\n<part id="P1">'
            + '\n'.join(f'<measure number="{n}">{m}</measure>' for n, m in enumerate(measures, 1)) + '</part></score-partwise>\n')

def left(root, pattern):  # root:和弦根音(0 = C4 的索引)
    b = root - 14
    if pattern == 'alberti':
        return ''.join(note(b + k, 2, 2, 2) for k in (0, 4, 2, 4, 0, 4, 2, 4))
    if pattern == 'long':
        return note(b, 16, 2, 2) + note(b + 4, 16, 2, 2, True)
    return note(b, 8, 2, 2) + note(b + 4, 8, 2, 2, True) + note(b + 7, 8, 2, 2) + note(b + 4, 8, 2, 2, True)

def measure(mel, root, pattern, head=''):
    return head + ''.join(note(i, d, 1, 1, extra=x) for i, d, x in mel) + '<backup><duration>16</duration></backup>' + left(root, pattern)

ROOTS = [0, 4, 5, 3]
def phrase(k, kind):
    r = ROOTS[k % 4]
    if kind == 'run':   # 十六分音符快速句
        base = r + 7
        return [(base + j, 1, '') for j in (0, 1, 2, 3, 4, 3, 2, 1, 2, 3, 4, 5, 4, 3, 2, 1)]
    if kind == 'sparse':
        return [(r + 9, 8, ''), (r + 7, 8, '')]
    return [(r + 7, 4, ''), (r + 9, 2, ''), (r + 8, 2, ''), (r + 11, 4, ''), (r + 9, 4, '')]

def classical():
    out = []
    for m in range(32):
        head = attrs(112) if m == 0 else ''
        if m % 8 == 0: head += direction('<dynamics><p/></dynamics>' if m % 16 == 0 else '<dynamics><f/></dynamics>')
        if m % 8 == 4: head += direction('<wedge type="crescendo"/>')
        if m % 8 == 6: head += direction('<wedge type="stop"/>')
        kind = 'run' if m % 8 in (4, 5) else 'sparse' if m % 8 == 7 else 'sing'
        mel = phrase(m, kind)
        if kind == 'sing':
            mel[0] = (mel[0][0], mel[0][1], '<notations><slur type="start"/></notations>')
            mel[2] = (mel[2][0], mel[2][1], '<notations><slur type="stop"/></notations>')
            mel[3] = (mel[3][0], mel[3][1], '<notations><articulations><staccato/></articulations></notations>')
        out.append(measure(mel, ROOTS[m % 4], 'alberti', head))
    return doc('Sonata in C', '<creator type="composer">W. A. Mozart</creator>', out)

def pop():
    plan = [('Intro', 4, 'sparse', 'long'), ('Verse', 16, 'sing', 'half'), ('Chorus', 16, 'run', 'alberti'),
            ('Verse', 8, 'sing', 'half'), ('Chorus', 16, 'run', 'alberti'), ('Bridge', 8, 'sparse', 'long'),
            ('Chorus', 16, 'sing', 'alberti'), ('Outro', 4, 'sparse', 'long')]
    out, m = [], 0
    for name, n, kind, pat in plan:
        for k in range(n):
            head = attrs(72) if m == 0 else ''
            if k == 0: head += direction(f'<rehearsal>{name}</rehearsal>', place='above')
            r = ROOTS[k % 4]
            kd = 'minor' if r == 5 else 'major'
            head += f'<harmony><root><root-step>{SC[r % 7]}</root-step></root><kind>{kd}</kind></harmony>'
            kk = kind if not (kind == 'run' and k % 4 == 3) else 'sing'
            out.append(measure(phrase(k, kk), r, pat, head))
            m += 1
    return doc('驗收測試曲', '<creator type="lyricist">test</creator>', out)

for name, x in (('classical', classical()), ('pop', pop())):
    with open(os.path.join(HERE, name + '.musicxml'), 'w', encoding='utf-8') as f:
        f.write(x)
