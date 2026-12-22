"""Check both reviewed rolls in the serialized chart and the local archive."""
from hashlib import md5
import json
from types import SimpleNamespace
from zipfile import ZipFile

import overdrive as s
from overdrive import base, ROOT, M, pos, ms
from check_express import DEFAULT_DLL, Engine, chart, evaluate, measure_scores, runs

RANGES = ((79867,81496),(118787,121347))


def check():
    original = base.DEST.read_bytes()
    assert md5(original).hexdigest() == 'eb9a083e4bfd9da3df8666ea28bee942'
    assert original == base.render(base.compose())
    data = s.DEST.read_bytes()
    notes = s.compose()
    assert data == s.render(notes)
    with ZipFile(s.PACKAGE) as archive:
        assert sorted(archive.namelist()) == sorted([s.DEST.name,s.AUDIO.name])
        for file in (s.DEST,s.AUDIO):
            assert archive.read(file.name) == file.read_bytes()

    _,before,_ = chart(base.DEST)
    info,new,audio = chart(s.DEST)
    assert info['version']=='Overdrive' and audio==s.AUDIO
    assert new['notes']==[(ms(t),ms(t+d) if d else None,c-1) for t,c,d in notes]
    for field in ('tempo','scroll','marks'):
        assert before[field]==new[field]
    delta = set(before['notes']) ^ set(new['notes'])
    assert all(any(a<=t<=z for a,z in RANGES) for t,_,_ in delta)
    assert {(t,c,d) for t,row in base.voices().items() for c,d in row.items()} <= set(notes)
    hits={t for t,_,_ in new['notes']}
    assert hits=={event[0] for event in new['hits']}
    for bar in (63,94):
        for beat in range(4):
            t=bar*M+beat*24
            assert {u for u in hits if ms(t)<=u<ms(t+24)} == {
                ms(t+i) for i in (0,12,15,18,21)}
    assert {u for u in hits if 120000<=u<121250} == {
        ms(pos(95)+i) for i in [*range(0,48,6),*range(48,M,3)]}
    last,clearance={},[]
    for a,b,c in new['notes']:
        if c in last:
            prev,tail=last[c]
            assert a-prev>=155
            if tail is not None:clearance.append(a-tail)
        last[c]=a,b
    assert min(clearance)>=40 and not runs(notes)
    engine=Engine(DEFAULT_DLL)
    full=evaluate(engine,s.DEST,SimpleNamespace(sync_ms=2,near_ms=80))
    full.pop('path')
    review=measure_scores(engine,data,new)
    assert review['full']==full['ln_dan']
    assert sum(row['notes'] for row in review['bars'])==len(notes)
    changes=[]
    for a,z in RANGES:
        old={t for t,_,_ in before['notes'] if a<=t<=z}
        now={t for t in hits if a<=t<=z}
        changes.append(dict(start_ms=a,end_ms=z,added_ms=sorted(now-old),removed_ms=sorted(old-now)))
    return dict(full=full,min_clearance_ms=min(clearance),changes=changes)


if __name__=='__main__':
    report=check()
    (ROOT/'analysis'/'overdrive-v2.json').write_text(
        json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(report['full']['file_md5'],report['full']['ln_dan_label'],report['changes'])
