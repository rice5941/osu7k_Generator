"""Verify Counterpoint's playable file, rhythmic cues and contrasting phrases."""
import sys
import json
from collections import defaultdict
from zipfile import ZipFile
import counterpoint as s
from counterpoint import M,B,ms,ROOT,p,v
from check_undertow import evaluate,patterns
from check_trinity import overlap
sys.path.insert(0,str(ROOT/'tools'))
from ln_analyze import parse_header,parse_notes

# Repeated phrases only. Offsets below are relative to the chorus pickup.
# Each triple specifies bar, first beat and exclusive end beat.
SUNG=[(1,0,4),(2,0,3),(4,0,4),(5,0,4),(6,0,2),(8,1,4),(9,0,4),(10,0,3)]
ANSWER=[(2,3,4),(3,0,4),(6,2,4),(7,0,4),(10,3,4),(11,0,4)]

def contrast(seq):
    def measure(base,blocks):
        beats={(base+b)*4+j for b,lo,hi in blocks for j in range(lo,hi)}
        times=[t for t,c,d in seq if t//B in beats]
        return dict(beats=len(beats),heads=len(times),rows=len(set(times)),
                    rows_per_beat=round(len(set(times))/len(beats),3))
    return [dict(sung=measure(a,SUNG),answer=measure(a,ANSWER)) for a in s.STARTS]


def check(ns):
    audio=s.DEST.with_name('Nautical Star.mp3')
    with ZipFile(s.PACKAGE) as z:
        assert sorted(z.namelist())==sorted([s.DEST.name,audio.name])
        raw=z.read(s.DEST.name)
        assert raw==s.DEST.read_bytes()==s.render(ns)
        assert z.read(audio.name)==audio.read_bytes()
    for field in ('Mode: 3','CircleSize:7','Version:Counterpoint','AudioFilename: '+audio.name):
        assert field in raw.decode('utf8').splitlines()
    assert sorted((t,c,e or 0) for t,e,c in parse_notes(parse_header(raw)[2]))==[
        (ms(t),c-1,ms(t+d) if d else 0) for t,c,d in ns]
    rows=defaultdict(set)
    prev={}
    waits=[]
    for t,c,d in ns:
        assert 1<=c<=7 and 0<=t<=t+d<=201*M
        assert all(t>=b or t+d<=a for a,b in p.u.CUTS)
        assert t%B%(B//s.grid(t//B))==0
        if c in prev:
            a,h=prev[c]
            assert ms(t)>ms(a+h)
            if h:waits.append(ms(t)-ms(a+h))
            if t-a<9:assert p.START<=a<t<p.STOP
        prev[c]=t,d
        rows[t].add(c)
    assert min(waits)>=41
    for beat in range(201*4):
        if s.grid(beat)!=4:
            assert all(t in rows for t in range(beat*B,(beat+1)*B,B//s.grid(beat)))
    old=v.compose()
    assert v.DEST.read_bytes()==v.render(old)
    assert [n for n in ns if p.START<=n[0]<p.STOP]==[n for n in old if p.START<=n[0]<p.STOP]
    hits=set(ns)
    assert all((t,c,d) in hits for (t,c),d in s.vocals().items())
    assert all((t,c,d) in hits for (t,c),(d,i) in v.voices().items()
               if not s.WORDS<=t<s.WORDS+2*M)
    assert {t for t in rows if s.WIDE<=t<s.WIDE+M}=={
        t for t,c,d in old if s.WIDE<=t<s.WIDE+M}
    wide=[rows[s.WIDE+24+8*i] for i in range(6)]
    assert all(min(keys)<=2 and max(keys)>=6 for keys in wide)
    speed=[rows[t] for t in range(s.SPEED,s.SPEED+72,6)]
    assert all(len(keys)>=2 for keys in speed) and set.union(*speed)==set(range(1,8))
    assert not any(t<s.SPEED+72 and t+d>s.SPEED and d for t,c,d in ns)
    widths=[len(rows[s.WORDS+j]) for j in s.ACCENTS]
    assert min(widths)>=3
    for b in s.PIANO:
        assert all(c in rows[b*M+48+8*i] for i,c in enumerate(s.PIANO_KEYS))
    for b in s.CADENCE:
        assert all(len(rows[b*M+48+16*i])>=4 for i in range(7))
    new,prior=contrast(ns),contrast(old)
    for a,b in zip(new,prior):
        assert a['sung']['rows']<b['sung']['rows']
        assert a['answer']['rows']>b['answer']['rows']
        assert a['answer']['rows_per_beat']>a['sung']['rows_per_beat']
    return dict(min_regrip_ms=min(waits),locks_147=overlap(ns),syllable_widths=widths,
                piano_ms=[ms(b*M+48) for b in s.PIANO],piano_keys=s.PIANO_KEYS,
                chorus_vocal_holds=len(s.vocals()),contrast=dict(Trinity=prior,Counterpoint=new))


if __name__=='__main__':
    ns=s.compose()
    report=check(ns) | evaluate(ns,s)
    report['patterns']=patterns(s)
    (ROOT/'analysis'/'nautical-v6.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    print(report['file_md5'],report['ln_dan_label'],report['ln_dan'],report['note_count'],report['ln_count'])
