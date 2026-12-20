from study import CACHE, OUT, ROOT, V1, median, defaultdict, save_csv, csv, gzip, json
def load(m):
    with gzip.open(CACHE/(m['md5']+'.json.gz'),'rt') as f:return json.load(f)
def rows():
    with (OUT/'maps.csv').open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))

def tails(m,ns):
    a=defaultdict(list)
    for s,e,c in ns:a[s].append((c+1,e))
    seq=list(a)
    for k in range(len(seq)-3):
        ts=seq[k:k+4]
        gaps=[b-a for a,b in zip(ts,ts[1:])]
        if min(gaps)<20 or max(gaps)-min(gaps)>3:continue
        shape=[''.join(map(str,sorted(c for c,e in a[t]))) for t in ts]
        label=' '.join(shape)
        if label not in ('2 3 4 5','6 5 4 3','17 26 35 4','4 35 26 17','14 25 36 47','47 36 25 14'):continue
        ends=[e for t in ts for c,e in a[t]]
        if not all(ends):continue
        d=median(gaps)
        lengths=[round((e-t)/d,1) for t in ts for c,e in a[t]]
        if max(ends)-min(ends)<=2:kind='together'
        elif all(e<=ts[j+1]+2 for j,t in enumerate(ts[:-1]) for c,e in a[t]):kind='separate'
        elif all(e>ts[j+1]+2 for j,t in enumerate(ts[:-1]) for c,e in a[t]) and max(lengths)-min(lengths)<=0.101:kind='legato'
        else:kind='other'
        yield dict(shape=label,tail=kind,md5=m['md5'],ms=ts[0],step=d,lengths=' '.join(map(str,lengths)),release_ms=' '.join(str(int(e-ts[0])) for e in ends),title=m['title'],version=m['version'],dan=m['ln_dan_label'])

from bisect import bisect_left
from collections import Counter
labels={
 'mixed4':['4個押しの中の短押し','4列のうちどれを短く切り、どれを次の音まで残すか。'],
 'staircase_share':['重なる LN 階段','各行の新規 LN が1本。列が同じ向きに1〜2列ずつ進み、3音が重なりながら順に離れる。短押しの同居も可。'],
 'exchange_under_hold_share':['保持したまま押し替え','1本以上を残し、別列の LN 終端と新しい LN 始端が揃う。'],
 'converge2_share':['ずらして押し、一斉に離す','2段以上から同時の終端へ。点線は最初の始端。'],
 'converge3_share':['3段から一斉に離す','3段以上で押して同じ位置で離す。'],
 'staged_release2_share':['同時に押し、分けて離す','同じ時刻に始まる2本以上の LN。離す時刻が2段以上に分かれる。'],
 'staged_release3_share':['3段に分けて離す','同時に押した3本以上を3段以上に分けて離す。'],
 'anchor_alternation_share':['保持中の交互打ち','1列を押し続けながら他列が A B A B。点線は交互の始まり。'],
 'cross_handoff_share':['左右の受け渡し','片側での保持が終わり、逆側で LN が始まる。中央列は受け渡しの対象外。'],
 'chord_alternation_share':['和音の交互打ち','重複しない2つの列の組が A B A B と続く。各行に LN を含む。'],
 'complement_swap_share':['2打で7列を使う','LN を含む和音を2つ続けて7列を1度ずつ使う。'],
 'both':['長い LN と両側の動き','中央以外の400ms以上の LN の間に両側で各2回以上、別列を打鍵。'],
 'switch':['LN 率の急な変化','隣接する16打鍵行の区間で LN 率が55ポイント以上変化。点線は後半の始まり。'],
 'revoice4':['同じ運指で LN だけを変える','直前4行の列と相対時刻を繰り返し、LN の担当列を1か所以上変更。点線は最初の4行の頭。']
}
def clip(ns,times,t):
    # Include long notes already held at the beginning.
    left=t-360;right=t+1120
    return [int(t),[[int(s-t),int((e or s)-s),c] for s,e,c in ns[:bisect_left(times,right)] if (e or s)>=left]]

def build():
    details=[];cards=[]; examples={}
    for i,m in enumerate(rows()):
        ns,ex=load(m)
        times=[n[0] for n in ns]
        if m['md5']!=V1:
            for d in tails(m,ns):
                details.append(d)
                if d['shape']=='2 3 4 5' and d['ms'] in (88763,126817,189732,168144):
                    examples[d['tail']]=[i,clip(ns,times,d['ms'])]
        picks={}
        for key in labels:
            found=ex.get(key,[])
            if found:
                p=sorted(set(found))
                picks[key]=[len(found),[clip(ns,times,t) for t in sorted({p[len(p)//3],p[2*len(p)//3]})]]
        cards.append([m['title'],m['version'],m['creator'],m['ln_dan_label'],picks,m['md5']])
    assert len(examples)==4 and all(m[4] for m in cards)
    save_csv(OUT/'tails.csv',details)
    data=json.dumps([cards,labels,examples],ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
    html=(ROOT/'tools/gallery.html').read_text(encoding='utf8')
    (CACHE/'index.html').write_text(html.replace('/*DATA*/',data),encoding='utf8')
    print('gallery',len(cards),sum(len(a[1]) for m in cards for a in m[4].values()),len(details))
if __name__=='__main__':build()

