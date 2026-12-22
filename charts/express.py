"""Zi Qiang Hao [Limited Express]. 24 ticks per quarter. Bar 0 starts at 1.250 s."""
from collections import defaultdict
from itertools import combinations
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
AUDIO = ROOT / 'songs' / 'VHplQ2hpYW5n_tze-chiang.ogg'
DEST = AUDIO.with_name('itaojirou - Zi Qiang Hao (Codex) [Limited Express].osu')
PACKAGE = ROOT / 'Zi Qiang Hao 7K - Limited Express.osz'
M, S = 96, 6

def ms(t):
    return round(1250 + t * 312.5 / 24)

def pos(b,i=0):
    return b*M+i*S

# Separate the sustained top line from the kick, hat and short offbeat synth.
# Numbers in these parts are sixteenth-note offsets and durations.
def voices():
    lead = defaultdict(dict)
    def hold(b,i,c,d):
        t = pos(b,i)
        assert c not in lead[t]
        lead[t][c] = d*S

    # The opening whistle rises from Bb to F. The second pass climbs higher.
    for b,c in enumerate((2,4,5,7,5,4,5,7, 2,4,5,6,7,5,7)):
        hold(b,0,c,(15,14,15,15,14,15,14,12,14,13,14,12,13,14,14)[b])
    for b,c in enumerate((6,2,1,3,2,6,1,4)):
        hold(b,0,c,6 if b%2==0 else 4)
        hold(b,10,(4,5,6,2,3,2,4,2)[b],4)
    for b,c in [(7,1),(11,2),(13,1),(14,3)]:
        hold(b,8,c,7)
    for b in (15,79):
        for i,c,d in [(0,2,3),(4,5,4),(8,3,3),(12,6,3)]:hold(b,i,c,d)

    # Four-bar riff. Narrow repeated brass stabs expand on the bass answers.
    riff = (
        ((0,2,4),(4,5,3),(8,4,2),(10,6,2),(12,3,3)),
        ((0,1,6),(6,4,4),(10,3,3),(14,6,2)),
        ((0,2,4),(4,5,3),(8,4,4),(12,6,3)),
        ((0,3,5),(6,5,2),(8,2,3),(12,4,3)),
    )
    for start in (16,64):
        for j in range(16 if start==16 else 14):
            flip = (j//4 in (1,2)) ^ (start==64)
            for i,c,d in riff[j%4]:
                if j in (7,15) and i>=8:continue
                hold(start+j,i,8-c if flip else c,d)
        for j,c,d in [(0,7,7),(4,1,6),(8,1,8),(12,7,7)]:
            hold(start+j,0,8-c if start==64 else c,d)
        hold(start+7,8,2 if start==16 else 6,6)
    for b,i,c,d in [(31,8,6,7),(65,8,1,7),(67,0,7,6),(69,8,6,5),
                    (71,4,2,7),(73,8,2,7),(75,0,1,7),(77,8,7,8),
                    (78,0,1,7),(78,8,6,6)]:
        hold(b,i,c,d)

    # Whistle phrases, read left to right by pitch. The closing key change
    # answers with a new contour and another, independently released line.
    tunes = (
        ('24','545','756','4','24','54','242','1',
         '24','565','456','4','24','56','76',''),
        ('35','565','456','5','35','32','353','1',
         '35','565','756','5','35','56','76',''),
    )
    for start,tune in zip((32,80),tunes):
        for j,phrase in enumerate(tune):
            offsets = {0:(),1:(0,),2:(0,8),3:(0,8,12)}[len(phrase)]
            if phrase in ('242','353'):offsets=(0,4,8)
            for k,(i,key) in enumerate(zip(offsets,phrase)):
                end = offsets[k+1] if k+1<len(offsets) else 16
                hold(start+j,i,int(key),end-i-(2 if end==16 and j in (3,7,11,14) else 1))
    for b,i,c,d in [
        (32,0,7,5),(35,8,1,7),(37,0,2,5),(39,4,6,10),
        (40,0,7,6),(41,8,2,6),(43,4,7,8),(45,0,1,6),(46,8,3,7),
        (80,0,1,7),(80,8,7,5),(81,0,2,10),(82,8,1,6),
        (83,0,2,9),(84,0,6,6),(85,0,7,9),(86,8,6,7),(87,0,6,13),
        (88,0,1,11),(89,0,2,7),(90,4,3,8),(91,0,2,12),
        (92,0,7,6),(93,0,1,10),(94,0,3,6),(94,8,1,7)]:
        hold(b,i,c,d)

    # Cut-up voice samples. The second round shares the phrasing but swaps hands.
    calls = (
        ((0,1,3),(4,4,3),(8,6,3),(12,3,3)),
        ((0,5,3),(4,3,2),(8,6,3),(12,2,3)),
        ((0,4,3),(4,2,2),(6,5,3),(10,3,3),(14,6,2)),
        ((0,2,3),(4,5,3),(8,3,3),(12,6,4)),
        ((0,3,3),(4,6,3),(8,4,3),(12,2,3)),
        ((0,6,3),(4,3,3),(8,5,3),(12,2,4)),
    )
    for j,part in enumerate(calls):
        for i,c,d in part:
            hold(48+j,i,c,d)
            hold(56+j,i,8-c,d)
    for b,i,c,d in [
        (54,0,1,7),(54,4,4,5),(54,8,6,7),(54,12,3,4),
        (55,0,7,6),(55,4,5,4),(55,8,2,6),(55,10,4,6),
        (62,0,2,4),(62,4,5,3),(62,8,3,4),(62,12,6,18),
        (63,0,1,12),(96,0,2,24),(96,0,4,15),(96,0,6,20)]:
        hold(b,i,c,d)
    return lead


# Chord widths on the four subdivisions of each beat. Syncopated kick in the
# introduction, then regular four-on-the-floor. Leave room around both shouts.
BEATS = dict(zip('abcdefghijklmnopqr',
    '2010 2020 3020 3010 2121 2111 3121 3131 4121 4131 3221 2222 3122 2122 4231 3231 4111 1111'.split()))
BARS = {
    8:'cbee cbge cece cgen dggh hgei hklg',
    16:'igeh gegm ggef hege ighg egke hgge gelf',
    24:'jghg hgem gehl hggh ihkg gheh iheg kggm',
    32:'iegg gfge hgek gehf igeg eggh gkge igeh',
    40:'jghm gheg ihge hglm iehg grhi jhgk kglh',
    48:'cbcb ggcd chgc cecg cgbg cgge cbcb cbfe',
    56:'icgc hghf ghgc kgch ighg jghk okgm klml',
    64:'jhgm ghjk ihge hglh ighj hgkg jhhg iehk',
    72:'jmhg ghjm jhkg hioj ihhm mljk kehl',
    80:'jghm ihgk ihjh jgml ihgh ghji jmhg imhg',
    88:'ojhm hijk jmhl ihjm jhkg hgjo jmhl okml',
}
# Echo shapes over the gaps between lead attacks. Single digits are lanes.
FIGURES = [
    (7,12,'3 4 5 6'), (8,9,'12 56 23 67'), (10,9,'67 12 56 23 67'),
    (11,9,'45 23 56 12 57'), (12,9,'1 2 3 4 5 6'),
    (13,9,'67 12 56 23 67 13'), (14,9,'12 56 23 67 13 46'),
    (16,9,'67 12 56 23 67'), (17,1,'4 5 6 7 35'),
    (18,9,'17 26 35 4 35'), (19,9,'12 57 23 46 12'),
    (20,5,'13 24 35 46'), (21,9,'6 5 4 3 2'),
    (22,9,'67 12 56 23 67 12'), (23,9,'13 24 35 46 57 46 35'),
    (24,9,'12 57 23 46 12'), (25,5,'67 12 56 23'),
    (26,9,'1 2 3 4 5 6'), (27,9,'57 26 15 24 36'),
    (28,5,'46 35 24 13'), (29,9,'67 23 57 12 46'),
    (30,9,'13 24 35 46 57'), (31,9,'12 57 23 46 12 57 23'),
    (32,9,'67 12 56 23 67'), (33,1,'1 2 3 4'),
    (34,1,'12 56 23 46 12'), (35,9,'5 6 7 3 2 1'),
    (36,9,'17 26 35 2 17'), (37,9,'67 12 56 23 67'),
    (38,9,'46 35 14 37'), (39,1,'24 35 46 57'),
    (40,9,'57 12 67 23 57 12'), (41,1,'1 2 3 4'),
    (42,1,'17 26 35 26 17'), (43,9,'12 56 23 57 12'),
    (44,9,'5 6 7 3 2 1'), (45,1,'23 67 12 46 23'),
    (46,1,'12 56 23 46 13 56'), (47,0,'1357 24 36 15 27 34 56 12'),
    (49,2,'26 5 13 6 24 7 13 5'), (51,9,'12 57 23 46'),
    (52,8,'146 25 37 16 24 57'), (55,9,'6 5 3 1'),
    (57,2,'15 3 67 2 46 1 57 3'), (59,9,'67 12 56 23 67'),
    (60,8,'247 36 15 27 46 13'), (61,9,'13 24 35 46 57 46 35'),
    (62,1,'67 13 56 23 67'), (63,1,'23 57 24 57 34 27 35'),
    (77,9,'12 56 23 46 13 57 24'), (78,1,'23 14 25 36 47 36 25'),
    (78,9,'1 2 3 4 5 6 7'),
    (80,9,'12 46 23 47 12'), (81,1,'6 7 4 3 1'),
    (82,1,'17 26 35 26 17'), (83,9,'13 46 12 67 23 46'),
    (84,9,'1 2 3 4 6 7'), (85,1,'14 25 36 25 14'),
    (86,9,'12 57 24 17 25 47'), (87,1,'24 35 47 35 24'),
    (88,9,'67 12 46 23 67 12'), (89,9,'13 57 24 67 13'),
    (90,1,'12 56 23 46 12'), (91,9,'14 36 17 46 13'),
    (92,9,'12 46 23 67 12 46'), (93,1,'23 46 27 34 26'),
    (94,1,'12 56 23 46 12 56'), (94,9,'57 23 46 12 57 24'),
]

def plan():
    lead = voices()
    widths, shapes = {}, {}
    def pattern(b, word):
        assert len(word)==16
        for i,n in enumerate(word):
            if int(n):widths[pos(b,i)] = int(n)
    for b in range(8):
        pattern(b,('4010203000202000','3020203000302000')[b%2])
    for a,seq in BARS.items():
        for b,word in enumerate(seq.split(),a):
            pattern(b,''.join(BEATS[k] for k in word))
    pattern(15,'4000300030003000')
    pattern(79,'5011312131114121')
    pattern(96,'5000000000000000')

    def phrase(b,i,word,step=S):
        for j,keys in enumerate(word.split()):
            t=pos(b,i)+j*step
            shapes[t]=set(map(int,keys))
            widths[t]=len(keys)
    for b,i,line in FIGURES:
        phrase(b,i,line)
        if 16<=b<=28:
            phrase(b+48,i,line.translate(str.maketrans('1234567','7654321')))
    # Tiny time offsets trace the scratch before each drop, then short
    # cross-hand rolls catch the sampled replies.
    for b,i,line in [
        (15,8,'37 6 5 4 2'), (15,12,'16 2 3 4 5'),
        (48,12,'37 6 5 2'), (50,10,'13 4 5 7'), (53,12,'27 6 4 3'),
        (56,12,'15 2 3 6'), (58,10,'57 4 3 1'), (61,4,'15 2 3 6'),
        (79,8,'137 6 5 4 2'), (79,12,'26 1 3 5 7')]:
        phrase(b,i,line,3)
    # Snare rushes accelerate into the cut and the last crash.
    for b,i,line in [
        (47,12,'17 2 3 4 5 6 7 1'), (63,12,'23 4 5 7 1 2 3 4'),
        (95,0,'1357 24 157 36 125 47 236 15'),
        (95,8,'1357 2 4 6 17 3 5 2 46 1 3 5 27 4 6 1')]:
        phrase(b,i,line,6 if i==0 else 3)
    for t,part in lead.items():
        widths[t]=max(len(part),widths.get(t,0))
    return lead,widths,shapes


def assign(lead,widths,shapes):
    # Reserve every melody note and a small re-grip gap before each one.
    next_lead=[100000]*8
    future={}
    for t in sorted(widths,reverse=True):
        future[t]=next_lead.copy()
        for c in lead.get(t,{}):next_lead[c]=t
    rows={}
    free=[-1000]*8
    count=[0]*8
    def chain(t,c):
        for n in range(1,7):
            if c not in rows.get(t-12*n,()):return n-1
        return 6
    for t in sorted(widths):
        req=set(lead.get(t,{}))
        assert all(free[c]<=t for c in req),(t,req,free)
        possible=[]
        for c in range(1,8):
            if c in req or free[c]>t or future[t][c]-t<12:continue
            incoming=0
            while c in lead.get(t+12*(incoming+1),{}):incoming+=1
            if chain(t,c)+incoming<5:possible.append(c)
        size=max(0,min(len(possible),widths[t]-len(req)))
        prior=rows.get(t-6,set())
        earlier=rows.get(t-12,set())
        target=shapes.get(t)
        def cost(extra):
            row=set(extra)|req
            score=sum(.06*count[c]+(0,0.12,0,0.3,0.65,0.3,0,0.12)[c] for c in extra)
            score+=sum((0,.8,2.0,5,13,40,70)[chain(t,c)] for c in extra)
            score+=2.6*(row==earlier)
            if target:
                score+=13*len(target-row)
            if len(row)>=3:
                score+=1.5*(6-max(row)+min(row))
                score+=2*({1,4,7}<=row)
            if len(row)==2 and len(prior)==2:
                left=lambda g:max(g)<=3
                right=lambda g:min(g)>=5
                score-=2.2*((left(prior) and right(row)) or (right(prior) and left(row)))
            if t%24==0 and len(row)>=2:score-=.65*(max(row)-min(row))
            score+=sum(((t//3+3)*c%13)*.032 for c in row)
            return score
        best=min(combinations(possible,size),key=cost)
        row=rows[t]=req|set(best)
        for c in row:
            count[c]+=1
            free[c]=t+max(12,lead.get(t,{}).get(c,0)+4)
    return rows


def compose():
    lead,widths,shapes=plan()
    rows=assign(lead,widths,shapes)
    nxt=[100000]*8
    notes=[]
    for t,row in sorted(rows.items(),reverse=True):
        b=t//M
        rate=(60 if b<8 else 47 if b<16 else 50 if b<32 else 56 if b<48
              else 42 if b<56 else 50 if b<64 else 57 if b<80 else 61)
        rate+=12 if t%24==0 else 3 if t%12==0 else -11
        if t in shapes:rate-=13
        if b in (15,79,95,96):rate=0
        for c in sorted(row):
            d=lead.get(t,{}).get(c)
            if d is None:
                gap=nxt[c]-t
                pick=(t//3*31+c*43+b*13+(t//24)*17)%100
                duration=(6,9,12,9,6,18,12,15)[(t//6+c*3+b)%8]
                if b in (14,31,47,63,78) and t%M>=60:duration=6
                d=min(gap-4,duration) if pick<rate and gap>=12 else 0
            notes.append((t,c,d))
            nxt[c]=t
    return sorted(notes)


CUES = {0:14,4:14,8:16,12:17,15:14,16:19,24:19,31:20,32:19,40:19,47:20,
        48:14,52:14,54:14,56:16,60:17,62:18,64:19,72:19,78:19,79:16,
        80:19,88:20,94:20,95:19,96:16}

def render(notes):
    marks=','.join(str(ms(pos(b))) for b in CUES)
    raw=f"""osu file format v14

[General]
AudioFilename: {AUDIO.name}
AudioLeadIn: 0
PreviewTime: {ms(pos(32))}
Countdown: 0
SampleSet: Soft
Mode: 3
WidescreenStoryboard: 0

[Editor]
Bookmarks: {marks}
DistanceSpacing: 1
BeatDivisor: 4
GridSize: 4
TimelineZoom: 1.5

[Metadata]
Title:Zi Qiang Hao
TitleUnicode:Zi Qiang Hao
Artist:itaojirou
ArtistUnicode:itaojirou
Creator:Codex
Version:Limited Express
Source:
Tags:7K LN tze-chiang
BeatmapID:0
BeatmapSetID:-1

[Difficulty]
HPDrainRate:7
CircleSize:7
OverallDifficulty:2.5
ApproachRate:5
SliderMultiplier:1.4
SliderTickRate:1

[Events]

[TimingPoints]
"""
    for b,volume in CUES.items():
        kiai=int(16<=b<48 or 64<=b<96)
        raw+=f'{ms(pos(b))},{-100 if b else 312.5},4,2,0,{volume},{int(b==0)},{kiai}\n'
    raw+='\n[HitObjects]\n'
    for t,c,d in notes:
        tail=f'{ms(t+d)}:' if d else ''
        raw+=f'{(2*c-1)*512//14},192,{ms(t)},{128 if d else 1},0,{tail}0:0:0:0:\n'
    return raw.replace('\n','\r\n').encode('utf8')


def build():
    DEST.write_bytes(render(compose()))
    with ZipFile(PACKAGE,'w',ZIP_DEFLATED) as z:
        for path in (DEST,AUDIO):z.write(path,path.name)


if __name__=='__main__':
    build()
