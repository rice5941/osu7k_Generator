"""Check Double Down against its hand-authored parts, OSZ and 7K Review."""
import json
import sys
from hashlib import sha256
from types import SimpleNamespace
from zipfile import ZipFile

import double_down as s
from double_down import ROOT, M, ms

sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'tools/review')]
from ln_analyze import Engine, DEFAULT_DLL, evaluate
from ln_runs import runs
from ln_section import summarize
from remuring import analyze
from server import chart, measure_scores


def check():
    notes = s.compose()
    width, fixed = s.plan()
    assert {t for t,k,d in notes} == set(width)
    assert {(t,k,d) for t,row in fixed.items() for k,d in row.items()} <= set(notes)
    assert not runs(notes, 12, 6) and not runs(notes, 8, 5) and not runs(notes, 6, 3)
    assert (64*M+84, 7, 116) in notes
    last, gaps, intervals = {}, [], []
    for t,k,d in notes:
        assert 1 <= k <= 7 and d >= 0 and 0 <= ms(t+d) < 142100
        if k in last:
            p,h = last[k]
            intervals.append(ms(t)-ms(p))
            if h:
                gaps.append(ms(t)-ms(p+h))
        last[k] = t,d
    assert min(gaps)>=58 and min(intervals)>=117
    raw = s.DEST.read_bytes()
    assert raw == s.render(notes)
    audio = s.AUDIO.read_bytes()
    assert sha256(audio).hexdigest() == '4ef54c5f9360be41a89289a98e89145e7e026266b3a8878bf0f7f82a5cbf5b21'
    with ZipFile(s.PACKAGE) as z:
        assert sorted(z.namelist()) == sorted([s.DEST.name,s.AUDIO.name])
        assert z.read(s.DEST.name) == raw and z.read(s.AUDIO.name) == audio

    info, detail, song = chart(s.DEST)
    assert song == s.AUDIO and info['version']=='Double Down'
    assert detail['notes'] == [(ms(t),ms(t+d) if d else None,c-1) for t,c,d in notes]
    assert detail['marks'] == [ms(b*M) for b in s.CUES]
    assert detail['tempo'] == [[975,468.75,4]]
    assert len(detail['hits']) == len(width)

    engine = Engine(DEFAULT_DLL)
    full = evaluate(engine,s.DEST,SimpleNamespace(sync_ms=2,near_ms=80))
    full.pop('path')
    assert full['eligible'] and not full['ln_dan_reference']
    review = measure_scores(engine,raw,detail)
    assert review['full']==full['ln_dan']
    assert sum(r['notes'] for r in review['bars']) == len(notes)
    shapes = analyze(s.DEST)
    counts = shapes['counts']
    counts['isolated_triplets'] = sum(v['isolated'] for v in shapes['examples']['full_triplets'])
    edges = [0,8,16,24,32,40,49,57,65,74]
    sections = []
    for a,b in zip(edges,edges[1:]):
        part = [(t,k,min(d,b*M-t)) for t,k,d in notes if a*M<=t<b*M]
        prism = engine.analyze(s.render(part),2.5)['prism']['ln']
        sections.append(dict(start_ms=ms(a*M),notes=len(part),prism_ln=round(prism,2),
                             **summarize(notes,a*M,b*M)))
    return dict(full=full,patterns=counts,review_bars=len(review['bars']),
                min_clearance_ms=min(gaps),min_head_interval_ms=min(intervals),sections=sections)


if __name__=='__main__':
    report=check()
    (ROOT/'analysis'/'double-down-v1.json').write_text(
        json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(report['full']['file_md5'],report['full']['ln_dan_label'],report['patterns'])
