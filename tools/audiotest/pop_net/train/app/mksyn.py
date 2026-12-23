# small synthetic pop scores in odd shapes (testing only)
import random
ST='C D E F G A B'.split();CH=[('C',0),('G',4),('A',5),('F',3)]
def pit(d):return f'<pitch><step>{ST[d%7]}</step><octave>{d//7}</octave></pitch>'
def note(d,dur,staff,voice,chord=0,typ='',extra=''):return f'<note>{"<chord/>" if chord else ""}{pit(d) if d is not None else "<rest/>"}<duration>{dur}</duration><voice>{voice}</voice>{typ}<staff>{staff}</staff>{extra}</note>'
def song(name,bars,sig,bpm,opts=''):
    random.seed(name);m=[];mel=5*7+2
    for b in range(bars):
        n,d=sig(b);L=n*16//d;x=f'<measure number="{b+1}"'+(' implicit="yes">' if 'pick' in opts and b==0 else '>')
        if b==0:x+=f'<attributes><divisions>4</divisions><key><fifths>0</fifths></key><time><beats>{n}</beats><beat-type>{d}</beat-type></time><staves>2</staves><clef number="1"><sign>G</sign><line>2</line></clef><clef number="2"><sign>F</sign><line>4</line></clef></attributes><direction><sound tempo="{bpm}"/></direction>'
        elif sig(b)!=sig(b-1):x+=f'<attributes><time><beats>{n}</beats><beat-type>{d}</beat-type></time></attributes>'
        if 'rep' in opts and b==4:x+='<barline location="left"><repeat direction="forward"/></barline>'
        root,deg=CH[b%4]
        if 'nochord' not in opts:x+=f'<harmony><root><root-step>{root}</root-step></root><kind>major</kind></harmony>'
        if 'dyn' in opts and b in(0,4):x+=f'<direction placement="below"><direction-type><dynamics><{"p" if b==0 else "f"}/></dynamics></direction-type></direction>'
        if 'pick' in opts and b==0:L=4
        if 'rest' in opts and b in(5,6,7):x+=note(None,L,1,1)
        else:
            t=0
            while t<L:
                du=min(random.choice([2,2,4,4,6] if d==4 else [2,2,4]),L-t);mel=max(33,min(42,mel+random.choice([-2,-1,-1,0,1,1,2])));x+=note(mel,du,1,1)
                if 'thick' in opts and t==0:x+=note(mel-2,du,1,1,1)+note(mel-4,du,1,1,1)
                t+=du
        x+=f'<backup><duration>{L}</duration></backup>';t=0;k=0
        while t<L:
            du=min(2,L-t);x+=note(2*7+deg+[0,4,7,9,7,4][k%6],du,2,2);t+=du;k+=1
        if 'rep' in opts and b==7:x+='<barline location="right"><repeat direction="backward"/></barline>'
        m.append(x+'</measure>')
    open(f'syn/{name}.musicxml','w').write(f'<?xml version="1.0"?><score-partwise version="4.0"><work><work-title>{name} ballad</work-title></work><part-list><score-part id="P1"><part-name>Piano</part-name></score-part></part-list><part id="P1">{"".join(m)}</part></score-partwise>')
song('waltz34',24,lambda b:(3,4),84);song('six8',24,lambda b:(6,8),70);song('mixed',24,lambda b:(2,4) if b%8==7 else (4,4),76,'thick');song('pick_rep',16,lambda b:(4,4),72,'pick rep');song('tiny2',2,lambda b:(4,4),80);song('short6',6,lambda b:(4,4),80,'dyn');song('fast180',32,lambda b:(4,4),180,'dyn thick');song('slow44',12,lambda b:(4,4),44,'rest nochord');song('five4',16,lambda b:(5,4),90,'nochord');song('twelve8',16,lambda b:(12,8),60)
