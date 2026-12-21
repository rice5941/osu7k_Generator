"""Verify alternate arrangements, including the release safety margins and musical anchors."""
from hashlib import md5
import json
from types import SimpleNamespace
from zipfile import ZipFile

from clean_mix import compose, parallax, pursuit
from check_refraction import compare  # also makes tools/ importable
from check_undertow import evaluate as choruses
from ln_analyze import Engine, DEFAULT_DLL, parse_notes, parse_header, evaluate
from ln_runs import runs


def check(song):
    src = song.source
    old = src.compose()
    notes = compose(src, song.phrases)
    assert src.render(old) == src.DEST.read_bytes()
    with ZipFile(song.package) as z:
        assert sorted(z.namelist()) == sorted([song.DEST.name, song.audio.name])
        assert z.read(song.audio.name) == song.audio.read_bytes()
        raw = z.read(song.DEST.name)
        assert raw == song.DEST.read_bytes() == song.render(notes)
    assert f'Version:{song.name}' in raw.decode().splitlines()
    hits = parse_notes(parse_header(raw)[2])
    assert [(a,c+1,b or 0) for a,b,c in hits] == [
        (src.ms(t),c,src.ms(t+d) if d else 0) for t,c,d in notes]
    removed = set()
    if song is parallax:
        removed = {74*src.M+60}
        before = compose(src, [p for p in song.phrases if p[3] != 'rest'])
        assert md5(song.render(before)).hexdigest() == 'b207f283c0a92d17476fa16a759b64d0'
        assert set(before) - set(notes) == {(7164,2,6), (7164,4,0)}
        assert not set(notes) - set(before)
    assert {t for t,c,d in old} - removed == {t for t,c,d in notes}
    assert {n for n in old if n[2] >= 18} == {n for n in notes if n[2] >= 18}
    last = {}
    source_heads = {(t,c) for t,c,d in old}
    gaps = []
    for t,c,d in notes:
        assert 1 <= c <= 7 and d >= 0
        if c in last:
            a,h = last[c]
            assert t-a >= 12 or (t-a >= 8 and (t,c) in source_heads and (a,c) in source_heads and (
                song is parallax or src.START <= a < t < src.END))
            if h:
                gaps.append(src.ms(t)-src.ms(a+h))
        last[c] = t,d
    assert min(gaps) >= 40
    previous = runs(old)
    for t,u,c,_ in runs(notes):
        assert any(k == c and a <= t and u <= b for a,b,k,_ in previous)
    diff = set(old) ^ set(notes)
    M = src.M
    if song is parallax:
        assert {(t,c,d) for (t,c),d in src.v6.vocals().items()} <= set(notes)
        assert {(t,c,d) for (t,c),(d,_) in src.v6.v.voices().items()
                if 92*M <= t < 99*M} <= set(notes)
        protected = [(src.WIDE,src.WIDE+M), (src.v7.p.START,src.v7.p.STOP),
                     (src.SPEED-6,src.SPEED+72), (92*M,99*M)]
        protected += [(b*M,(b+1)*M) for b in src.PIANO]
        protected += [(a,a+104) for a in src.REPLIES]
        for a,b in src.REFRAINS:
            for t,u,c,count in runs([x for x in notes if a <= x[0] < b], minimum=5):
                assert c != 1 and count <= 5
        report = choruses(notes, song)
    else:
        # Recoil already rephrased the original 12th/24th vocal passages.
        lead = set(src.predatory.read_part(src.predatory.LEAD))
        assert lead & set(old) == lead & set(notes)
        protected = [(a*M,b*M) for a,b in [(18,33),(49,50),(57,58),(65,78),
                                             (84,86),(92,94),(105,106),(130,137)]]
        engine = Engine(DEFAULT_DLL)
        report = evaluate(engine, song.DEST, SimpleNamespace(sync_ms=2,near_ms=80))
        report.pop('path')
        sections = compare(engine,notes)
        windows = sections.pop('windows')
        for metric in ('ln_dan','prism_ln','prism'):
            assert all(w == sections['drop'] or w[metric] < sections['drop'][metric] for w in windows)
        assert not sections['missed_sixteenths']
        report.update(sections=sections, eight_bar_windows=len(windows))
    for a,b in protected:
        assert not any(a <= t < b for t,c,d in diff), (a,b)
    assert report['eligible'] and not report['ln_dan_reference']
    assert report['ln_dan'] == 12 and report['ln_dan_label'] == 'Azimuth Dan Mid'
    report.update(phrases=len(song.phrases), min_regrip_ms=min(gaps),
                  altered_rows=len({t for t,c,d in diff}), sustained_18_ticks=sum(d>=18 for t,c,d in notes))
    return report


if __name__ == '__main__':
    checks = {song.name: check(song) for song in (parallax,pursuit)}
    (parallax.ROOT/'analysis/clean-mix.json').write_text(json.dumps(checks,indent=2)+'\n', encoding='utf8')
    for name, report in checks.items():
        print(name, *(report[k] for k in ('file_md5','note_count','ln_count','ln_ratio','ln_dan',
                                          'min_regrip_ms','altered_rows','sustained_18_ticks')))
