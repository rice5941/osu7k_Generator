"""Nautical Star [Polaris] v4. 24 ticks per quarter note, 0-based bars."""
from collections import defaultdict
from zipfile import ZipFile, ZIP_DEFLATED
import undertow as u
from undertow import B, M, ms, ROOT

DEST = ROOT/'songs'/'La priere - Nautical Star (Codex) [Polaris].osu'
PACKAGE = ROOT/'Nautical Star 7K - Polaris.osz'
START = 139*M+B
STOP = 155*M+2*B
SIX = u.SIX - {139*4+2}
THREE = (u.THREE | set(range(START//B,STOP//B))) - SIX

def grid(beat):
    return 6 if beat in SIX else 3 if beat in THREE else 4

# Vocal entries in sixteenth notes, relative to the bar. Leave air at
# breaths. Stagger sustained vowels where backing singers enter separately.
def voice():
    lead = {}
    def sing(bar, step, lane, length):
        t=bar*M+6*step
        assert grid(t//B)==4 or t%8==0
        lead[t,lane]=length*6//4*4 if grid(t//B)==6 else length*6
    for event in [
        (17,0,2,12),(19,0,5,10),(21,6,4,9),
        (24,10,6,13),(26,10,2,10),(28,0,7,8),(29,10,2,7),
        (31,8,6,13),(32,4,3,10),(34,4,3,10),(36,0,5,11),
        (38,2,7,9),(40,6,2,8),(42,12,5,21),
        (85,10,2,8),(87,10,6,8),(89,8,3,9),(91,8,7,9),
        (93,8,1,8),(95,8,5,8),(97,4,2,9)
    ]:
        sing(*event)
    for a in (47,51,99,103,76,124,193,197):
        if a in (47,51,99,103):
            sing(a,12,7,25)
        else:
            sing(a,0,7,23)
    for a in (55,107,172):
        # "Ki-ko-e-ru" / "Ka-na-de-ru": carry the vowel into the next beat.
        for offset,step,c,d in [
            (0,4,6,4),(0,8,3,4),(0,12,5,5),
            (1,0,6,8),(1,8,7,5),(1,14,2,7),
            (2,4,4,5),(2,8,6,4),(2,12,7,14),
            (4,2,3,5),(4,8,5,6),(5,2,6,5),(5,8,2,5),
            (6,0,3,5),(6,8,4,16),
            (8,4,2,5),(8,8,3,5),(8,12,5,5),
            (9,0,7,8),(9,8,6,5),(9,12,5,5),
            (10,4,4,5),(10,8,6,4),(10,12,7,14)
        ]:
            sing(a+offset,step,c,d)
        if a==107:
            for event in [(119,0,2,8),(119,12,6,6),(120,6,3,9),(121,8,1,6)]:
                sing(*event)
        else:
            for off,step,c,d in [(12,0,1,12),(12,8,6,9),(13,0,7,12),
                                 (14,4,3,8),(15,0,5,6),(16,0,2,8),
                                 (16,8,6,7),(17,0,3,8),(18,0,7,7)]:
                sing(a+off,step,c,d)
    # Harmony in the last refrain. Move the anchor from outside to inside.
    for event in [(173,4,1,9),(175,0,2,9),(177,10,7,9),(178,12,1,9),
                  (181,6,2,9),(183,0,3,10),(186,6,1,8),(188,4,7,9),(190,0,1,9)]:
        sing(*event)
    for bar,step,c,n in [(140,9,6,4),(141,7,2,5),(142,9,7,5),
                          (143,7,1,5),(144,9,6,5),(146,3,3,9),
                          (147,3,6,8),(148,9,2,4),(149,7,1,5),
                          (150,6,7,5),(151,6,2,6),(152,6,6,5),
                          (153,8,7,22),(154,0,1,16),(154,6,4,12)]:
        lead[bar*M+8*step,c]=n*8
    return lead

# One cell per beat, three attacks. A letter in upper case mirrors all
# lanes. Durations in twelfths. J contains a central three-hit jack.
# The repeat can end in an LN. Each letter is one quarter-note beat.
cells = {
 'a':'1357:1021 246:110 357:101',
 'b':'1246:2100 357:012 146:111',
 'c':'23567:01110 145:102 236:110',
 'd':'1467:1201 235:021 467:111',
 'g':'12567:01010 345:101 1267:1121',
 'h':'1357:1010 246:121 1357:1111',
 'i':'1267:2112 345:121 267:102',
 'j':'1457:1002 246:110 345:101',
 'p':'1367:1002 235:101 346:211',
 'k':'12467:11001 345:101 146:112',
 's':'13457:10120 267:112 134:121',
 't':'13567:21010 245:102 136:111',
 'u':'12457:01110 367:102 145:112',
 'v':'1357:1011 246:211 357:121',
 'w':'1467:2010 235:121 467:011',
 'x':'1256:2112 347:121 256:112',
 'z':'146:021 235:211 467:101',
}
# Each pair of bars has its own response. The repeated accents move between
# hands and resolve back to alternating chords under the sustained final note.
text='asJ gBhS AkaD hPbT GsCd kHjS tGbh xpvW --sD gHkS HjtG iWbs Khg- tGsP Hvwx zVwZ zv'.split()
def triplets(rows):
    for b,letters in enumerate(text,139):
        for j,key in enumerate(letters,1 if b==139 else 0):
            beat=4*b+j
            if key=='-':
                assert beat in SIX
                continue
            for k,tok in enumerate(cells[key.lower()].split()):
                keys,lens=tok.split(':')
                for c,d in zip(keys,lens,strict=True):
                    rows[beat*B+k*8][8-int(c) if key.isupper() else int(c)]=8*int(d)

# 16th chord streams. Anchor notes are added independently, so each cell
# can move beneath either hand. Digits following ":" are held for one step.
riffs = [
 '1356:36 24:2 356:5 14:4 2356:23 14:1 356:36 24:4',
 '1246:14 35:3 146:6 25:2 1346:34 25:5 136:1 45:4',
 '1357:35 26:6 145:4 36:3 1257:25 34:4 167:6 35:3',
]
def chords(rows):
    # First refrain: bring the answering voices forward. Preserve turnarounds.
    for b in (56,58,59,60,61,64,65,66,67,68,69,70,71,72,73):
        for step in range(16):
            t=b*M+step*6
            if grid(t//B)!=4 or not rows[t]: continue
            for c in (range(1,8) if t//B%2 else range(7,0,-1)):
                if len(rows[t])>=(5,2,3,2)[step%4]:break
                if any(c in rows.get(t+j,{}) for j in (-6,0,6)):continue
                rows[t][c]=9 if step%4==0 else 6
            for c,d in rows[t].items():
                if b<71 and d==0 and (step+c)%3==0:rows[t][c]=6
                if b<71 and 0<d<=6 and (step+c)%2==0:rows[t][c]=9
    # Anchor on 7 in the first two cells. Mirror to hold on 1.
    for bar,step,which,mirror in [
        (57,12,0,False),(65,12,1,False),(67,0,1,True),
        (109,12,1,False),(117,12,0,False),
        (174,12,1,False),(178,8,2,False),(182,12,0,False),
        (184,0,0,True),(185,0,1,False),(188,4,0,False),(190,0,1,True)]:
        for i,token in enumerate(riffs[which].split()):
            t=bar*M+6*(step+i)
            if grid(t//B)!=4:continue
            keys,held=token.split(':')
            rows[t]={8-int(c) if mirror else int(c):6 if c in held else 0 for c in keys}

def compose():
    rows=defaultdict(dict)
    for t,c,d in u.compose():
        if START<=t<STOP and t//B not in SIX:continue
        rows[t][c]=d
    triplets(rows)
    chords(rows)
    lead=voice()
    for (t,c),d in lead.items():
        for s in range(t-8,t+d+5):
            rows.get(s,{}).pop(c,None)
        rows[t][c]=d
    # Bring the kick and snare back on spare fingers, without breaking the vocal.
    for t,row in sorted(rows.items()):
        b=t//M
        if grid(t//B)!=4 or not row:continue
        part=1 if 56<=b<74 else 2 if 108<=b<122 else 3 if 173<=b<192 else 0
        if not part:continue
        k=t%B//6
        target={1:(5,2,3,2),2:(5,2,4,3),3:(5,3,4,3)}[part][k]
        for c in map(int,'1726354' if (t//B+k)%2 else '7162534'):
            if len(row)>=target:break
            if any(c in rows.get(t+i,{}) for i in (-8,-6,-4,0,4,6,8)):continue
            if any(j==c and a-8<=t<a+d+5 for (a,j),d in lead.items()):continue
            row[c]=9 if k in (0,2) else 6
    # Delay releases at accents. Under the long vocal holds, leave more
    # short taps audible and bring the offbeat chords up to the surface.
    for t,row in sorted(rows.items()):
        b=t//M
        if not (108<=b<122 or 173<=b<192):continue
        voices=sum(a<t<a+d for (a,c),d in lead.items() if d>=42)
        if grid(t//B)==6:
            for c in map(int,'2635147'):
                if len(row)>=2:break
                if any(c in rows.get(t+j,{}) for j in range(-8,9)):continue
                if any(j==c and a-8<=t<a+d+5 for (a,j),d in lead.items()):continue
                row[c]=8
            continue
        for c,d in row.items():
            if (t,c) in lead:continue
            if b<122 and d==0 and ((c+t//6)%4==1 or (b in (112,114,116,120,121) and t%B in (0,12,18))) and not voices:row[c]=9
            elif b>=173 and not voices and not d and t%B in (0,12):row[c]=9
            elif b>=173 and voices and d>0 and (c+t//6)%6==2:row[c]=0
            elif d==6 and (b>=173 or (c+t//6)%2==0):row[c]=9
    # Do not carry a repeated key through a bar of straight pressing.
    for t in range(START+B,STOP,B):
        if grid(t//B)!=3 or grid(t//B-1)!=3:continue
        for c in set(rows[t-8]) & set(rows[t]):
            if (t-8,c) in lead or (t,c) in lead:continue
            if c in rows[t-16] or c in rows[t+8] or len(rows[t-8])>2 and t//B%2:
                if len(rows[t-8])>2:del rows[t-8][c]
                elif len(rows[t])>2:del rows[t][c]
    # Protect every sixth and twelfth in the vocal section. Avoid accidental
    # fast repeats at joins. Consecutive twelfths begin with a tap.
    for t in sorted(rows,reverse=True):
        for c in list(rows[t]):
            if t//B in u.drums:continue
            for j in range(1,9):
                if c not in rows.get(t+j,{}):continue
                if j==8 and START<=t<t+j<STOP and grid(t//B)==grid((t+j)//B)==3:
                    rows[t][c]=0
                else:
                    assert (t,c) not in lead
                    if len(rows[t])==1 and len(rows[t+j])>1 and (t+j,c) not in lead:
                        del rows[t+j][c]
                    else:del rows[t][c]
                break
    for beat in sorted(THREE|SIX):
        for t in range(beat*B,(beat+1)*B,B//grid(beat)):
            if rows[t]:continue
            for c in (4,3,5,2,6,1,7):
                if any(c in rows.get(t+i,{}) for i in range(-8,9)):continue
                if any(k==c and a-8<=t<a+d+5 for (a,k),d in lead.items()):continue
                rows[t][c]=0
                break
            if not rows[t]:
                for c in (4,3,5,2,6,1,7):
                    if any(k==c and a-8<=t<a+d+5 for (a,k),d in lead.items()):continue
                    hits=[s for s in range(t-8,t+9) if c in rows.get(s,{})]
                    if any(len(rows[s])<2 for s in hits):continue
                    for s in hits:del rows[s][c]
                    rows[t][c]=0
                    break
            assert rows[t],t
    notes=[]
    after=[10**6]*8
    for t in sorted(rows,reverse=True):
        if any(a<=t<b for a,b in u.CUTS):continue
        cutoff=min(a for a,b in u.CUTS if a>t)
        for c,d in rows[t].items():
            gap=after[c]-t
            reset=4 if grid(t//B)!=4 else (3 if d%6==3 else 6)
            if (t,c) in lead:reset=4 if grid(t//B)!=4 else 5
            length=max(0,min(d,gap-reset,cutoff-t))
            length-=length%(4 if grid(t//B)!=4 else 3)
            if (t,c) in lead:assert length==d,(ms(t),c,d,length)
            notes.append((t,c,length))
            after[c]=t
    return sorted(notes)

def render(notes):
    raw=u.render(notes).replace(b'Version:Undertow',b'Version:Polaris')
    return raw.replace(b',186005,',f',{ms(START)},186005,'.encode(),1)

def build():
    DEST.write_bytes(render(compose()))
    with ZipFile(PACKAGE,'w',ZIP_DEFLATED) as z:
        for path in (DEST,DEST.with_name('Nautical Star.mp3')):
            z.write(path,path.name)

if __name__=='__main__':
    build()
