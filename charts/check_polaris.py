"""Validate v4, compare with the previous chart and measure chorus excerpts."""
import json
import sys
from collections import Counter
from zipfile import ZipFile

import polaris as p
import undertow
from check_undertow import evaluate, patterns
from polaris import B, M, ms, START, STOP
sys.path.insert(0,str(p.ROOT/'tools'))
from chordstream import analyze
from ln_analyze import parse_header, parse_notes


def stream(ns):
    rows = [(ms(t),ms(t+d) if d else 0,c-1) for t,c,d in ns]
    stats,_ = analyze(rows)
    return stats


def compare(notes):
    result={}
    for name,ns in [('Undertow',undertow.compose()),('Polaris',notes)]:
        final=[(t,c,min(d,192*M-t)) for t,c,d in ns if 173*M<=t<192*M]
        result[name]=dict(whole=stream(ns),final=stream(final),
                          final_holds_ge_1s=sum(ms(t+d)-ms(t)>=1000 for t,c,d in final),
                          final_all_hold_seconds=sum(ms(t+d)-ms(t) for t,c,d in final)/1000,
                          final_long_hold_seconds=sum(ms(t+d)-ms(t) for t,c,d in final
                                                      if ms(t+d)-ms(t)>=500)/1000)
    assert result['Polaris']['final']['qualifying_anchors']>result['Undertow']['final']['qualifying_anchors']
    return result


def inspect(notes):
    audio=p.DEST.with_name('Nautical Star.mp3')
    with ZipFile(p.PACKAGE) as z:
        assert sorted(z.namelist())==sorted([audio.name,p.DEST.name])
        assert z.read(audio.name)==audio.read_bytes()
        raw=z.read(p.DEST.name)
        assert raw==p.DEST.read_bytes()==p.render(notes)
    for field in ('Mode: 3','CircleSize:7','Version:Polaris','AudioFilename: '+audio.name):
        assert field in raw.decode('utf8').splitlines()
    ns=parse_notes(parse_header(raw)[2])
    assert sorted((t,c,e or 0) for t,e,c in ns)==[
        (ms(t),c-1,ms(t+d) if d else 0) for t,c,d in notes]
    hits={(t,c):d for t,c,d in notes}
    assert len(hits)==len(notes)
    assert all(hits.get(key)==d for key,d in p.voice().items())
    prev={}
    waits=[]
    repeats=Counter()
    triples=[]
    for t,c,d in notes:
        assert 1<=c<=7 and 0<=t<=t+d<=201*M
        assert all(t>=b or t+d<=a for a,b in undertow.CUTS)
        if c in prev:
            s,h=prev[c]
            assert ms(t)>ms(s+h)
            if h:waits.append(ms(t)-ms(s+h))
            if t-s<=8:
                if START<=s<t<STOP:
                    assert t-s==8 and h==0 and p.grid(t//B)==p.grid(s//B)==3
                    repeats['shield' if d else 'tap_pair']+=1
                    if (s-8,c) in hits:
                        assert (s-16,c) not in hits
                        triples.append((ms(s-8),c,'LN' if d else 'tap'))
                else:
                    assert s//B in undertow.drums and t-s in (6,8)
        prev[c]=t,d
    assert min(waits)>=41 and repeats['shield'] and any(x[2]=='tap' for x in triples)
    for c,t,step in [(4,46*M+B,8),(4,192*M,6),(6,192*M+B,6)]:
        assert all(hits[t+j*step,c]==0 for j in range(3))
    rows={t for t,c,d in notes}
    assert all(t%B%(B//p.grid(t//B))==0 for t in rows)
    for beat in p.THREE|p.SIX:
        assert set(range(beat*B,(beat+1)*B,B//p.grid(beat)))<=rows
    beats=Counter(p.grid(i) for i in range(START//B,STOP//B))
    assert beats=={3:62,6:3}
    widths=Counter(t for t,c,d in notes if START<=t<STOP)
    return dict(min_regrip_ms=min(waits),bridge_beats=beats,bridge_pairs=repeats,
                bridge_chord_sizes=Counter(widths.values()),
                bridge_triples=triples,voice_entries=len(p.voice()))


if __name__=='__main__':
    notes=p.compose()
    report=inspect(notes) | evaluate(notes,p)
    report['patterns']=patterns(p)
    report['chordstream']=compare(notes)
    old=json.loads((p.ROOT/'analysis'/'nautical-v3.json').read_text(encoding='utf8'))
    assert report['first_15_bars'][0]['ln_dan']>old['first_15_bars'][0]['ln_dan']
    print(report['file_md5'],report['ln_dan_label'],report['ln_dan'])
    (p.ROOT/'analysis'/'nautical-v4.json').write_text(
        json.dumps(report,indent=2)+'\n',encoding='utf-8')
