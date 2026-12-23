# 小測試譜:每種情況一份。格 = 十六分音符(divisions 4)
import random
def note(p,d,st,v,ch=False,art='',tie=''):
    s,a=[('C',0),('C',1),('D',0),('E',-1),('E',0),('F',0),('F',1),('G',0),('A',-1),('A',0),('B',-1),('B',0)][p%12]
    return f"<note>{'<chord/>' if ch else ''}<pitch><step>{s}</step>{f'<alter>{a}</alter>' if a else ''}<octave>{p//12-1}</octave></pitch><duration>{d}</duration><voice>{v}</voice><staff>{st}</staff>{f'<notations><articulations><{art}/></articulations></notations>' if art else ''}</note>"
rest=lambda d,st,v:f"<note><rest/><duration>{d}</duration><voice>{v}</voice><staff>{st}</staff></note>"
C=[[48,60,64,67],[43,59,62,67],[45,60,64,69],[41,60,65,69]]
def song(name,bars=16,bl=16,ts=(4,4),harm=0,ped=None,rep=False,pick=0,art='',gap=False,bpm=80,two=False,title='',swing=False):
    random.seed(name);o=[];
    def bar(i,n,at=''):
        c=C[i%4];x=at
        if ped and ped(i):x+='<direction placement="below"><direction-type><pedal type="start"/></direction-type><staff>2</staff></direction>'
        if harm:x+=f"<harmony><root><root-step>{'CGAF'[i%4]}</root-step></root><kind>{'minor' if i%4==2 else 'major'}</kind></harmony>"
        k=0
        while k<n:
            d=min(4 if bl%6 or bl==16 else 2,n-k)
            if gap and i%4==3 and k>=n//2:x+=rest(d,1,1)
            else:x+=note(c[1+random.randrange(3)]+12,d,1,1,art=art if k%8 else '')
            k+=d
        x+=f'<backup><duration>{n}</duration></backup>';k=0
        while k<n:
            d=min(2,n-k)
            if gap and i%4==3 and k>=n//2:x+=rest(d,2,5)
            else:x+=note(([c[0],c[1]-12+7,c[2]-0,c[3]-12][k//2%4]) if not(two and k==n//2) else C[(i+1)%4][0]-12,d,2,5)
            k+=d
        if ped and ped(i):x+='<direction placement="below"><direction-type><pedal type="stop"/></direction-type><staff>2</staff></direction>'
        return x
    A=f'<attributes><divisions>4</divisions><key><fifths>0</fifths></key><time><beats>{ts[0]}</beats><beat-type>{ts[1]}</beat-type></time><staves>2</staves><clef number="1"><sign>G</sign><line>2</line></clef><clef number="2"><sign>F</sign><line>4</line></clef></attributes><direction><direction-type><metronome><beat-unit>quarter</beat-unit><per-minute>{bpm}</per-minute></metronome></direction-type><sound tempo="{bpm}"/></direction>'
    if pick:o.append(f'<measure number="0" implicit="yes">{bar(3,pick,A)}</measure>')
    for i in range(bars):
        a=A if i==0 and not pick else ''
        l='<barline location="left"><repeat direction="forward"/></barline>' if rep and i==4 else '';r='<barline location="right"><repeat direction="backward"/></barline>' if rep and i==11 else ''
        o.append(f'<measure number="{i+1}">{l}{bar(i,bl,a)}{r}</measure>')
    open(f'{name}.musicxml','w').write(f'<?xml version="1.0" encoding="UTF-8"?><score-partwise version="4.0"><work><work-title>{title or "流行 "+name}</work-title></work><part-list><score-part id="P1"><part-name>Piano</part-name></score-part></part-list><part id="P1">{"".join(o)}</part></score-partwise>')
song('t01_plain');song('t02_harm',harm=1);song('t03_ped',ped=lambda i:1);song('t04_sparse',ped=lambda i:i==0);song('t05_repeat',rep=True);song('t06_34',bl=12,ts=(3,4));song('t07_68',bl=12,ts=(6,8),bpm=100)
song('t08_pickup',pick=4,harm=1);song('t09_128',bl=24,ts=(12,8));song('t10_stacc',art='staccato');song('t11_gap',gap=True);song('t12_short',bars=3);song('t13_slow',bpm=44);song('t14_fast',bpm=190);song('t15_classic',title='Sonata Op.10 No.1');song('t16_54',bl=20,ts=(5,4));song('t17_bach',title='Bach BWV 846 Prelude');song('t18_two',two=True);song('t19_22',ts=(2,2),bpm=150);song('t20_24',bl=8,ts=(2,4))
