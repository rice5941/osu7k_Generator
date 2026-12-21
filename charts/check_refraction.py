"""Regression checks against the 12 comments on Predatory [Afterimage]."""
from collections import defaultdict
import hashlib
import json
import sys
from types import SimpleNamespace
from zipfile import ZipFile

import refraction as r
from refraction import first, M, S, ROOT, ms
sys.path.insert(0,str(ROOT/'tools'))
from ln_analyze import DEFAULT_DLL, Engine, evaluate, parse_header, parse_notes
from ln_runs import runs

SOURCE='59beef16f73dac32b93123c1dddfb0c2'

def verify():
    original=first.compose()
    assert first.DEST.read_bytes()==first.render(original)
    assert hashlib.md5(first.DEST.read_bytes()).hexdigest()==SOURCE
    ns=r.compose()
    raw=r.DEST.read_bytes()
    with ZipFile(r.PACKAGE) as z:
        assert sorted(z.namelist())==sorted([r.DEST.name,r.AUDIO.name])
        assert z.read(r.DEST.name)==raw==r.render(ns)
        assert z.read(r.AUDIO.name)==r.AUDIO.read_bytes()
    notes=parse_notes(parse_header(raw)[2])
    assert sorted((a,c,e or 0) for a,e,c in notes)==[
        (ms(t),c-1,ms(t+d) if d else 0) for t,c,d in ns]
    assert [n for n in original if not r.edited(n[0])]==[n for n in ns if not r.edited(n[0])]
    assert set(first.read_part(first.LEAD))<=set(ns)
    prev={}
    rows=defaultdict(dict)
    gaps=[]
    for t,c,d in ns:
        assert 0<=t<=t+d<137*M and 1<=c<=7
        if c in prev:
            a,h=prev[c]
            assert t-a>=12 and ms(t)>ms(a+h)
            if h:gaps.append(ms(t)-ms(a+h))
        rows[t][c]=d
        prev[c]=t,d
    assert min(gaps)>=40 and not runs(ns,minimum=6)
    fixed,widths=r.layout()
    assert rows.keys()==widths.keys()
    for t,row in fixed.items():assert row.items()<=rows[t].items()
    for b in (49,105):
        for i,key in enumerate(map(int,'12456765')):
            assert rows[b*M+2*i*S][key]>0
    for i in range(7):assert i+1 in rows[57*M+(8+i)*S]
    for b,seq in r.JACKS.items():
        for item in seq.split():
            slot,keys=item.split('/')
            assert set(map(int,keys))<=rows[b*M+int(slot)*S].keys()
    assert all(t in rows for t in range(94*M,105*M+1,S))
    assert ms(max(rows))==177727
    return ns,original,min(gaps)

def compare(engine,ns):
    def section(a,b):
        clip=[(t-a*M,c,min(d,b*M-t)) for t,c,d in ns if a*M<=t<b*M]
        out=engine.analyze(r.render(clip),2.5)
        return dict(start_ms=ms(a*M),end_ms=ms(b*M),notes=len(clip),
                    ln_count=sum(d>0 for t,c,d in clip),ln_dan=out['dan']['ln']['raw_dan'],
                    prism_ln=round(out['prism']['ln'],4),prism=round(out['prism']['overall'],4))
    verse=defaultdict(set)
    for t,c,d in ns:
        if 23764<=ms(t)<=43816:verse[t].add(c)
    timeline={t for t,c,d in ns}
    missed=[ms(t) for t in range(0,137*M,S) if 122875<=ms(t)<=136996 and t not in timeline]
    return dict(verse_attacks=len(verse),verse_eighths=sum(t%12==0 for t in verse),
                mean_span=round(sum(max(k)-min(k) for k in verse.values())/len(verse),3),
                missed_sixteenths=missed,drop=section(70,78),extension=section(122,130),
                hook=section(50,66),last_hook=section(106,122),bridge=section(94,105),
                windows=[section(a,a+8) for a in range(130)])

def main():
    ns,original,gap=verify()
    engine=Engine(DEFAULT_DLL)
    report=evaluate(engine,r.DEST,SimpleNamespace(sync_ms=2,near_ms=80))
    report.pop('path')
    assert report['status']=='ok' and report['eligible'] and not report['ln_dan_reference']
    assert report['ln_dan']==12 and report['ln_dan_label']=='Azimuth Dan Mid'
    old,now=[compare(engine,x) for x in (original,ns)]
    assert now['verse_eighths']==old['verse_eighths'] and now['mean_span']>old['mean_span']
    assert len(old['missed_sixteenths'])==13 and not now['missed_sixteenths']
    assert now['extension']['ln_dan']>old['extension']['ln_dan']
    assert now['last_hook']['ln_dan']>now['hook']['ln_dan']
    old.pop('windows')
    windows=now.pop('windows')
    peaks={}
    for metric in ('ln_dan','prism_ln','prism'):
        top=sorted(windows,key=lambda w:w[metric],reverse=True)
        assert top[0]==now['drop'] and top[0][metric]>top[1][metric]
        peaks[metric]=top[:2]
    report.update(source_md5=SOURCE,min_regrip_ms=gap,max_eighth_run=max(n for *_,n in runs(ns,minimum=1)),
                  afterimage=old,refraction=now,eight_bar_windows=len(windows),peaks=peaks)
    (ROOT/'analysis'/'predatory-v2.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    print(report['file_md5'],report['ln_dan_label'],report['note_count'],report['ln_count'])
    print(now)

if __name__=='__main__':main()
