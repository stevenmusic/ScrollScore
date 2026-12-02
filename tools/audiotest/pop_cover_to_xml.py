# 用法:python3 pop_cover_to_xml.py <Pop1K7 midi_analyzed 目錄> <輸出目錄> <最快 BPM> <幾首>:把真人翻彈轉成 MusicXML(十六分音符格子、C4 以上右手、和弦記號、調號)+ 真人每個音的力度/每拍秒數 json
# Pop1K7 翻彈 → MusicXML(十六分音符格子、上下譜表、和弦記號、調號)+ 真人資料 json
import mido, json, sys, numpy as np, os
from collections import defaultdict
STEPS=['C','C','D','D','E','F','F','G','G','A','A','B']; ALT=[0,1,0,1,0,0,1,0,1,0,1,0]
TYPES={16:('whole',0),12:('half',1),8:('half',0),6:('quarter',1),4:('quarter',0),3:('eighth',1),2:('eighth',0),1:('16th',0)}
KIND={'M':'major','m':'minor','7':'dominant','M7':'major-seventh','m7':'minor-seventh','o':'diminished','+':'augmented','sus2':'suspended-second','sus4':'suspended-fourth','/o7':'half-diminished','o7':'diminished-seventh'}
PC={'C':0,'C#':1,'D':2,'D#':3,'E':4,'F':5,'F#':6,'G':7,'G#':8,'A':9,'A#':10,'B':11}
MAJ=np.array([6.35,2.23,3.48,2.33,4.38,4.09,2.52,5.19,2.39,3.66,2.29,2.88]);MIN=np.array([6.33,2.68,3.52,5.38,2.60,3.53,2.54,4.75,3.98,2.69,3.34,3.17])
FIFTHS={0:0,7:1,2:2,9:3,4:4,11:5,6:6,5:-1,10:-2,3:-3,8:-4,1:-5}
def split(d):
    out=[]
    for k in (16,12,8,6,4,3,2,1):
        while d>=k: out.append(k); d-=k
    return out
def load(path):
    m=mido.MidiFile(path); tpb=m.ticks_per_beat
    tick=0; tempos=[]; chords=[]; bpm=None
    for msg in m.tracks[0]:
        tick+=msg.time
        if msg.type=='set_tempo': tempos.append((tick/tpb,msg.tempo))
        if msg.type=='marker':
            if msg.text.startswith('global_bpm'): bpm=int(msg.text.split('_')[-1])
            else: chords.append((tick/tpb,msg.text))
    # 拍 → 秒
    def b2s_factory():
        pts=[(0.0,0.0,500000)]; sec=0; lb=0; lt=500000
        for b,t in tempos:
            sec+=(b-lb)*lt/1e6; pts.append((b,sec,t)); lb=b; lt=t
        B=np.array([p[0] for p in pts]); S=np.array([p[1] for p in pts]); T=np.array([p[2] for p in pts])
        def f(b):
            i=np.searchsorted(B,b,side='right')-1; return S[i]+(b-B[i])*T[i]/1e6
        return f
    b2s=b2s_factory()
    tick=0; on={}; notes=[]
    for msg in m.tracks[1]:
        tick+=msg.time; b=tick/tpb
        if msg.type=='note_on' and msg.velocity>0: on.setdefault(msg.note,[]).append((b,msg.velocity))
        elif msg.type in('note_off','note_on') and on.get(msg.note):
            b0,v=on[msg.note].pop(0); notes.append((b0,msg.note,v,b-b0))
    return notes,chords,bpm,b2s
def convert(path,xmlout,jsonout,title):
    notes,chords,bpm,b2s=load(path)
    q=defaultdict(dict)   # slot -> pitch -> (vel, beat)
    for b,p,v,d in notes:
        s=int(round(b*4))
        if s<0: continue
        if p not in q[s] or q[s][p][0]<v: q[s][p]=(v,b)
    if not q: return False
    last=max(q); nbar=last//16+1
    # 調性
    h=np.zeros(12)
    for b,p,v,d in notes: h[p%12]+=min(d,2)
    best=max(((np.corrcoef(np.roll(MAJ,k),h)[0,1],k,'major') for k in range(12)),key=lambda x:x[0])
    bm=max(((np.corrcoef(np.roll(MIN,k),h)[0,1],k,'minor') for k in range(12)),key=lambda x:x[0])
    key=best if best[0]>=bm[0] else bm
    fif=FIFTHS[key[1]] if key[2]=='major' else FIFTHS[(key[1]+3)%12]
    staff={1:defaultdict(list),2:defaultdict(list)}
    for s,ps in q.items():
        for p in ps: staff[1 if p>=60 else 2][s].append(p)
    ch=[]; prev=None
    for b,t in chords:
        if t==prev: continue
        prev=t; s=int(round(b*4)); r,k,bs=t.split('_')
        if r=='N' or k not in KIND: continue
        ch.append((s,r,KIND[k],bs))
    chs=defaultdict(list)
    for c in ch: chs[c[0]//16].append(c)
    X=['<?xml version="1.0" encoding="UTF-8"?>','<score-partwise version="3.1"><work><work-title>%s</work-title></work>'%title,
       '<part-list><score-part id="P1"><part-name>Piano</part-name></score-part></part-list><part id="P1">']
    def pitchxml(p):
        o=p//12-1; pc=p%12
        return '<pitch><step>%s</step>%s<octave>%d</octave></pitch>'%(STEPS[pc],'<alter>1</alter>' if ALT[pc] else '',o)
    for mi in range(nbar):
        X.append('<measure number="%d">'%(mi+1))
        if mi==0:
            X.append('<attributes><divisions>4</divisions><key><fifths>%d</fifths><mode>%s</mode></key><time><beats>4</beats><beat-type>4</beat-type></time><staves>2</staves><clef number="1"><sign>G</sign><line>2</line></clef><clef number="2"><sign>F</sign><line>4</line></clef></attributes>'%(fif,key[2]))
            X.append('<direction placement="above"><direction-type><metronome><beat-unit>quarter</beat-unit><per-minute>%d</per-minute></metronome></direction-type><sound tempo="%d"/></direction>'%(bpm,bpm))
        for st in (1,2):
            if st==2: X.append('<backup><duration>16</duration></backup>')
            S=staff[st]; slots=sorted(s for s in S if mi*16<=s<mi*16+16)
            pos=mi*16; hq=sorted(chs[mi]) if st==1 else []
            def emit_h(upto):
                while hq and hq[0][0]<upto:
                    s,r,k,bs=hq.pop(0); off=s-pos
                    rx='<root><root-step>%s</root-step>%s</root>'%(r[0],'<root-alter>1</root-alter>' if '#' in r else '')
                    bx='' if bs in('N',r) else '<bass><bass-step>%s</bass-step>%s</bass>'%(bs[0],'<bass-alter>1</bass-alter>' if '#' in bs else '')
                    X.append('<harmony>%s<kind>%s</kind>%s%s</harmony>'%(rx,k,bx,'<offset>%d</offset>'%off if off else ''))
            def rest(n):
                nonlocal pos
                for d in split(n):
                    emit_h(pos+d)
                    t,dot=TYPES[d]; X.append('<note><rest/><duration>%d</duration><voice>%d</voice><type>%s</type>%s<staff>%d</staff></note>'%(d,1 if st==1 else 5,t,'<dot/>' if dot else '',st)); pos+=d
            for i,s in enumerate(slots):
                if s>pos: rest(s-pos)
                nxt=slots[i+1] if i+1<len(slots) else mi*16+16
                dur=nxt-s; parts=split(dur); ps=sorted(set(S[s]))
                for j,d in enumerate(parts):
                    emit_h(pos+d)
                    t,dot=TYPES[d]
                    for k2,p in enumerate(ps):
                        tie=('<tie type="stop"/>' if j>0 else '')+('<tie type="start"/>' if j<len(parts)-1 else '')
                        tn=('<tied type="stop"/>' if j>0 else '')+('<tied type="start"/>' if j<len(parts)-1 else '')
                        X.append('<note>%s%s<duration>%d</duration>%s<voice>%d</voice><type>%s</type>%s<staff>%d</staff>%s</note>'%('<chord/>' if k2 else '',pitchxml(p),d,tie,1 if st==1 else 5,t,'<dot/>' if dot else '',st,'<notations>%s</notations>'%tn if tn else ''))
                    pos+=d
            if pos<mi*16+16: rest(mi*16+16-pos)
        X.append('</measure>')
    X.append('</part></score-partwise>')
    open(xmlout,'w').write(''.join(X))
    hum=[[s,p,v,float(b2s(b))] for s,ps in q.items() for p,(v,b) in ps.items()]
    beats=[float(b2s(b)) for b in range(nbar*4+1)]
    json.dump(dict(notes=hum,beats=beats,bpm=bpm,key=[key[1],key[2]]),open(jsonout,'w'))
    return True
if __name__=='__main__':
    import glob
    fs=sorted(glob.glob(sys.argv[1]+'/*/*.mid')); maxbpm=int(sys.argv[3]); lim=int(sys.argv[4]); n=0
    for f in fs:
        m=mido.MidiFile(f); bpm=None
        for msg in m.tracks[0]:
            if msg.type=='marker' and msg.text.startswith('global_bpm'): bpm=int(msg.text.split('_')[-1]); break
        if bpm is None or bpm>maxbpm: continue
        name=os.path.basename(os.path.dirname(f))+'_'+os.path.basename(f)[:-4]
        if convert(f,sys.argv[2]+'/'+name+'.musicxml',sys.argv[2]+'/'+name+'.json','Pop cover '+name): n+=1
        if n>=lim: break
    print('converted',n)
