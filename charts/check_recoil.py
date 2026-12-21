"""Compare Overtone and Recoil on the two sung phrases at 1:49."""
from hashlib import md5
import json
from types import SimpleNamespace
from zipfile import ZipFile

import recoil as r
from check_refraction import compare
from ln_analyze import DEFAULT_DLL, Engine, evaluate, parse_header, parse_notes
from ln_runs import runs

SOURCE='3b7b756f6f09f907922e787de5cc0a61'

def rhythm(notes):
    return sorted((t,d) for t,c,d in notes)

def repeated(notes):
    phrase=[n for n in notes if r.START<=n[0]<r.END]
    chains=runs(phrase,step=8,minimum=2)
    return dict(attacks=len({t for t,c,d in phrase}),
                repeats=sum(n-1 for a,b,c,n in chains),
                runs_of_three_or_more=sum(n>=3 for a,b,c,n in chains),
                longest=max(n for a,b,c,n in chains))

def main():
    old=r.overtone.compose()
    notes=r.compose()
    assert md5(r.overtone.DEST.read_bytes()).hexdigest()==SOURCE
    assert r.overtone.render(old)==r.overtone.DEST.read_bytes()
    raw=r.DEST.read_bytes()
    with ZipFile(r.PACKAGE) as z:
        assert z.read(r.DEST.name)==raw==r.render(notes)
        assert z.read(r.AUDIO.name)==r.AUDIO.read_bytes()
    hits=parse_notes(parse_header(raw)[2])
    assert [(a,c,b or 0) for a,b,c in hits]==[
        (r.ms(t),c-1,r.ms(t+d) if d else 0) for t,c,d in notes]
    assert rhythm(old)==rhythm(notes)
    changed=set(notes)^set(old)
    assert all(109646<=r.ms(t)<=112335 and d<=5 for t,c,d in changed)
    assert repeated(old)['runs_of_three_or_more']==7
    assert runs(notes,step=8,minimum=3)==[(r.START,r.START+16,2,3)]
    assert not runs(notes,minimum=6)
    last={}
    gaps=[]
    for t,c,d in notes:
        if c in last:
            a,h=last[c]
            assert t-a>=12 or (r.START<=a<t<r.END and t-a==8)
            if h:gaps.append(r.ms(t)-r.ms(a+h))
        last[c]=t,d
    assert min(gaps)>=40
    engine=Engine(DEFAULT_DLL)
    report=evaluate(engine,r.DEST,SimpleNamespace(sync_ms=2,near_ms=80))
    report.pop('path')
    assert report['eligible'] and not report['ln_dan_reference']
    assert report['ln_dan']==12 and report['ln_dan_label']=='Azimuth Dan Mid'
    sections=compare(engine,notes)
    windows=sections.pop('windows')
    for metric in ('ln_dan','prism_ln','prism'):
        assert max(w[metric] for w in windows if w!=sections['drop'])<sections['drop'][metric]
    report.update(source_md5=SOURCE,sections=sections,eight_bar_windows=len(windows),
                  min_regrip_ms=min(gaps),moved_notes=len(changed)//2,
                  overtone=repeated(old),recoil=repeated(notes))
    (r.ROOT/'analysis'/'predatory-v4.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    print(report['file_md5'],report['ln_dan_label'],report['moved_notes'],report['overtone'],report['recoil'])

if __name__=='__main__':main()
