# 測試譜:慢歌,涵蓋弱→強、低音八度、高音旋律、同音反覆、先按鍵後踩踏板、沒踏板的段落
import os
S={'C':0,'D':2,'E':4,'F':5,'G':7,'A':9,'B':11}
D=4
def note(p,d,staff,voice,chord=False):
    t={1:'16th',2:'eighth',4:'quarter',8:'half',12:'half',16:'whole',6:'quarter'}[d]
    dot='<dot/>' if d in(6,12) else ''
    x='<note>'+('<chord/>' if chord else '')
    x+= '<rest/>' if p is None else f'<pitch><step>{p[0]}</step><octave>{p[1:]}</octave></pitch>'
    return x+f'<duration>{d}</duration><voice>{voice}</voice><type>{t}</type>{dot}<staff>{staff}</staff></note>'
def ped(k): return f'<direction placement="below"><direction-type><pedal type="{k}" line="no"/></direction-type><staff>2</staff></direction>'
CH=[('C','major',['C2','G2','C3','E3','G3']),('G','major',['G1','D2','G2','B2','D3']),('A','minor',['A1','E2','A2','C3','E3']),('F','major',['F1','C2','F2','A2','C3'])]
MEL=[[('E4',4),('G4',4),('C5',8)],[('B4',6),('A4',2),('G4',8)],[('A4',2),('A4',2),('A4',2),('A4',2),('C5',4),('E5',4)],[('D5',4),('C5',4),('A4',8)]]
UP=[[('E5',2),('G5',2),('C6',4),('B5',4),('G5',4)],[('D6',6),('B5',2),('G5',8)],[('C6',1),('B5',1),('A5',1),('G5',1),('A5',4),('E6',8)],[('F6',4),('E6',4),('C6',4),('A5',4)]]
dyn={1:'pp',5:'mp',9:'f',13:'ff',17:'p'}
out=[]
for m in range(1,21):
    r,k,bs=CH[(m-1)%4]; hi=9<=m<=16
    x=f'<measure number="{m}">'
    if m==1: x+=f'<attributes><divisions>{D}</divisions><key><fifths>0</fifths></key><time><beats>4</beats><beat-type>4</beat-type></time><staves>2</staves><clef number="1"><sign>G</sign><line>2</line></clef><clef number="2"><sign>F</sign><line>4</line></clef></attributes><direction placement="above"><direction-type><metronome><beat-unit>quarter</beat-unit><per-minute>72</per-minute></metronome></direction-type><sound tempo="72"/></direction>'
    if m in dyn: x+=f'<direction placement="below"><direction-type><dynamics><{dyn[m]}/></dynamics></direction-type><staff>1</staff></direction>'
    x+=f'<harmony><root><root-step>{r}</root-step></root><kind>{k}</kind></harmony>'
    third={'C':'E','D':'F','E':'G','F':'A','G':'B','A':'C','B':'D'}
    for p,d in (UP if hi else MEL)[(m-1)%4]:
        x+=note(p,d,1,1)
        if hi and d>=4:
            o=int(p[1:])-1; x+=note(p[0]+str(o),d,1,1,True)
    x+='<backup><duration>16</duration></backup>'
    late=m in(6,8,18); dry=m in(7,19)
    if not dry and not late: x+=ped('start')
    if hi:
        x+=note(bs[0],4,2,2)+note(bs[0][0]+str(int(bs[0][1])+1),4,2,2,True)
        x+=note(bs[2],4,2,2)+note(bs[3],4,2,2,True)+note(bs[4],4,2,2,True)
        x+=note(bs[1],4,2,2)+note(bs[2],4,2,2)+note(bs[3],4,2,2,True)+note(bs[4],4,2,2,True)
    elif late:
        # 低音全音符先彈,第 2 拍才踩踏板
        x+=note(bs[0],4,2,2).replace('<voice>2','<voice>2')
        x=x[:-len(note(bs[0],4,2,2))]+note(bs[0],16,2,2)+'<backup><duration>16</duration></backup><forward><duration>4</duration></forward>'+ped('start')+note(bs[2],4,2,3)+note(bs[3],4,2,3)+note(bs[4],4,2,3)
    else:
        for b in (bs[0],bs[1],bs[2],bs[3],bs[4],bs[3],bs[2],bs[1]): x+=note(b,2,2,2)
    if not dry: x+=ped('stop')
    out.append(x+'</measure>')
s='<?xml version="1.0" encoding="UTF-8"?><score-partwise version="3.1"><work><work-title>Compact test ballad</work-title></work><part-list><score-part id="P1"><part-name>Piano</part-name></score-part></part-list><part id="P1">'+''.join(out)+'</part></score-partwise>'
open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'ballad.musicxml'),'w',encoding='utf-8').write(s)
