"""Verify the shipped v3 chart and compare aligned chorus excerpts via NakuruTool."""
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import undertow as u
from undertow import B, M, ms


def inspect_package(notes):
    audio = u.DEST.with_name('Nautical Star.mp3')
    with ZipFile(u.PACKAGE) as z:
        assert sorted(z.namelist()) == sorted([audio.name, u.DEST.name])
        assert z.read(audio.name) == audio.read_bytes()
        raw = z.read(u.DEST.name)
        assert raw == u.DEST.read_bytes() == u.render(notes)
    lines = raw.decode('utf-8').splitlines()
    for field in ('Mode: 3', 'CircleSize:7', 'Version:Undertow', 'AudioFilename: '+audio.name):
        assert field in lines
    prev = {}
    short = set()
    waits = []
    for item, (tick, lane, length) in zip(lines[lines.index('[HitObjects]')+1:], notes, strict=True):
        x, _, t, kind, _, tail = item.split(',')
        t = int(t)
        end = int(tail.split(':')[0]) if kind == '128' else t
        assert (1 + int(x)*7//512, t, end) == (lane, ms(tick), ms(tick+length))
        assert 1 <= lane <= 7 and kind == ('128' if length else '1')
        assert 0 <= t <= end <= ms(201*M)
        assert all(end <= ms(a) or t >= ms(b) for a,b in u.CUTS)
        if lane in prev:
            head, release = prev[lane]
            assert t > release, item
            if t-head < 123:
                short.add((lane, head, t))
            if head < release:
                waits.append(t-release)
        prev[lane] = t, end
    assert len(prev) == 7 and min(waits) >= 41
    expected = [(4,46*M+B,8), (4,192*M,6), (6,192*M+B,6)]
    assert short == {(c,ms(a+k*s),ms(a+(k+1)*s)) for c,a,s in expected for k in (0,1)}
    return dict(min_regrip_ms=min(waits), fast_repeats_ms=sorted(short))


def check_rhythm(notes):
    rows = {t for t,_,_ in notes}
    assert all(t % B % (B//u.grid(t//B)) == 0 for t in rows)
    for beat in u.THREE | u.SIX:
        assert set(range(beat*B,(beat+1)*B,B//u.grid(beat))) <= rows
    section = Counter(u.grid(i) for i in range(140*4,155*4+2))
    assert section == {3:59, 6:3}
    ends = {(ms(t),c):ms(t+d) for t,c,d in notes if d}
    assert ends[204027,7] == ends[205126,4] == 206445
    assert ends[204467,1] == 206225
    assert ends[224247,3] < ends[223917,7] < ends[224247,6]
    return dict(rows_by_grid=Counter(u.grid(t//B) for t in rows), bridge_beats=section)


def patterns(u=u):
    sys.path.insert(0,str(u.ROOT/'tools'))
    from ln_analyze import parse_header, parse_notes
    from study import describe, motifs, robustness
    notes = parse_notes(parse_header(u.DEST.read_bytes())[2])
    stats, _ = describe(notes)
    widths, _ = robustness(notes)
    rates, _ = motifs.analyze(notes)
    return dict(four_ln_counts=[stats[f'four_ln{i}'] for i in range(5)],
                mixed_4=widths['mixed_4'], block_ln_swing=stats['block_ln_swing'],
                exchange_under_hold_share=rates['exchange_under_hold_share'])


def evaluate(notes, u=u):
    choruses = [(56,75),(108,123),(173,192)]
    equal = [(a,a+15) for a,_ in choruses]
    windows = sorted(set(equal+choruses))
    with TemporaryDirectory() as folder:
        paths = [u.DEST]
        for a,b in windows:
            clip = [(t-a*M,c,min(d,b*M-t)) for t,c,d in notes if a*M <= t < b*M]
            path = Path(folder)/f'bars-{a}-{b}.osu'
            path.write_bytes(u.render(clip))
            paths.append(path)
        data = json.loads(subprocess.check_output(
            [sys.executable,str(u.ROOT/'tools/ln_analyze.py'),'map',*map(str,paths)]))
        assert len(data) == len(paths)
        assert all(r['status']=='ok' and Path(r['path'])==p for r,p in zip(data,paths))
    full = data[0]
    full.pop('path')
    assert full['eligible'] and full['primary_family']=='ln' and not full['ln_dan_reference']
    assert full['ln_dan_label']=='Azimuth Dan Mid' and full['ln_dan']==12.0
    assert full['note_count']==len(notes) and full['ln_count']==sum(d>0 for _,_,d in notes)
    stats = {}
    for (a,b), r in zip(windows,data[1:]):
        stats[a,b] = dict(start_ms=ms(a*M),end_ms=ms(b*M),bars=b-a,
                          **{k:r[k] for k in ('ln_dan','note_count','ln_ratio','nps_avg')})
    for key, group in [('first_15_bars',equal), ('choruses',choruses)]:
        full[key] = [stats[w] for w in group]
        levels = [r['ln_dan'] for r in full[key]]
        assert levels[0] < levels[1] < levels[2], levels
        print(key, levels)
    return full


if __name__=='__main__':
    notes = u.compose()
    checks = inspect_package(notes) | check_rhythm(notes)
    report = evaluate(notes) | checks
    report['patterns'] = patterns()
    print(report['file_md5'], report['ln_dan_label'], report['ln_dan'])
    (u.ROOT/'analysis'/'nautical-v3.json').write_text(json.dumps(report,indent=2)+'\n', encoding='utf-8')

