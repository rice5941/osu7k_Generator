"""Check the playable archive and save the 7K baseline for the first Venom review."""
from types import SimpleNamespace
from zipfile import ZipFile
import json
import sys

import venom as s
from venom import M, S

sys.path[:0] = [str(s.ROOT / "tools"), str(s.ROOT / "tools/review")]
from ln_analyze import DEFAULT_DLL, Engine, evaluate
from ln_runs import runs
from ln_section import summarize
from server import chart, measure_scores
from study_clean import measure


def check():
    notes = s.compose()
    raw = s.DEST.read_bytes()
    assert raw == s.render(notes)
    with ZipFile(s.PACKAGE) as package:
        assert sorted(package.namelist()) == sorted([s.AUDIO.name, s.DEST.name])
        assert package.read(s.AUDIO.name) == s.AUDIO.read_bytes()
        assert package.read(s.DEST.name) == raw
    info, detail, audio = chart(s.DEST)
    assert audio == s.AUDIO and info['version'] == 'Venom'
    assert [(a,c+1,b or 0) for a,b,c in detail['notes']] == [
        (s.ms(t),c,s.ms(t+d) if d else 0) for t,c,d in notes]
    assert all(abs(rate - 1) < 1e-8 for _,_,rate in detail['scroll'])
    assert set(s.BRAKE) <= {a for a,_,_ in detail['notes']}
    assert {t for t,c,d in notes if 32*M <= t < 35*M+48} == set(range(32*M,35*M+48,8))
    _, lead, _ = s.plan()
    assert {(t,c,d) for t,row in lead.items() for c,d in row.items()} <= set(notes)
    assert not runs(notes)
    allowed = {b*M+(i+j)*S for (b,i),line in s.JACKS.items()
               for j in range(1,len(line.split()))}
    last, gaps, repeated = {}, [], []
    for t,c,d in notes:
        assert 1 <= c <= 7 and d >= 0
        if c in last:
            a,h = last[c]
            if h:
                gaps.append(s.ms(t)-s.ms(a+h))
            if t-a < 12:
                assert t in allowed and t-a == S and h == 0
                assert (t-S,c) not in repeated
                repeated.append((t,c))
        last[c] = t,d
    assert min(gaps) >= 40

    engine = Engine(DEFAULT_DLL)
    full = evaluate(engine,s.DEST,SimpleNamespace(sync_ms=2,near_ms=80))
    full.pop('path')
    assert full['eligible'] and not full['ln_dan_reference']
    assert full['ln_dan'] == 12 and full['ln_dan_label'] == 'Azimuth Dan Mid'
    assert full['file_md5'] == info['id']
    review = measure_scores(engine,raw,detail)
    assert review['full'] == full['ln_dan']
    assert sum(row['notes'] for row in review['bars']) == len(notes)
    assert all(row['end']-row['start'] >= 580 for row in review['bars'])

    def section(a,b):
        # Compare equal-length passages. Exclude prior attacks and trim outgoing tails.
        excerpt = [(t,c,min(d,b*M-t)) for t,c,d in notes if a*M <= t < b*M]
        estimate = engine.analyze(s.render(excerpt),2.5)
        return dict(start_ms=s.ms(a*M),end_ms=s.ms(b*M),
                    ln_dan=estimate['dan']['ln']['raw_dan'],
                    prism_ln=estimate['prism']['ln'],**summarize(notes,a*M,b*M))

    first, final = section(40,64), section(98,122)
    assert final['prism_ln'] > first['prism_ln']
    return dict(full=full, clearance_ms=min(gaps), fast_repeats=len(repeated),
                review_bars=len(review['bars']), shapes=measure(detail['notes']),
                play=summarize(notes,-M,128*M), first=first, final=final)


if __name__ == '__main__':
    report = check()
    (s.ROOT/'analysis'/'venom-v1.json').write_text(
        json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(report['full']['file_md5'],report['full']['ln_dan_label'],report['play'])
