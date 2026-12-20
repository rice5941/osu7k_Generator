"""Full-corpus study. Run from project root with python tools/study.py."""
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median
from itertools import groupby
import csv, hashlib, json, gzip
from ln_analyze import parse_header, parse_notes, quantile

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'analysis'/'patterns'
CACHE=ROOT/'data'/'patterns'
OUT.mkdir(exist_ok=True,parents=True)
CACHE.mkdir(exist_ok=True,parents=True)
V1='e2e034e200ac69fbae773be9a9ce2913'
MIRROR=[int(f'{n:07b}'[::-1],2) for n in range(128)]
def corpus():
    with (ROOT/'data/LN_learning/maps.csv').open(encoding='utf-8-sig') as f:
        src=list(csv.DictReader(f))
    assert len(src)==len(set(x['md5'] for x in src))==330
    v=json.loads((ROOT/'analysis/nautical-v1.json').read_text(encoding='utf8'))
    v.update(md5=V1,path=str(next((ROOT/'songs').glob('*Guiding Light*.osu'))))
    for m in src+[v]:
        raw=Path(m['path']).read_bytes()
        assert hashlib.md5(raw).hexdigest()==m['md5']
        ns=parse_notes(parse_header(raw)[2])
        assert len(ns)==int(m['note_count']) and sum(bool(e) for _,e,c in ns)==int(m['ln_count'])
        yield {k:m[k] for k in ('md5','artist','title','version','creator','ln_dan_label','note_count','ln_count')},ns

def ratio(a,b):
    return a/b if b else None

def describe(ns):
    # Exact simultaneous heads. A row stores all attacked lanes and the LN subset.
    ts=[]; heads=[]; holds=[]
    mixed=chords=staged=multiple=split=one=anchors=0
    ex=defaultdict(list)
    widths=Counter()
    for t,g in groupby(ns,key=lambda n:n[0]):
        g=list(g)
        h=sum({1<<c for _,_,c in g})
        l=sum({1<<c for _,e,c in g if e})
        ts.append(t);heads.append(h);holds.append(l)
        if h.bit_count()==4:
            widths[l.bit_count()]+=1
            if 0<l<h:ex['mixed4'].append(t)
        if h.bit_count()>=2:
            chords+=1
            if l and l!=h:
                mixed+=1
                ex['mixed'].append(t)
        ends=sorted(e for _,e,c in g if e)
        if len(ends)>=2:
            multiple+=1
            if ends[-1]-ends[0]>2:staged+=1
            if ends[-1]-ends[0]>=200:
                split+=1; ex['split200'].append(t)
        if ends and ends[-1]-t>=400:
            anchors+=1
            one+=int(sum(e-t>=400 for e in ends)==1)
    m={'chord_mix':ratio(mixed,chords),'staggered':ratio(staged,multiple),
       'split200':ratio(split,multiple),'single_anchor':ratio(one,anchors)}
    m.update({f"four_ln{i}":widths[i] for i in range(5)})
    # One occurrence per sliding window. Search earlier, non-overlapping
    # occurrences in this chart. Exact lane shapes, optionally mirrored.
    for size in (4,8):
        seen={}; lnseen={}; windows=direct=flipped=typed=0
        recent=change=0
        pairs=[]
        for i in range(len(ts)-size+1):
            if ts[i+size-1]-ts[i]>250*size or not any(holds[i:i+size]):continue
            windows+=1
            key=tuple(heads[i:i+size])
            key2=tuple(map(MIRROR.__getitem__,key))
            lk=tuple(holds[i:i+size])
            shape=min((key,lk),(key2,tuple(map(MIRROR.__getitem__,lk))))
            if seen.get(key,i)<=i-size:direct+=1
            elif seen.get(key2,i)<=i-size:flipped+=1
            if lnseen.get(shape,i)<=i-size:typed+=1
            seen.setdefault(key,i);lnseen.setdefault(shape,i)
            # Immediate repeat of same columns and rhythm, compare LN assignments.
            if i>=size and heads[i-size:i]==list(key) and 0<ts[i]-ts[i-size]<=size*250:
                if all(abs((ts[j]-ts[i])-(ts[j-size]-ts[i-size]))<=4 for j in range(i+1,i+size)):
                    recent+=1
                    if list(lk)!=holds[i-size:i]:
                        change+=1
                        pairs.append(ts[i-size])
        m.update({f'lanes{size}':ratio(direct+flipped,windows),f'flip_only{size}':ratio(flipped,windows),
                  f'lanes_ln{size}':ratio(typed,windows),f'immediate{size}':ratio(recent,windows),
                  f'changed{size}':ratio(change,recent),f'eligible{size}':windows})
        ex[f'revoice{size}']=pairs
    # 16-head blocks. Exclude long rests by splitting at >500 ms.
    blocks=[];chunks=[];start=0
    for i in range(1,len(ts)+1):
        if i==len(ts) or ts[i]-ts[i-1]>500:
            for k in range(start,i-15,16):
                lanes=sum(v.bit_count() for v in heads[k:k+16])
                cnt=sum(v.bit_count() for v in holds[k:k+16])
                blocks.append(cnt/lanes)
                chunks.append((ts[k],ts[k+15],cnt/lanes))
            start=i
    qs=sorted(blocks)
    m.update(block_ln_swing=quantile(qs,.9)-quantile(qs,.1),
             block_low=ratio(sum(f<.25 for f in blocks),len(blocks)),
             block_high=ratio(sum(f>=.9 for f in blocks),len(blocks)))
    for a,b in zip(chunks,chunks[1:]):
        if b[0]-a[1]<=500 and abs(a[2]-b[2])>=.55:ex['switch'].append(b[0])
    m['big_switch']=ratio(len(ex['switch']),sum(b[0]-a[1]<=500 for a,b in zip(chunks,chunks[1:])))
    return m,ex

def save_csv(path,items):
    with path.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(items[0]))
        w.writeheader()
        w.writerows(items)

def robustness(ns):
    rows=[]
    attacks=defaultdict(list)
    for s,e,c in ns: attacks[s].append((e,c))
    for s,group in attacks.items():
        h=sum({1<<c for e,c in group})
        l=sum({1<<c for e,c in group if e})
        rows.append((s,h,l))
    # Group copies that have the exact same sequence of chords and LN starts,
    # including full-chart mirror and rate edits. Timing and tail length ignored.
    seq=bytes(n for t,h,l in rows for n in (h,l))
    signature=hashlib.sha256(min(seq,seq.translate(bytes(MIRROR*2)))).hexdigest()
    out={'family':signature}
    for size in (2,3,4):
        flags=[0<l<h for t,h,l in rows if h.bit_count()==size]
        out['mixed_'+str(size)]=ratio(sum(flags),len(flags))
    for n,offset in [(8,0),(16,8),(32,0)]:
        f=[]
        for k in range(offset,len(rows)-n+1,n):
            b=rows[k:k+n]
            if any(y[0]-x[0]>500 for x,y in zip(b,b[1:])):continue
            f.append(sum(l.bit_count() for t,h,l in b)/sum(h.bit_count() for t,h,l in b))
        f.sort()
        out[f'swing_{n}_{offset}']=quantile(f,.9)-quantile(f,.1) if f else None
    periods=defaultdict(list)
    for s,e,c in ns:periods[int((s-ns[0][0])//2000)].append(bool(e))
    f=sorted(sum(g)/len(g) for g in periods.values() if len(g)>=10)
    out['swing_2s']=quantile(f,.9)-quantile(f,.1)
    # Anchor on one side, observe whether the other columns on that side
    # are still playing. Column 4 excluded as either thumb can take it.
    from bisect import bisect_right,bisect_left
    times=list(attacks)
    a=b=cross=both=0
    ex=defaultdict(list)
    for s,e,c in ns:
        if not e or e-s<400 or c==3:continue
        a+=1
        own,other=(7,112) if c<3 else (112,7)
        inside=rows[bisect_right(times,s+2):bisect_left(times,e-2)]
        same=sum(bool(h&own&~(1<<c)) for t,h,l in inside)
        opp=sum(bool(h&other) for t,h,l in inside)
        if same>=2:b+=1
        if same==0 and opp>=3:cross+=1;ex['free_side'].append(s)
        if same>=2 and opp>=2:both+=1;ex['both'].append(s)
    out.update(anchor_count=a,anchor_same=ratio(b,a),anchor_cross=ratio(cross,a),anchor_both=ratio(both,a))
    return out,ex

import ln_motifs as motifs
def mine():
    table=[]; hit=Counter(); coverage=Counter(); first={}
    count=0
    for idx,(meta,ns) in enumerate(corpus()):
        m,ex=describe(ns)
        b,extra=robustness(ns)
        top,found=motifs._scan(ns)
        ex.update(extra);ex.update(found)
        for k,den in top.items():
            m[k]=ratio(len(found[k]),den)
            m[k+'_count']=len(found[k])
            m[k+'_eligible']=den
        if meta['md5']!=V1:
            local=set()
            for key,t in motifs.patterns(ns):
                if not any(l for p,l in key[0]):continue
                flat=bytes([v for pair in key[0] for v in pair]+list(key[1]))
                count+=1;hit[flat]+=1;local.add(flat)
                first.setdefault(flat,(idx,t))
            coverage.update(local)
        row={**meta,**b,**m}
        table.append(row)
        with gzip.open(CACHE/(meta['md5']+'.json.gz'),'wt',compresslevel=2) as f:json.dump([ns,dict(ex)],f,separators=(',',':'))
        if idx%50==0: print(idx,flush=True)
    save_csv(OUT/'maps.csv',table)
    summary(table)
    def keys(n):return ''.join(str(c+1) for c in range(7) if n>>c&1) or '-'
    def pattern_row(k):
        idx,t=first[k]
        return dict(maps=coverage[k],windows=hit[k],taps=' '.join(keys(n) for n in k[:8:2]),
          LN=' '.join(keys(n) for n in k[1:8:2]),rhythm=' '.join(map(str,k[8:])),
          sample_md5=table[idx]['md5'],ms=t)
    order=sorted(hit,key=lambda k:(-coverage[k],-hit[k],k))
    save_csv(OUT/'frequent.csv',[pattern_row(k) for k in order[:300]])
    print('4-row LN windows, distinct, single-map, coverage>=5',count,len(order),sum(coverage[k]==1 for k in order),sum(coverage[k]>=5 for k in order))
    print('windows in single-map patterns',sum(hit[k] for k in order if coverage[k]==1))

def summary(table):
    reference=table[:-1]
    v=table[-1]
    with (ROOT/'data/LN_learning/maps.csv').open(encoding='utf-8-sig') as f:
        source={m['md5']:m for m in csv.DictReader(f)}
    def close(m):
        row=source[m['md5']]
        return abs(float(row['ln_ratio'])-.6448)<.05 and abs(float(row['nps_avg'])-24.55)<3
    similar=[m for m in reference if close(m)]
    def mid(records,key):
        values=[float(r[key]) for r in records if r[key] not in (None,'')]
        return median(values) if values else None
    def balanced(key,field):
        groups=defaultdict(list)
        for m in reference:groups[m[field]].append(m)
        return median(x for g in groups.values() if (x:=mid(g,key)) is not None)
    report=[]
    for m in table:
        n=sum(int(m['four_ln'+str(j)]) for j in range(5))
        m['four_all']=ratio(int(m['four_ln4']),n)
    for key in [*motifs.MOTIFS,'chord_mix','mixed_2','mixed_3','mixed_4','four_all','split200',
                'single_anchor','anchor_both','anchor_same','anchor_cross','lanes4','lanes_ln4',
                'flip_only4','lanes8','lanes_ln8','flip_only8','immediate4','block_ln_swing',
                'block_low','block_high','big_switch','swing_8_0','swing_16_8','swing_32_0','swing_2s']:
        valid=[m for m in reference if m[key] not in (None,'')]
        report.append(dict(metric=key,n=len(valid),positive=sum(float(m[key])>0 for m in valid),
            all_maps=mid(reference,key),**{band:mid([m for m in reference if m['ln_dan_label'].startswith(band)],key)
                for band in ['10th','Gamma','Azimuth','Zenith']},near=mid(similar,key),
            family=balanced(key,'family'),creator=balanced(key,'creator'),v1=v[key],
            above_v1=sum(float(m[key])>float(v[key]) for m in valid)))
    save_csv(OUT/'compare.csv',report)
    print('near',len(similar),'family',len({m['family'] for m in reference}),'creators',len({m['creator'] for m in reference}))

if __name__=='__main__':
    mine()
    from gallery import build
    build()

