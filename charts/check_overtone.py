"""Check the seven changes requested on Predatory [Refraction]."""
from collections import defaultdict
from hashlib import md5
import json
from types import SimpleNamespace
from zipfile import ZipFile

import overtone as o
from overtone import M, S, ROOT, ms
from check_refraction import compare
from ln_analyze import DEFAULT_DLL, Engine, evaluate, parse_header, parse_notes
from ln_runs import runs

SOURCE='c5bdb71e81b32802f71e7007748ac9f3'

def verify():
    old=o.second.compose()
    assert o.second.DEST.read_bytes()==o.second.render(old)
    assert md5(o.second.DEST.read_bytes()).hexdigest()==SOURCE
    notes=o.compose()
    raw=o.DEST.read_bytes()
    with ZipFile(o.PACKAGE) as z:
        assert sorted(z.namelist())==sorted([o.DEST.name,o.AUDIO.name])
        assert z.read(o.DEST.name)==raw==o.render(notes)
        assert z.read(o.AUDIO.name)==o.AUDIO.read_bytes()
    parsed=parse_notes(parse_header(raw)[2])
    assert sorted((a,c,b or 0) for a,b,c in parsed)==[
        (ms(t),c-1,ms(t+d) if d else 0) for t,c,d in notes]
    starts,_,levels=o.score()
    def intact(ns):
        return [n for n in ns if n[0]%M<starts.get(n[0]//M,M)]
    assert intact(notes)==intact(old)
    # The only intentional sub-eighth same-key bursts are the two vocal lines.
    rows=defaultdict(dict)
    last={}
    gaps=[]
    for t,c,d in notes:
        assert 1<=c<=7 and t>=0 and d>=0
        if c in last:
            a,hold=last[c]
            assert t-a>=12 or (84*M<=a<t<86*M and t-a==8)
            if hold:gaps.append(ms(t)-ms(a+hold))
        rows[t][c]=d
        last[c]=t,d
    assert min(gaps)>=40 and not runs(notes,minimum=6)
    assert max(n for *_,n in runs(notes,step=8,minimum=3))<=5
    holds=[]
    for b,i,c in [(57,5,7),(57,8,1),(65,6,2),(65,8,4),(79,8,7),(79,11,6),(81,10,7)]:
        t=b*M+i*S
        length=ms(t+rows[t][c])-ms(t)
        assert length>=500
        holds.append(dict(start_ms=ms(t),lane=c,length_ms=length))
    assert all(i+1 in rows[57*M+(8+i)*S] for i in range(7))
    def times(start,end):
        return sorted(t-start for t in rows if start<=t<end)
    assert times(66*M,68*M)==list(range(0,192,6))
    for t in [*range(66*M,68*M,24),*range(68*M,68*M+48,12)]:
        assert len(rows[t])>=4 and max(rows[t])-min(rows[t])>=5
    assert times(68*M,69*M)==[*range(0,48,12),*range(48,96,3)]
    assert times(84*M,86*M)==[*range(0,49,8),*range(72,145,8),168]
    assert all(len(rows[t])>=3 for t in rows if 84*M<=t<86*M)
    for start,end in [(92*M,92*M+48),(92*M+72,93*M+48)]:
        assert times(start,end)==list(range(0,end-start,4))
        assert all(levels[t]>levels[t+4] for t in range(start,end,8))
    return notes,holds,min(gaps)

def main():
    notes,holds,gap=verify()
    engine=Engine(DEFAULT_DLL)
    report=evaluate(engine,o.DEST,SimpleNamespace(sync_ms=2,near_ms=80))
    report.pop('path')
    assert report['status']=='ok' and report['eligible'] and not report['ln_dan_reference']
    assert report['ln_dan']==12.0 and report['ln_dan_label']=='Azimuth Dan Mid'
    sections=compare(engine,notes)
    windows=sections.pop('windows')
    assert not sections['missed_sixteenths']
    assert sections['hook']['ln_dan']<sections['last_hook']['ln_dan']
    for metric in ('ln_dan','prism_ln','prism'):
        assert all(w[metric]<sections['drop'][metric] for w in windows if w!=sections['drop'])
    report.update(source_md5=SOURCE,holds=holds,min_regrip_ms=gap,sections=sections,
                  eighth_run_max=max(n for *_,n in runs(notes,minimum=1)),
                  twelfth_run_max=max(n for *_,n in runs(notes,step=8,minimum=3)),
                  eight_bar_windows=len(windows))
    (ROOT/'analysis'/'predatory-v3.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    print(report['file_md5'],report['ln_dan_label'],report['note_count'],report['ln_count'],holds)

if __name__=='__main__':main()
