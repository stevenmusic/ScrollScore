def n(p,o,d,t,extra='',ch=False,nota='',voice=1,staff=1,alter=0,tm=''):
    return f"<note>{'<chord/>' if ch else ''}<pitch><step>{p}</step>{f'<alter>{alter}</alter>' if alter else ''}<octave>{o}</octave></pitch><duration>{d}</duration><voice>{voice}</voice><type>{t}</type>{tm}<staff>{staff}</staff>{extra}{'<notations>'+nota+'</notations>' if nota else ''}</note>"
TM='<time-modification><actual-notes>2</actual-notes><normal-notes>1</normal-notes></time-modification>'
tr=lambda ty,m=3:f'<ornaments><tremolo type="{ty}">{m}</tremolo></ornaments>'
H=lambda r,k='major':f'<harmony><root><root-step>{r}</root-step></root><kind>{k}</kind></harmony>'
lh=lambda a:'<backup><duration>16</duration></backup>'+''.join(n(p,o,2,'eighth',voice=5,staff=2) for p,o in a)
ab=lambda r,f:lh([(r,2),(f,3)]*4)
oct_=lambda r:lh([(r,2),(r,3)]*4)
mel=n('E',5,4,'quarter')+n('G',5,4,'quarter')+n('A',5,4,'quarter')+n('G',5,4,'quarter')
B=[H('C')+mel+oct_('C'), H('A','minor')+mel+oct_('A'), H('F')+mel+oct_('F'), H('G')+mel+oct_('G'),
 H('C')+n('C',5,4,'half',nota=tr('start'),tm=TM)+n('E',5,4,'half',ch=True,tm=TM)+n('G',5,4,'half',nota=tr('stop'),tm=TM)+n('E',5,8,'half')+oct_('C'),
 H('F')+n('C',5,8,'half',nota=tr('single'))+n('F',5,8,'half',ch=True)+n('A',5,8,'half')+oct_('F'),
 H('G')+n('G',4,8,'half',nota='<glissando type="start" number="1" line-type="wavy">gliss.</glissando>')+n('G',5,8,'half',nota='<glissando type="stop" number="1" line-type="wavy"/>')+oct_('G'),
 H('C')+n('C',5,8,'half',nota='<ornaments><schleifer/></ornaments>')+n('E',5,8,'half')+oct_('C')]+[H('C')+mel+oct_('C')]*2
x='<?xml version="1.0" encoding="UTF-8"?><score-partwise version="3.1"><work><work-title>技巧測試</work-title></work><part-list><score-part id="P1"><part-name>Piano</part-name></score-part></part-list><part id="P1">'
for i,b in enumerate(B): x+=f'<measure number="{i+1}">'+('<attributes><divisions>4</divisions><key><fifths>0</fifths></key><time><beats>4</beats><beat-type>4</beat-type></time><staves>2</staves><clef number="1"><sign>G</sign><line>2</line></clef><clef number="2"><sign>F</sign><line>4</line></clef></attributes><direction><direction-type><metronome><beat-unit>quarter</beat-unit><per-minute>80</per-minute></metronome></direction-type><sound tempo="80"/></direction>' if i==0 else '')+b+'</measure>'
open('tech.musicxml','w').write(x+'</part></score-partwise>')
