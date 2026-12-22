"""Compare the playable chart to the reviewed Backlash without a target grade gate."""
from collections import Counter, defaultdict
from hashlib import md5
import json
import sys
from types import SimpleNamespace
from zipfile import ZipFile

import crossfire as s
from crossfire import ROOT, ms, backlash

sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'tools/review')]
from ln_analyze import DEFAULT_DLL, Engine, evaluate
from ln_runs import runs
from server import chart, measure_scores


def jacks(notes, start, stop, step):
    rows = defaultdict(dict)
    for t, c, d in notes:
        if start <= t < stop:
            rows[t][c] = d
    pairs = {t: row.keys() & rows.get(t-step, {}).keys() for t, row in rows.items()}
    stats = dict(left=0, right=0, center=0, shields=0, adjacent_move=0,
                 same_hand_move=0, multi=0, unsplit=0)
    for t, group in pairs.items():
        for c in group:
            stats['left' if c < 4 else 'right' if c > 4 else 'center'] += 1
            stats['shields'] += int(rows[t][c] > 0)
        if len(group) >= 2:
            stats['multi'] += 1
            stats['unsplit'] += int(not (len(group)==2 and min(group)<4<max(group)))
        prev = pairs.get(t-step, set())
        stats['adjacent_move'] += int(any(abs(c-d)==1 for c in group for d in prev))
        if len(group)==len(prev)==1 and (min(group)-4)*(min(prev)-4)>0:
            stats['same_hand_move'] += 1
    stats['pairs'] = sum(map(len, pairs.values()))
    return stats


def check():
    source = backlash.DEST.read_bytes()
    assert md5(source).hexdigest() == 'ca65a15408a6367774c986fc9133cd38'
    initial, notes = backlash.compose(), s.compose()
    assert source == backlash.render(initial)
    raw = s.DEST.read_bytes()
    assert raw == s.render(notes)
    with ZipFile(s.PACKAGE) as archive:
        assert sorted(archive.namelist()) == sorted([s.DEST.name, s.AUDIO.name])
        for file in (s.DEST, s.AUDIO):
            assert archive.read(file.name) == file.read_bytes()

    _, old, _ = chart(backlash.DEST)
    info, new, audio = chart(s.DEST)
    assert audio == s.AUDIO and info['version'] == 'Crossfire'
    assert new['notes'] == [(ms(t), ms(t+d) if d else None, c-1) for t,c,d in notes]
    assert all(abs(rate-1)<1e-8 for _,_,rate in new['scroll'])
    for field in ('hits', 'marks', 'tempo'):
        assert new[field] == old[field]
    assert Counter((a,b) for a,b,c in old['notes']) == Counter((a,b) for a,b,c in new['notes'])
    delta = set(new['notes']) ^ set(old['notes'])
    assert all(38369 <= a <= 42719 or 92722 <= a <= 113201 for a,_,_ in delta)
    assert all(any(a<=t<z for a,z,_,_ in s.PARTS) for t,c,d in set(initial)^set(notes))
    last, gaps = {}, []
    for a,b,c in new['notes']:
        if c in last:
            t,end = last[c]
            assert a-t >= 96
            if end is not None:
                gaps.append(a-end)
        last[c] = a,b
    assert min(gaps)>=40 and not runs(notes)
    comparison = {}
    for name,(a,z,k,_) in zip(('triplets','rap'),s.PARTS,strict=True):
        before, after = [jacks(ns,a,z,k) for ns in (initial,notes)]
        assert not runs([n for n in notes if a<=n[0]<z],k,3)
        for metric in ('pairs','shields'):
            assert before[metric]==after[metric]
        for metric in ('center','adjacent_move','same_hand_move','unsplit'):
            assert after[metric]==0
        comparison[name]=dict(before=before,after=after)
    engine=Engine(DEFAULT_DLL)
    full=evaluate(engine,s.DEST,SimpleNamespace(sync_ms=2,near_ms=80))
    full.pop('path')
    review=measure_scores(engine,raw,new)
    assert review['full']==full['ln_dan']
    assert sum(r['notes'] for r in review['bars'])==len(notes)
    return dict(full=full,moved_notes=len(delta)//2,min_clearance_ms=min(gaps),
                review_bars=len(review['bars']),comparison=comparison)


if __name__ == '__main__':
    report=check()
    (ROOT/'analysis'/'crossfire-v3.json').write_text(
        json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(report['full']['ln_dan_label'],report['comparison'])
