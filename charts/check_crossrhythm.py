"""Validate the layered grids, protected vocals, chordjacks and packaged bytes."""
from collections import defaultdict
import json
from zipfile import ZipFile
import sys
import crossrhythm as s
from crossrhythm import ROOT, B, M, ms, old, SPEED, WIDE
from check_undertow import evaluate, patterns
from check_trinity import overlap
sys.path.insert(0,str(ROOT/'tools'))
from ln_analyze import parse_notes, parse_header


def section(ns,a,b):
    events=[(t,c,d) for t,c,d in ns if a<=t<b]
    return dict(heads=len(events),ln=sum(d>0 for _,_,d in events),
                rows=len({t for t,c,d in events}))


def check(notes):
    audio=s.DEST.with_name('Nautical Star.mp3')
    with ZipFile(s.PACKAGE) as z:
        assert sorted(z.namelist())==sorted([audio.name,s.DEST.name])
        raw=z.read(s.DEST.name)
        assert raw==s.DEST.read_bytes()==s.render(notes)
        assert z.read(audio.name)==audio.read_bytes()
    for line in ('Mode: 3','CircleSize:7','AudioFilename: '+audio.name,'Version:Crossrhythm'):
        assert line in raw.decode('utf8').splitlines()
    parsed=parse_notes(parse_header(raw)[2])
    assert sorted((t,c,e or 0) for t,e,c in parsed)==[
        (ms(t),c-1,ms(t+d) if d else 0) for t,c,d in notes]
    prev={}
    rows=defaultdict(dict)
    waits=[]
    for t,c,d in notes:
        assert 1<=c<=7 and 0<=t<=t+d<=201*M
        assert all(t>=b or t+d<=a for a,b in s.p.u.CUTS)
        assert not all(c in rows.get(t-j*8,{}) for j in (1,2,3))
        if c in prev:
            a,h=prev[c]
            assert t-a>=8 and ms(t)>ms(a+h)
            if h:waits.append(ms(t)-ms(a+h))
        if t//M in s.PIANO:assert t%6==0 or t%8==0
        elif s.inside(t):assert t%8==0
        else:assert t%B%(B//old.grid(t//B))==0
        rows[t][c]=d
        prev[c]=t,d
    assert min(waits)>=41
    prior=old.compose()
    assert old.DEST.read_bytes()==old.render(prior)
    assert [x for x in prior if s.p.START<=x[0]<s.p.STOP]==[x for x in notes if s.p.START<=x[0]<s.p.STOP]
    for (t,c),d in old.vocals().items():
        a=round(t/8)*8 if s.inside(t) else t
        assert a+rows[a][c]==t+d
    for (t,c),(d,_) in old.v.voices().items():
        if s.inside(t):
            a=round(t/8)*8
            assert a+rows[a][c]==t+d
    for i in range(6):
        assert set(rows[WIDE+24+8*i])==({1,3,6} if i<3 else {2,5,7})
    assert {t for t,c,d in prior if WIDE<=t<WIDE+M}=={t for t in rows if WIDE<=t<WIDE+M}
    piano=[]
    for i,b in enumerate(s.PIANO):
        a=b*M
        assert all(c in rows[a+8*j] for j,c in enumerate(s.PIANO_LINE))
        assert all(set(map(int,keys))<=rows[a+6*j].keys() for j,keys in enumerate(s.STRAIGHT[i].split()))
        assert section(notes,a,a+M)['rows']==24
        lns=[]
        for j in range(4):
            t=a+B*j
            c=s.PIANO_LINE[3*j]
            d=rows[t][c]
            assert d==s.PIANO_DURATIONS[i][j] and d>B
            lns.append([ms(t),c,ms(t+d)-ms(t)])
        piano.append(dict(start_ms=ms(a),anchors_ms_lane_length=lns,
                          previous=section(prior,a,a+M),current=section(notes,a,a+M)))
    exit_rows=[set(rows[t]) for t in range(SPEED,SPEED+72,6)]
    assert all(len(x)>=3 for x in exit_rows)
    assert not any(x & y for x,y in zip(exit_rows,exit_rows[1:]))
    assert section(notes,SPEED,SPEED+72)['heads']>section(prior,SPEED,SPEED+72)['heads']
    phrases=[]
    for a,b in s.TRIPLES:
        times=list(range(a,b,8))
        assert all(rows[t] for t in times)
        shields=sum(not d and rows[t+8].get(c,0)>0 for t in times[:-1] for c,d in rows[t].items())
        jacks=[(ms(t),c) for t in times[:-2] for c in rows[t]
               if not rows[t][c] and rows[t+8].get(c)==0 and c in rows[t+16]]
        wide=sum(len(rows[t])>=4 for t in times)
        assert jacks and shields and wide
        phrases.append(dict(start_ms=ms(a),end_ms=ms(b),rows=len(times),
                            wide=wide,shields=shields,triples=jacks))
    return dict(piano=piano,phrases=phrases,min_regrip_ms=min(waits),locks_147=overlap(notes),
                exit_previous=section(prior,SPEED,SPEED+72),exit_current=section(notes,SPEED,SPEED+72))


if __name__=='__main__':
    notes=s.compose()
    report=check(notes) | evaluate(notes,s)
    report['patterns']=patterns(s)
    (ROOT/'analysis'/'nautical-v7.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    print(report['file_md5'],report['ln_dan_label'],report['ln_dan'],report['note_count'],report['ln_count'])
    print(report['phrases'])
