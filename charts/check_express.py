"""Check the packaged score and report the measured grade for Limited Express."""
from hashlib import sha256
import json
import sys
from types import SimpleNamespace
from zipfile import ZipFile

import express as s
from express import ROOT, M, pos, ms

sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'tools/review')]
from ln_analyze import Engine, DEFAULT_DLL, evaluate
from ln_runs import runs
from ln_section import summarize
from server import chart, measure_scores
from study_clean import measure


def check():
    notes = s.compose()
    raw = s.DEST.read_bytes()
    assert raw == s.render(notes)
    audio = s.AUDIO.read_bytes()
    assert sha256(audio).hexdigest() == 'ffa42c4416f19b05b5cc1d650ce2637bea346a7b48c9a0c066b39c7790bc23d3'
    with ZipFile(s.PACKAGE) as package:
        assert sorted(package.namelist()) == sorted([s.DEST.name,s.AUDIO.name])
        assert package.read(s.DEST.name) == raw
        assert package.read(s.AUDIO.name) == audio
    info, detail, song = chart(s.DEST)
    assert song == s.AUDIO and info['version']=='Limited Express'
    assert detail['notes'] == [(ms(t),ms(t+d) if d else None,c-1) for t,c,d in notes]
    assert detail['marks'] == [ms(pos(b)) for b in s.CUES]
    assert detail['tempo'] == [[1250,312.5,4]]
    assert all(abs(rate-1)<1e-8 for _,_,rate in detail['scroll'])
    assert len(detail['hits']) == len({t for t,_,_ in notes})

    lead,widths,_ = s.plan()
    protected = {(t,c,d) for t,row in lead.items() for c,d in row.items()}
    assert protected <= set(notes)
    assert {t for t,c,d in notes} == set(widths)
    for b in (15,79):
        assert all(pos(b,i)+j*3 in widths for i in (8,12) for j in range(5))
    for j in range(6):
        for t,c,d in protected:
            if t//M==48+j:assert (t+8*M,8-c,d) in protected
    assert all(pos(95,8)+3*i in widths for i in range(16))
    assert not runs(notes)
    last, gaps, intervals = {}, [], []
    for t,c,d in notes:
        assert 1<=c<=7 and 0<=d and ms(t+d)<128750
        if c in last:
            a,h = last[c]
            intervals.append(ms(t)-ms(a))
            if h:gaps.append(ms(t)-ms(a+h))
        last[c]=t,d
    assert min(gaps)>=40 and min(intervals)>=155

    engine = Engine(DEFAULT_DLL)
    full = evaluate(engine,s.DEST,SimpleNamespace(sync_ms=2,near_ms=80))
    full.pop('path')
    assert full['eligible'] and not full['ln_dan_reference']
    review = measure_scores(engine,raw,detail)
    assert review['full']==full['ln_dan']
    assert sum(r['notes'] for r in review['bars']) == len(notes)

    def block(a,b):
        excerpt=[(t,c,min(d,b*M-t)) for t,c,d in notes if a*M<=t<b*M]
        r=engine.analyze(s.render(excerpt),2.5)
        return dict(start_ms=ms(a*M),end_ms=ms(b*M),notes=len(excerpt),
                    holds=sum(d>0 for t,c,d in excerpt),prism_ln=round(r['prism']['ln'],2),
                    ln_dan=r['dan']['ln']['raw_dan'],**summarize(notes,a*M,b*M))

    edges=[0,8,16,32,48,56,64,80,96]
    bars=review['bars']
    peak=max(range(len(bars)-7), key=lambda i:bars[i]['dan'] or 0)
    window=bars[peak:peak+8]
    return dict(full=full,review_bars=len(review['bars']),lead_holds=len(protected),
                shapes=measure(detail['notes']),play=summarize(notes,0,97*M),
                min_clearance_ms=min(gaps),min_head_interval_ms=min(intervals),
                highest_eight_bar_dan=dict(start_ms=window[0]['start'],end_ms=window[-1]['end'],
                                           ln_dan=window[0]['dan'],notes=sum(r['notes'] for r in window)),
                sections=[block(a,b) for a,b in zip(edges,edges[1:])])


if __name__=='__main__':
    report=check()
    (ROOT/'analysis'/'express-v1.json').write_text(
        json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(report['full']['file_md5'],report['full']['ln_dan_label'],report['play'])
