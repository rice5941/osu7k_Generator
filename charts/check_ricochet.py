"""Verify that only the two reviewed phrases were revoiced."""
from collections import Counter, defaultdict
from hashlib import md5
import json
from types import SimpleNamespace
from zipfile import ZipFile

import ricochet as s
from ricochet import prev, ROOT, M, ms
from check_crossfire import DEFAULT_DLL, Engine, evaluate, chart, measure_scores, jacks, runs


def patterns(notes, a, z, step):
    rows = defaultdict(set)
    for t,c,d in notes:
        if a<=t<z:
            rows[t].add(c)
    widths = Counter(tuple(len(rows.get(t+i,())) for i in range(0,24,step))
                     for t in range(a,z,24))
    return dict(width_sequences=len(widths), most_common_count=max(widths.values()),
                outer_pairs=sum(group=={1,7} for group in rows.values()),
                **jacks(notes,a,z,step))


def check():
    initial,notes = prev.compose(),s.compose()
    src = prev.DEST.read_bytes()
    assert md5(src).hexdigest()=='ae196b462ba83a949ec8f119a06e0235'
    assert prev.render(initial)==src
    raw = s.DEST.read_bytes()
    assert s.render(notes)==raw
    with ZipFile(s.PACKAGE) as archive:
        assert sorted(archive.namelist())==sorted([s.DEST.name,s.AUDIO.name])
        for file in (s.DEST,s.AUDIO):
            assert archive.read(file.name)==file.read_bytes()
    _,old,_=chart(prev.DEST)
    info,new,audio=chart(s.DEST)
    assert audio==s.AUDIO and info['version']=='Ricochet'
    assert new['notes']==[(ms(t),ms(t+d) if d else None,c-1) for t,c,d in notes]
    for field in ('hits','marks','tempo','scroll'):
        assert old[field]==new[field]
    delta=set(new['notes'])^set(old['notes'])
    assert all(38359<=a<=42530 or 92637<=a<=113187 for a,_,_ in delta)
    assert Counter((t,d) for t,c,d in initial if d)==Counter((t,d) for t,c,d in notes if d)
    assert Counter(t//M for t,c,d in initial)==Counter(t//M for t,c,d in notes)
    for t,c,d in set(initial)^set(notes):
        assert d<18
        assert not (t//M in (78,82) and t%M>=48)
    last,gaps={},[]
    for a,b,c in new['notes']:
        if c in last:
            t,end=last[c]
            assert a-t>=96
            if end is not None:gaps.append(a-end)
        last[c]=a,b
    assert min(gaps)>=40 and not runs(notes)
    sections={}
    for name,(a,z,step,_) in zip(('triplets','rap'),prev.PARTS,strict=True):
        before,after=[patterns(ns,a,z,step) for ns in (initial,notes)]
        assert after['width_sequences']>before['width_sequences']
        assert after['most_common_count']<before['most_common_count']
        assert not runs([n for n in notes if a<=n[0]<z],step,3)
        for metric in ('center','adjacent_move','same_hand_move','unsplit'):
            assert after[metric]==0
        sections[name]=dict(before=before,after=after)
    engine=Engine(DEFAULT_DLL)
    full=evaluate(engine,s.DEST,SimpleNamespace(sync_ms=2,near_ms=80))
    full.pop('path')
    review=measure_scores(engine,raw,new)
    assert review['full']==full['ln_dan']
    assert sum(bar['notes'] for bar in review['bars'])==len(notes)
    return dict(full=full,min_clearance_ms=min(gaps),comparison=sections)


if __name__=='__main__':
    report=check()
    (ROOT/'analysis'/'ricochet-v4.json').write_text(
        json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(report['full']['file_md5'],report['full']['ln_dan_label'],report['comparison'])
