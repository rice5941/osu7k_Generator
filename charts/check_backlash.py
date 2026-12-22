"""Verify the review edits against Venom and the actual 7K Review parser."""
from collections import defaultdict
from hashlib import md5
from types import SimpleNamespace
from zipfile import ZipFile
import json
import sys

import backlash as s
from backlash import M, at, ms, v, ROOT

sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'tools/review')]
from ln_analyze import Engine, DEFAULT_DLL, evaluate
from ln_runs import runs
from ln_section import summarize
from server import chart, measure_scores


def check():
    ns = s.compose()
    old = v.DEST.read_bytes()
    assert old == v.render(s.OLD)
    assert md5(old).hexdigest() == '4001070a7f927ff9ca4ec3f7f9cf2ab5'
    raw = s.DEST.read_bytes()
    assert raw == s.render(ns)
    with ZipFile(s.PACKAGE) as archive:
        assert sorted(archive.namelist()) == sorted([s.AUDIO.name,s.DEST.name])
        assert archive.read(s.AUDIO.name) == s.AUDIO.read_bytes()
        assert archive.read(s.DEST.name) == raw
    info, detail, audio = chart(s.DEST)
    assert info['version'] == 'Backlash' and audio == s.AUDIO
    assert [(t,c+1,d or 0) for t,d,c in detail['notes']] == [
        (ms(t),c,ms(t+d) if d else 0) for t,c,d in ns]
    _,spans,fixed = s.score()
    assert {(t,c,n) for t,row in fixed.items() for c,n in row.items()} <= set(ns)
    assert all(any(a <= t < z for a,z in spans) for t,c,d in set(s.OLD)^set(ns))
    rows = defaultdict(set)
    last, gaps = {}, []
    for t,c,d in ns:
        assert 1<=c<=7 and d>=0
        if c in last:
            a,h = last[c]
            if h:gaps.append(ms(t)-ms(a+h))
            if t-a<12:
                assert (32*M<=a<t<at(35,8) and t-a==8 or
                        75*M<=a<t<86*M and t-a==6 or
                        # Off-grid pairs at the roll exit and around the two rakes.
                        (a==75*M-4 or a//M in (78,82)) and t-a in (8,10))
        last[c]=t,d
        rows[t].add(c)
    assert min(gaps)>=40
    assert not runs(ns) and not runs(ns,6,3) and not runs(ns,8,3)

    for b,i,step,words in s.DELAYS:
        assert all(at(b,i)+j*step in rows for j in range(len(words.split())))
    for a,z in [(17*M,at(18,14)+4),(73*M,75*M),(116*M,at(119,12))]:
        assert sorted(t for t in rows if a<=t<z) == list(range(a,z,4))
    assert rows[at(18,14)] == {1,3,5,6,7}
    assert all(len(rows[t])>=4 for t in s.HATS | s.BASS)
    assert all(max(rows[t])-min(rows[t])>=5 for t in s.BASS)
    assert all(len(rows[t])>=4 for t in (at(8,12),at(8,14),at(9),at(9,6),at(9,10),at(9,14)))
    drive = [rows[t] for t in sorted(rows) if 66*M<=t<73*M]
    assert len(drive)==80 and drive==drive[:16]*5
    scroll = {t:(dist,rate) for t,dist,rate in detail['scroll']}
    for a,z in zip(s.BRAKE,s.BRAKE[1:]):
        assert abs(scroll[z][0]-scroll[a][0]-v.FAST)<1e-5
    speeds = [scroll[t][1] for t in s.BRAKE[:-1]]
    assert all(a>b for a,b in zip(speeds,speeds[1:]))
    assert abs(scroll[s.BRAKE[-1]][1]-1)<1e-6

    engine=Engine(DEFAULT_DLL)
    full=evaluate(engine,s.DEST,SimpleNamespace(sync_ms=2,near_ms=80))
    full.pop('path')
    assert full['eligible'] and not full['ln_dan_reference']
    assert full['ln_dan']==12 and full['ln_dan_label']=='Azimuth Dan Mid'
    review=measure_scores(engine,raw,detail)
    assert review['full']==12 and sum(b['notes'] for b in review['bars'])==len(ns)

    def stats(score,a,z,step):
        section=[(t,c,min(d,z-t)) for t,c,d in score if a<=t<z]
        heads={(t,c) for t,c,_ in section}
        pairs=[d for t,c,d in section if (t-step,c) in heads]
        analysis=engine.analyze(s.render(section),2.5)
        return dict(notes=len(section),holds=sum(d>0 for t,c,d in section),
                    pairs=len(pairs),shields=sum(d>0 for d in pairs),
                    prism_ln=round(analysis['prism']['ln'],2),
                    dan=analysis['dan']['ln']['raw_dan'])
    compare={}
    for name,a,z,step in [('triplets',32*M,at(35,8),8),('drive',66*M,68*M,6),
                          ('brake',68*M,73*M,6),('rap',75*M,86*M,6),
                          ('first',40*M,64*M,6),('final',98*M,122*M,6),
                          ('stairs',116*M,at(119,12),4)]:
        compare[name]=dict(start_ms=ms(a),end_ms=ms(z),
                           venom=stats(s.OLD,a,z,step),backlash=stats(ns,a,z,step))
    for name in ('triplets','rap'):
        for metric in ('pairs','shields','notes'):
            assert compare[name]['backlash'][metric]>compare[name]['venom'][metric]
    return dict(full=full,clearance_ms=min(gaps),review_bars=len(review['bars']),
                play=summarize(ns,-M,128*M),comparison=compare)


if __name__=='__main__':
    report=check()
    (ROOT/'analysis'/'backlash-v2.json').write_text(
        json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(report['full']['file_md5'],report['full']['ln_dan_label'],report['play'])
    print(report['comparison'])
