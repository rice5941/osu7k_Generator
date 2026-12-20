"""Nautical Star [Crossrhythm]. Hand-written changes to Counterpoint.
24 ticks to the beat. One triplet step = 8, one sixteenth = 6.
"""
from collections import defaultdict
from zipfile import ZipFile, ZIP_DEFLATED
import counterpoint as old
from counterpoint import ROOT, M, B, ms, PIANO, WIDE, SPEED, p

DEST=ROOT/'songs'/'La priere - Nautical Star (Codex) [Crossrhythm].osu'
PACKAGE=ROOT/'Nautical Star 7K - Crossrhythm.osz'

# The second singer answers the first. Hold the voices on the same lanes
# as Trinity at the join. Leave the breaths and the six-note pickup intact.
TRIPLES=[(72*M,74*M+64),(92*M,93*M+72),(94*M,95*M+48),
         (95*M+72,98*M+72),(120*M,123*M),(189*M,191*M+48)]

def inside(t):
    return any(a<=t<b for a,b in TRIPLES)

# Each cell is three attack rows. An uppercase letter turns the cell
# around. A shared key can be a jack or the pickup to a longer shield.
CELLS={
 'a':'1357 246 1357',
 'b':'12567 345 1267',
 'c':'13467 25 3467',
 'd':'13567 246 135',
 'e':'12357 46 2357',
 'f':'1257 346 1256',
 'g':'12467 345 12467',
 'h':'13567 246 13567',
 'j':'1457 246 345',
 'k':'1236 257 1246',
 'l':'1357 246 12367',
 'm':'12457 346 1257',
 'n':'13457 267 1346',
 'o':'1257 346 127',
 's':'13467 257 1346',
 't':'1357 246 1356',
 'u':'1467 235 1467',
 'v':'12367 45 12367',
 'w':'14567 236 14567',
 'x':'1267 345 267',
 'y':'23567 14 23567',
 'z':'1467 25 1367',
}
# On the repeated lyric accents, use a hand shape spanning both hands.
# Last seven accents fall every two triplet steps, not every beat.
PHRASES=[
 (72*M,'aJbC gH'),(120*M,'eJfA dH'),(189*M,'mJgH bE'),
 (92*M,'obJs fKz'),(94*M,'xJsm Dk'),(95*M+72,'s tJnA xKfd gJb'),
]
ENDING=[
 '13467 25 1367 246 13567 24 1367 245 1267 345 12467 35 123567 46',
 '13467 25 3467 246 357 24 13567 246 1357 24 1367 35 12457 36 1357 246 13567 24',
 '23567 14 23567 146 2356 147 23567 14 23567 145 2367 145',
]

# Preserve the 3:4 exchange for four complete beats. The piano is given
# to the right hand, crossing the thumb on the high descending figure.
# Each of the four piano downbeats sustains over the next triplet.
PIANO_LINE=(5,4,6, 4,6,5, 6,4,2, 5,2,4)
PIANO_DURATIONS=((36,28,36,36),(36,28,40,42),(36,28,40,36))
STRAIGHT=[
 '13 2 13 2 13 2 13 2 13 5 13 7 13 7 13 7',
 '23 1 23 1 23 1 23 1 23 5 13 7 13 7 13 7',
 '2 1 2 1 2 1 2 1 2 5 1 7 13 7 13 7',
]
# Later drums are still sixteenths. Move one finger at a time between
# chords; the freed fingers carry the short held accents.
EXIT='1246 357 146 235 147 256 347 125 367 124 356 247'.split()

def compose():
    original=old.compose()
    rows=defaultdict(dict)
    for t,c,d in original:
        if inside(t) or t//M in PIANO or WIDE+24<=t<WIDE+72 or SPEED<=t<SPEED+72:continue
        rows[t][c]=d

    def add(t,c,d):
        rows[t][c]=max(rows[t].get(c,0),d)

    # Two groups of three chordjacks. Both chords leave space for the
    # opposite hand on the following downbeat.
    for j in range(6):
        for c in ('136' if j<3 else '257'):add(WIDE+24+j*8,int(c),0)
    rows[WIDE+72]={1:0,3:0,4:0,6:0}

    # The piano and drum onsets remain separate even at a 2-tick offset.
    for i,b in enumerate(PIANO):
        start=b*M
        for j,c in enumerate(PIANO_LINE):
            add(start+j*8,c,PIANO_DURATIONS[i][j//3] if j%3==0 else (0 if i==0 or j%3==2 else 6))
        for j,keys in enumerate(STRAIGHT[i].split()):
            for k,c in enumerate(keys):
                add(start+j*6,int(c),9 if (j+k+i)%3 or i==2 else 0)
        if i==2:add(start,3,60)
        # Keep both longer vocals on 7 and on 3 undisturbed.
        rows[start+M].pop(7,None)
        if i==0:
            rows[start-6].pop(5,None)
        if i<2:
            rows[start+M+6].pop(5,None)
        else:
            rows[start+M+12].pop(5,None)
            rows[start+M+6].pop(6,None)
            rows[start+M].pop(5,None)

    # Let the 12th-note pulse follow the singer. Explicit ties take
    # priority over both the wide chords and the short repeated attacks.
    ties={}
    for (t,c),d in old.vocals().items():
        if inside(t):
            a=8*round(t/8)
            ties[a,c]=t+d-a
    for (t,c),(d,i) in old.v.voices().items():
        if inside(t):
            snapped=8*round(t/8)
            ties[snapped,c]=t+d-snapped
    for b,k,c,d in [(72,6,6,40),(120,0,2,32),(121,0,7,32),
                    (189,6,6,40),(73,6,3,24),(190,6,3,24)]:
        ties[b*M+8*k,c]=d
    for start,phrase in PHRASES:
        for j,key in enumerate(phrase.replace(' ','')):
            for k,word in enumerate(CELLS[key.lower()].split()):
                t=start+j*B+k*8
                for c in map(int,word):
                    add(t,8-c if key.isupper() else c,0)
    for b,seq in zip(old.CADENCE,ENDING):
        for j,word in enumerate(seq.split()):
            for c in map(int,word):add(b*M+48+8*j,c,0)

    # A few deliberate three-hit jacks ending in either a tap or a hold.
    for b,beat,c in [(72,1,4),(73,1,2),(92,2,4),(94,1,4),(96,1,4),
                     (98,1,4),(120,1,4),(121,1,5),(189,1,4),(190,1,5)]:
        for k in range(3):add(b*M+beat*B+k*8,c,0)
    # At the vocal handoff at 2:10, let the open left hand answer.
    rows[97*M+56]={1:0,7:0}
    rows[97*M+8]={3:0}
    rows[72*M].pop(5,None)
    rows[72*M].pop(6,None)
    rows[95*M+66]={2:0}
    rows[98*M+64]={4:0,6:0}
    rows[119*M+88]={7:0}
    rows[120*M].pop(7,None)
    rows[188*M+92]={1:0}
    rows[189*M].pop(1,None)
    rows[189*M].pop(4,None)
    # Leave space for the long notes from the previous phrase. Separate
    # the drum jacks from the singer's pickup on the next downbeat.
    for b,k,c in [(94,0,6),(94,16,6),(95,40,2),(120,8,6),
                  (120,16,3),(121,16,5),(121,24,6),(121,32,2),(121,40,3),
                  (121,0,6),(121,48,4),(122,0,3),(122,80,7)]:
        rows[b*M+k].pop(c,None)
    rows[95*M+40][3]=0
    for (t,c),d in ties.items():
        for s in range(t-7,t+d+4):
            if s!=t:rows.get(s,{}).pop(c,None)
        rows[t][c]=d
    # Do not repeat entire wide chords across the phrase boundaries.
    # Preserve the designated stacks on the two drum triplets.
    for b,k,keys in [(72,64,'17'),(72,88,'14'),(92,16,'7'),(93,40,'4'),
                     (93,64,'16'),(94,88,'15'),(95,40,'1'),(96,40,'35'),
                     (97,40,'67'),(97,48,'7'),(120,88,'15'),(189,64,'17'),
                     (189,88,'15'),(190,40,'6')]:
        for c in map(int,keys):
            if (b*M+k,c) not in ties:rows[b*M+k].pop(c,None)
    for a,b in TRIPLES:
        for t in range(a,b,8):
            assert rows[t],t
            # Avoid carrying an incidental jack across four rows.
            for c in list(rows[t]):
                if all(c in rows.get(t-j*8,{}) for j in (1,2,3)):
                    assert len(rows[t-8])>=2
                    assert (t-8,c) not in ties
                    del rows[t-8][c]
    for a,b in TRIPLES:
        for t in range(a,b,8):
            for c in list(rows[t]):
                if (t,c) in ties:continue
                if c in rows.get(t+8,{}):continue
                prev=c in rows.get(t-8,{})
                if prev:rows[t][c]=12 if (c+t//8)%4 else 0
                elif (c+t//8)%5 or t//M>=189:
                    rows[t][c]=16 if (c+t//8)%3==1 else 8
    # The short harmonised answers leave the inner finger free on the
    # next pickup. Let these consonants end as taps.
    for a,b in TRIPLES:
        for t in range(a,b,8):
            for c,d in rows[t].items():
                if (t,c) in ties or not d:continue
                if t%B and c in (1,4,7) and (t//8+c)%2==0 and t//M<189:
                    rows[t][c]=0

    # Keep one clear three-tap jack on the first word and make the
    # following shield the contrast. Avoid adding a fourth held voice
    # where the sustained part is already present.
    rows[120*M+40][4]=0
    for a,b in TRIPLES:
        for t in range(a,b,8):
            row=rows[t]
            if len(row)<4:continue
            for c in (4,7,1):
                if (t,c) not in ties and row.get(c,0) and c not in rows.get(t-8,{}):
                    row[c]=0
                    break

    # Long drum roll moves from left to right. Each successive chord
    # uses different fingers, with a release between the two attacks.
    rows[SPEED-6]={5:0,7:0}
    for j,keys in enumerate(EXIT):
        for k,c in enumerate(map(int,keys)):
            add(SPEED+6*j,c,9 if k==j%3 or (j%2==0 and k==2) else (6 if k==1 else 0))
    rows[SPEED+72].pop(2,None)
    # One step of hand clearance before and after the edited phrases.
    out=[]
    next_t=[10**6]*8
    for t in sorted(rows,reverse=True):
        for c,d in rows[t].items():
            cutoff=min(a-t for a,b in p.u.CUTS if a>t)
            length=max(0,min(d,next_t[c]-t-3,cutoff))
            if (t,c) in ties:assert length==d,(ms(t),c,length,d)
            out.append((t,c,length if length>=3 else 0))
            next_t[c]=t
    return sorted(out)

def render(ns):
    raw=old.render(ns).replace(b'Version:Counterpoint',b'Version:Crossrhythm')
    line=next(l for l in raw.splitlines() if l.startswith(b'Bookmarks:'))
    cues={int(x) for x in line.split(b':')[1].split(b',')}
    cues.update(ms(t) for t in [a for a,b in TRIPLES]+[b*M for b in PIANO])
    return raw.replace(line,b'Bookmarks: '+b','.join(str(x).encode() for x in sorted(cues)))

def build():
    DEST.write_bytes(render(compose()))
    with ZipFile(PACKAGE,'w',ZIP_DEFLATED) as z:
        for path in (DEST,DEST.with_name('Nautical Star.mp3')):
            z.write(path,path.name)

if __name__=='__main__':
    build()
