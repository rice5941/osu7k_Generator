"""Check the audio archive, retained phrases and independent vocal parts."""
from collections import Counter, defaultdict
from zipfile import ZipFile
import csv
import json
import sys
import trinity as v
from trinity import M, B, ms, ROOT, p
from check_undertow import evaluate, patterns
sys.path.insert(0,str(ROOT/'tools'))
from ln_analyze import parse_header,parse_notes


def overlap(notes):
    changes=defaultdict(set)
    for t,c,d in notes:
        if c in (1,4,7) and d:
            changes[t].add(c)
            changes[t+d].add(-c)
    active=set()
    windows=[]
    for t,events in sorted(changes.items()):
        if len(active)==3:
            windows.append(ms(t)-ms(start))
        active.difference_update(-c for c in events if c<0)
        active.update(c for c in events if c>0)
        if len(active)==3:
            start=t
    return dict(windows=len(windows),total_ms=sum(windows),
                simultaneous_starts=sum(s>={1,4,7} for s in changes.values()))


def section(ns,a,b):
    seq=[(t,c,min(d,b*M-t)) for t,c,d in ns if a*M<=t<b*M]
    return dict(start_ms=ms(a*M),end_ms=ms(b*M),heads=len(seq),
                holds_ge500=sum(ms(t+d)-ms(t)>=500 for t,c,d in seq),
                hold_ms=sum(ms(t+d)-ms(t) for t,c,d in seq))


def verify(notes):
    audio=v.DEST.with_name('Nautical Star.mp3')
    with ZipFile(v.PACKAGE) as z:
        assert sorted(z.namelist())==sorted([audio.name,v.DEST.name])
        assert z.read(audio.name)==audio.read_bytes()
        raw=z.read(v.DEST.name)
        assert raw==v.DEST.read_bytes()==v.render(notes)
    for field in ('Mode: 3','CircleSize:7','Version:Trinity','AudioFilename: '+audio.name):
        assert field in raw.decode('utf8').splitlines()
    ns=parse_notes(parse_header(raw)[2])
    assert sorted((t,c,e or 0) for t,e,c in ns)==[
        (ms(t),c-1,ms(t+d) if d else 0) for t,c,d in notes]
    prev={}
    waits=[]
    rows=set()
    for t,c,d in notes:
        rows.add(t)
        assert 1<=c<=7 and 0<=t<=t+d<=201*M
        assert all(t>=b or t+d<=a for a,b in p.u.CUTS)
        assert t%B%(B//v.grid(t//B))==0
        if c in prev:
            s,h=prev[c]
            assert ms(t)>ms(s+h)
            if h:waits.append(ms(t)-ms(s+h))
            if t-s<=8:
                assert s//B in p.u.drums or p.START<=s<t<p.STOP
        prev[c]=t,d
    assert min(waits)>=41
    for beat in p.THREE|p.SIX:
        assert set(range(beat*B,(beat+1)*B,B//v.grid(beat)))<=rows
    for k in (0,3,6,9,12):
        assert 18*M+6*k in rows
    hits={(t,c):d for t,c,d in notes}
    parts=v.voices()
    assert all(hits.get(key)==d for key,(d,i) in parts.items())
    old=p.compose()
    assert p.DEST.read_bytes()==p.render(old)
    for a,b in [(55*M,75*M),(107*M,123*M),(172*M,192*M),(p.START,p.STOP)]:
        assert [n for n in old if a<=n[0]<b]==[n for n in notes if a<=n[0]<b]
    comparison={}
    for key,seq in [('Polaris',old),('Trinity',notes)]:
        comparison[key]=dict(locks_147=overlap(seq),verse1=section(seq,15,46),
                             verse2=section(seq,83,99),quiet2=section(seq,83,92),
                             bridge=section(seq,156,172))
    for field in ('windows','total_ms','simultaneous_starts'):
        assert comparison['Trinity']['locks_147'][field]<comparison['Polaris']['locks_147'][field]
    for field in ('verse1','verse2','quiet2'):
        assert comparison['Trinity'][field]['holds_ge500']>comparison['Polaris'][field]['holds_ge500']
    return dict(min_regrip_ms=min(waits),new_vocal_parts=Counter(i+1 for d,i in parts.values()),
                comparison=comparison)


if __name__=='__main__':
    notes=v.compose()
    report=verify(notes) | evaluate(notes,v)
    report['patterns']=patterns(v)
    out=ROOT/'analysis'
    (out/'nautical-v5.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    with (out/'trinity-voices.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.writer(f)
        w.writerow(['start_ms','end_ms','lane','phrase_part'])
        for (t,c),(d,i) in sorted(v.voices().items()):
            w.writerow([ms(t),ms(t+d),c,i+1])
    print(report['file_md5'],report['ln_dan_label'],report['ln_dan'])
