"""Nautical Star [Relay]. Put triplets under the replies, keep the sung pickup straight."""
from zipfile import ZipFile, ZIP_DEFLATED
from collections import defaultdict
import crossrhythm as v7
from crossrhythm import M, B, ms, ROOT, old as v6, WIDE, SPEED, PIANO

DEST=ROOT/'songs'/'La priere - Nautical Star (Codex) [Relay].osu'
PACKAGE=ROOT/'Nautical Star 7K - Relay.osz'
CHORDS='136 146 245 257 357 346'.split()
DRUM=98*M+48
# Keys before the slash, held keys after it. Accent every second row in
# each reply. Repeated fingers move independently of the sung note.
REPLIES={
 73*M+48:  '13467/136 25/5 167/7 246/24 13567/136 24/2 '
           '1367/37 245/45 1267/126 345/3 12467/167 35 123567/2356',
 DRUM:     '2457/257 36/3 146/14 136/6 34/3 14/14',
 121*M+48: '13467/137 25/25 3467/37 246/26 3457/345 26/2 '
           '1567/15 246/246 1357/135 24/24 1367/167 35/3 12457/157',
 190*M+48: '23567/2357 46/4 2567/256 14/14 23567/2356 147/14 '
           '23567/2367 14/14 23567/2367 145/145 2367/236 145/145 2357/2357',
}
TIES={
 73*M+48: {3:24}, DRUM:{2:42,5:36,7:48}, 121*M+48:{1:36}, 190*M+48:{3:24},
}
# Restore the lead-ins and the second verse from Counterpoint, including
# its original vocal onsets, the last sixteenth pickups and the next kick.
RESTORE=[(71*M+72,75*M),(92*M,99*M),(119*M+72,123*M),(188*M+72,191*M+48)]
REFRAINS=[(56*M,75*M),(108*M,123*M),(173*M,192*M)]
def inside(t,windows):
    return any(a<=t<b for a,b in windows)

def score():
    rows=defaultdict(dict)
    for version,restore in [(v7,False),(v6,True)]:
        for t,c,d in version.compose():
            if inside(t,RESTORE)==restore:rows[t][c]=d

    for j,word in enumerate(CHORDS):
        rows[WIDE+B+j*8]=dict.fromkeys(map(int,word),0)
    rows[WIDE+72]=dict.fromkeys((1,2,5,7),0)
    for a,seq in REPLIES.items():
        for j,cell in enumerate(seq.split()):
            word,_,held=cell.partition('/')
            t=a+8*j
            rows[t]={int(k): (12 if (j+int(k))%3==0 else 8) if k in held else 0 for k in word}
        rows[a].update(TIES[a])
    for t in range(DRUM+1,DRUM+48):
        if (t-DRUM)%8:rows.pop(t,None)
    return rows

def compose():
    rows=score()
    arrange(rows)
    notes=[]
    tail=[10**6]*8
    for t in sorted(rows,reverse=True):
        for c,d in rows[t].items():
            gap=tail[c]-t
            assert gap>=8,(ms(t),c,gap)
            if gap==8:d=0
            d=min(d,gap-3)
            notes.append((t,c,d))
            tail[c]=t
    return sorted(notes)

def render(ns):
    raw=v6.render(ns).replace(b'Version:Counterpoint',b'Version:Relay')
    line=next(l for l in raw.splitlines() if l.startswith(b'Bookmarks:'))
    cues={int(x) for x in line.split(b':')[1].split(b',')}
    cues.update(ms(t) for t in [*REPLIES, WIDE+B, 60*M, 112*M,177*M,*[b*M for b in PIANO]])
    return raw.replace(line,b'Bookmarks: '+b','.join(str(x).encode() for x in sorted(cues)))

def build():
    DEST.write_bytes(render(compose()))
    with ZipFile(PACKAGE,'w',ZIP_DEFLATED) as z:
        for path in (DEST,DEST.with_name('Nautical Star.mp3')):z.write(path,path.name)

def arrange(rows):
    # (bar, offset in 16ths, source column, destination). A zero means
    # tie the preceding attack across this pulse. The piano has its own
    # upper voice, so only the straight accompaniment changes here.
    for bar,changes in HANDOFFS.items():
        for pair in changes.split():
            slot,src,dst=pair.split('/')
            t=bar*M+6*int(slot)
            c,k=int(src),int(dst)
            d=rows[t].pop(c)
            if k:
                assert k not in rows[t]
                rows[t][k]=d
            else:
                assert c in rows[t-12]
                rows[t-12][c]=18 if t%B else 21

    # Move the pulse into the thumb or an inner finger for a whole
    # response. Move the offbeats and releases with it.
    for bar,start,span,lane in (
        (59,24,120,2), (60,72,72,4), (63,72,120,2), (65,24,72,3),
        (111,24,72,4), (176,24,120,2), (178,0,48,4),
        (180,24,96,4), (181,24,120,3),
    ):
        a=bar*M+start
        for t in range(a,a+span):
            if t in rows:
                swap={1:lane,lane:1}
                rows[t]={swap.get(c,c):d for c,d in rows[t].items()}

    # Answer the lead with the available fingers, especially at drum
    # accents and the last straight notes before the piano.
    for bar,slot,c,d in (
        (56,60,5,12),(57,12,6,9),(59,12,4,15),(59,60,6,12),
        (60,84,6,9),(63,12,7,9),(63,60,1,9),(64,54,4,9),
        (65,12,5,9),(68,54,1,12),(69,78,3,9),
        (109,12,6,9),(111,18,1,12),(115,12,3,9),(115,60,2,12),
        (119,0,3,9),(176,60,7,9),(178,36,4,9),(180,12,7,9),
        (182,12,5,9),(184,0,6,18),
    ):
        rows[bar*M+slot][c]=d

    # Where an outer finger would keep joining the thumb and the other
    # outside key, alternate an early release with a ringing chord.
    for bar,slot,c in (
        (61,36,4),(61,84,1),(62,0,7),(63,24,4),(72,30,4),
        (113,48,1),(114,0,7),(115,48,4),(117,36,1),(120,24,7),
        (174,0,4),(176,60,7),(177,78,4),(178,36,4),(178,84,7),
        (181,12,4),(182,30,1),(187,24,1),(189,36,1),
    ):
        rows[bar*M+slot][c]=0
    for bar,slot,c in ((113,48,5),(176,60,2),(178,36,3),(189,36,2)):
        rows[bar*M+slot][c]=9

HANDOFFS={
    57: '2/7/0 10/5/4',
    58: '2/3/0 4/5/0 3/4/0 6/1/0 15/2/3 14/1/0',
    59: '10/1/2',
    60: '2/1/0',
    61: '6/2/5 10/1/0 14/6/0',
    62: '2/1/0 6/3/0 10/7/0',
    63: '2/5/0 10/1/2 4/1/0',
    64: '4/1/0 10/1/0',
    65: '2/1/3 10/1/0',
    66: '0/1/6 12/3/4 6/3/0 12/1/3 4/1/0',
    67: '6/7/0 10/4/0',
    69: '14/6/0',
    70: '14/7/0',
    71: '6/7/0 14/1/0',
    72: '6/1/0',
    73: '2/1/0',
    108: '0/4/0 3/2/0',
    109: '6/1/3 14/5/0 10/1/0',
    110: '2/1/0 2/3/0 6/5/0 10/1/0',
    111: '2/1/4 8/7/6 6/1/0 14/3/0',
    112: '2/7/0 3/1/0 10/7/0',
    113: '6/7/5 10/6/0 14/1/0',
    114: '2/6/0 6/1/0 6/3/0 10/7/0',
    115: '2/6/0 6/7/0',
    116: '10/3/0',
    117: '10/1/0 14/3/0',
    118: '12/3/4 6/3/0',
    119: '10/1/0',
    120: '2/1/0 10/7/0',
    121: '2/7/0 6/1/0',
    173: '2/7/0',
    174: '2/7/0 14/5/0',
    175: '0/1/0 2/3/0 6/5/0 10/1/0 14/1/0',
    176: '10/7/4 2/7/0 6/1/0 10/6/0',
    177: '0/1/6 10/1/0 14/1/0',
    178: '6/1/3 6/2/0 14/6/0',
    179: '6/3/0 10/7/0',
    180: '2/7/4 10/1/4 2/1/0 10/5/2',
    181: '10/1/0',
    182: '2/1/3 10/1/0 10/5/0',
    184: '4/7/5 10/7/0 14/4/0 13/5/0',
    185: '6/6/0 14/2/0',
    186: '10/6/0',
    187: '10/3/0 14/7/0',
    188: '2/3/0',
}

if __name__=='__main__':build()

