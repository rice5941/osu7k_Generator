"""Check the rendered chart and compare the two hooks with NakuruTool."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import predatory as s
from predatory import M, S, ROOT, ms
sys.path.insert(0,str(ROOT/'tools'))
from ln_analyze import parse_header, parse_notes
from ln_runs import runs
from check_undertow import patterns

SECTIONS=[
    ('opening',2,18),('verse',18,34),('build',34,49),('hook',50,66),
    ('drop',70,78),('fast_vocal',78,94),('bridge',94,105),
    ('last_hook_aligned',106,122),('last_hook_extended',106,130),
]


def verify(ns):
    with ZipFile(s.PACKAGE) as z:
        assert sorted(z.namelist())==sorted([s.DEST.name,s.AUDIO.name])
        raw=z.read(s.DEST.name)
        assert raw==s.DEST.read_bytes()==s.render(ns)
        assert z.read(s.AUDIO.name)==s.AUDIO.read_bytes()
    lines=raw.decode('utf8').splitlines()
    for field in ('Mode: 3','CircleSize:7','Version:Afterimage','AudioFilename: '+s.AUDIO.name,
                  f'{s.OFFSET},{60000/s.BPM},4,2,0,16,1,0'):
        assert field in lines
    hits=parse_notes(parse_header(raw)[2])
    assert sorted((a,c,e or 0) for a,e,c in hits)==[
        (ms(t),c-1,ms(t+d) if d else 0) for t,c,d in ns]
    prev={}
    rows=defaultdict(dict)
    gaps=[]
    for t,c,d in ns:
        assert 0<=t<=t+d<=136*M and 1<=c<=7
        assert t%S==0 or t%S==3 and t%M//S in s.FLICKS[t//M]
        if c in prev:
            a,h=prev[c]
            assert t-a>=12 and ms(t)>ms(a+h)
            if h:gaps.append(ms(t)-ms(a+h))
        rows[t][c]=d
        prev[c]=t,d
    assert min(gaps)>=40
    fixed,widths=s.layout()
    assert rows.keys()==widths.keys()
    for t,row in fixed.items():
        assert row.items()<=rows[t].items()
    for bar in (49,105):
        assert {t%M//S for t in rows if t//M==bar}=={2,6,8,11,12,14}
        assert not any(t<bar*M<t+d for t,c,d in ns)
    assert set(rows[69*M+12*S])==set(range(1,8))
    assert not any(t//M==69 and t%M>12*S for t in rows)
    assert not runs(ns,minimum=6)
    lead=list(s.read_part(s.LEAD))
    def vocal(base):
        return [(t-base*M,c,d) for t,c,d in lead if base*M<=t<(base+16)*M]
    assert vocal(50)==vocal(106) and vocal(50)
    return dict(min_regrip_ms=min(gaps),lead_ln=len(lead),bpm=s.BPM,offset_ms=s.OFFSET,
                max_eighth_run=max(n for *_,n in runs(ns,minimum=1)),
                lane_counts=dict(sorted(Counter(c for _,c,_ in ns).items())),
                extra_32nd_rows=sum(t%S!=0 for t in rows))


def evaluate(ns):
    with TemporaryDirectory() as folder:
        files=[s.DEST]
        for name,a,b in SECTIONS:
            path=Path(folder)/(name+'.osu')
            clip=[(t-a*M,c,min(d,b*M-t)) for t,c,d in ns if a*M<=t<b*M]
            path.write_bytes(s.render(clip))
            files.append(path)
        data=json.loads(subprocess.check_output(
            [sys.executable,str(ROOT/'tools'/'ln_analyze.py'),'map',*map(str,files)]))
        assert all(r['status']=='ok' and Path(r['path'])==p for r,p in zip(data,files,strict=True))
    full=data[0]
    full.pop('path')
    assert full['eligible'] and not full['ln_dan_reference'] and full['primary_family']=='ln'
    assert full['ln_dan_label']=='Azimuth Dan Mid' and full['ln_dan']==12.0
    assert full['note_count']==len(ns) and full['ln_count']==sum(d>0 for _,_,d in ns)
    clips={}
    for (name,a,b),r in zip(SECTIONS,data[1:],strict=True):
        clips[name]=dict(start_ms=ms(a*M),end_ms=ms(b*M),bars=b-a,
                         **{k:r[k] for k in ('ln_dan','ln_ratio','note_count','ln_count','nps_avg')})
    assert clips['hook']['ln_dan']<clips['last_hook_aligned']['ln_dan']<=clips['last_hook_extended']['ln_dan']
    full['sections']=clips
    return full


if __name__=='__main__':
    notes=s.compose()
    report=verify(notes) | evaluate(notes)
    report['patterns']=patterns(s)
    (ROOT/'analysis'/'predatory-v1.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    print(report['file_md5'],report['ln_dan_label'],report['note_count'],report['ln_count'])
    print({k:v['ln_dan'] for k,v in report['sections'].items()})
