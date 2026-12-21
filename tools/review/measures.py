"""NakuruTool scores for individual measures and forward eight-measure windows."""
from bisect import bisect_left, bisect_right
from math import floor, inf, isfinite

from ln_analyze import AnalyzeError, dan_label, parse_header

MAX_ROWS = 4096


def _ms(t):
    return floor(t + .5)


def bars(tempo, notes):
    """Return half-open measure boundaries. A new red point starts a measure."""
    if not notes:
        return []
    reds = {}
    for anchor, beat, meter in tempo:
        length = beat * meter
        if not isfinite(anchor) or abs(anchor)>86400000 or not 1<=length<=86400000:
            raise ValueError("小節長または開始時刻が不正です")
        reds[anchor] = length
    points = sorted(reds.items())
    first = _ms(notes[0][0])
    last = max(max(_ms(head)+1, _ms(tail or head)) for head,tail,_ in notes)
    origin,length = points[0]
    before = max(0, floor((origin-first)/length))
    if _ms(origin-before*length)>first:
        before += 1
    rows = []
    for i,(base,length) in enumerate(points):
        limit = points[i+1][0] if i+1<len(points) else inf
        index = 0 if i else -before
        start = _ms(base + index*length)
        while start < limit:
            index += 1
            # Derive each boundary from its anchor to avoid cumulative rounding.
            edge = min(base+index*length,limit)
            end = _ms(edge)
            if end>start:
                if len(rows)>=MAX_ROWS:
                    raise ValueError("小節数が上限を超えました")
                rows.append((start,end))
                if end>=last:
                    return rows
            if edge==limit:
                break
            start=end
    return rows


def _estimate(engine, raw, od):
    try:
        result = engine.analyze(raw,od)
    except AnalyzeError:
        return None,None,None
    prism = result['prism']
    dan = (result['dan'].get('ln') or {}).get('raw_dan')
    return prism.get('ln'),prism.get('overall'),dan


def measure_scores(engine, raw, detail):
    od,_,_ = parse_header(raw)
    _,_,full = _estimate(engine,raw,od)
    notes = [(_ms(t),_ms(e) if e is not None else None,c) for t,e,c in detail['notes']]
    spans = bars(detail['tempo'],notes)
    times = [n[0] for n in notes]
    cuts = [bisect_left(times,a) for a,_ in spans] + [len(notes)]
    header = ('osu file format v14\n[General]\nMode: 3\n[Difficulty]\n'
              f'CircleSize:7\nOverallDifficulty:{od}\n[TimingPoints]\n')
    tempo = detail['tempo']
    anchors = [_ms(t) for t,_,_ in tempo]

    def score(i,count):
        # True attack times determine strain. Count held-over lanes separately
        # instead of manufacturing a chord at the start of every window.
        begin,end = spans[i][0],spans[i+count-1][1]
        if cuts[i]==cuts[i+count]:
            return None,None,None
        lines = [header]
        left=max(0,bisect_right(anchors,begin)-1)
        for t,beat,meter in tempo[left:bisect_left(anchors,end)] or tempo[:1]:
            lines.append(f'{max(0,t-begin)},{beat},{meter},2,0,100,1,0\n')
        lines.append('[HitObjects]\n')
        for t,e,c in notes[cuts[i]:cuts[i+count]]:
            tail = f'{min(e,end)-begin}:' if e is not None else ''
            lines.append(f'{(2*c+1)*512//14},192,{t-begin},{128 if tail else 1},0,{tail}0:0:0:0:\n')
        return _estimate(engine,''.join(lines).encode(),od)

    rows,held = [],{}
    for i,(a,b) in enumerate(spans):
        group = notes[cuts[i]:cuts[i+1]]
        carry = sum(end>a for end in held.values())
        for _,end,lane in group:
            if end is not None:
                held[lane]=end
        ln,total,_ = score(i,1)
        dan = score(i,8)[2] if i+8<=len(spans) else None
        rows.append(dict(start=a,end=b,notes=len(group),holds=sum(e is not None for _,e,_ in group),
                         carry=carry,ln=ln,overall=total,dan=dan))
    return dict(full=full,label=dan_label(full) if full is not None else '',bars=rows)
