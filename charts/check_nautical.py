"""Check the packaged chart, then evaluate the saved bytes with NakuruTool."""
import json
import subprocess
import sys
import zipfile
from collections import Counter
from nautical import ROOT, ms, cuts
import nautical

def check(v2=False):
    if v2:
        import crosscurrent as score
        package=score.PACKAGE
    else:
        score=nautical
        package=ROOT/'Nautical Star 7K.osz'
    chart = ROOT/'songs'/(score.TITLE+'.osu')
    audio = chart.with_name('Nautical Star.mp3')
    with zipfile.ZipFile(package) as z:
        assert z.testzip() is None
        assert sorted(z.namelist()) == sorted([chart.name,audio.name])
        assert z.read(audio.name) == audio.read_bytes()
        raw = z.read(chart.name)
        assert raw == chart.read_bytes() == score.render(score.compose())
    content = raw.decode('utf-8').splitlines()
    for line in ('Mode: 3','AudioFilename: '+audio.name,'CircleSize:7','OverallDifficulty:2.5'):
        assert line in content
    heads, ends, lanes = {}, {}, Counter()
    recovery, intervals = [], []
    last = -1
    for item in content[content.index('[HitObjects]')+1:]:
        x,y,t,kind,sound,tail = item.split(',')
        t,kind,col = int(t),int(kind),int(x)*7//512
        assert 0<=col<7 and kind in (1,128) and t>=last, item
        end = int(tail.split(':')[0]) if kind==128 else t
        if kind==128:
            assert end>t, item
        assert end<=ms(201*32) and t>=0
        assert all(end<=ms(a) or t>=ms(b) for a,b in cuts), item
        if col in heads:
            assert t>ends[col], item
            intervals.append(t-heads[col])
            if heads[col]!=ends[col]:
                recovery.append(t-ends[col])
        heads[col], ends[col], last = t,end,t
        lanes[col]+=1
    assert len(lanes)==7 and min(intervals)>=123 and min(recovery)>=41
    print('Lane counts',sorted(lanes.items()),'min same-lane head interval',min(intervals),
          'ms, min release-to-head',min(recovery),'ms')
    run = subprocess.run([sys.executable, str(ROOT/'tools/ln_analyze.py'),'map',str(chart)],
                         check=True, stdout=subprocess.PIPE)
    row, = json.loads(run.stdout)
    assert row['status']=='ok' and row['note_count']==sum(lanes.values())
    assert row['primary_family']=='ln' and not row['ln_dan_reference']
    assert row['eligible'] and row['ln_dan_label']=='Azimuth Dan Mid',row
    print(row['file_md5'], row['ln_dan_label'],row['ln_dan'],row['ln_dan_genres'])
    row.pop('path')
    if v2:
        assert row['version']=='Crosscurrent'
        sys.path.insert(0,str(ROOT/'tools'))
        from ln_analyze import parse_notes,parse_header
        from study import describe,robustness,motifs
        notes=parse_notes(parse_header(raw)[2])
        stats,examples=describe(notes)
        widths,_=robustness(notes)
        rates,instances=motifs.analyze(notes)
        row['patterns']={
            'mixed_4':widths['mixed_4'],
            'four_ln_counts':[stats['four_ln'+str(n)] for n in range(5)],
            'block_ln_swing':stats['block_ln_swing'],
            'switch_ms':examples['switch'],
            'revoice4_ms':examples['revoice4'],
            'staircase_ms':instances['staircase_share'],
            'exchange_under_hold_share':rates['exchange_under_hold_share']}
        # Regression checks for the three chorus arrivals and the synth response.
        ticks={(t,c):d for t,c,d in score.compose()}
        for b,length in ((56,0),(108,4),(173,6)):
            assert [ticks[b*32+28,c] for c in (2,3,4,7)]==[12,0,0,length]
        for b,p,cols,ends in ((132,0,[2,3,4,5],[6,8,10,12]),
                               (132,16,[2,3,4,5],[8,8,8,8]),
                               (134,16,[6,5,4,3],[6,8,6,8])):
            assert [ticks[b*32+p+2*j,c]+2*j for j,c in enumerate(cols)]==ends
    target='nautical-v2.json' if v2 else 'nautical-v1.json'
    (ROOT/'analysis'/target).write_text(json.dumps(row,indent=2)+'\n',encoding='utf-8')

if __name__=='__main__':
    check(v2='--v2' in sys.argv)

