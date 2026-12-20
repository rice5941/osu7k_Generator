"""Nautical Star [Counterpoint]. Answer the vocal holds with the piano and drums."""
from zipfile import ZipFile,ZIP_DEFLATED
from collections import defaultdict
import trinity as v
from trinity import M,B,ms,ROOT,p

DEST=ROOT/'songs'/'La priere - Nautical Star (Codex) [Counterpoint].osu'
PACKAGE=ROOT/'Nautical Star 7K - Counterpoint.osz'
PIANO=(66,118,183)
CADENCE=(73,121,190)
STARTS=(55,107,172)
SPEED=191*M+72
WIDE=46*M
WORDS=90*M
GRID={}
# The rightmost voice steps down and rebounds over the same bass answer.
PIANO_KEYS=(6,4,2,4,2,4)
ACCENTS=(0,48,66,84,96,114,132,144)

def grid(beat):
    return GRID.get(beat,v.grid(beat))

def barbeat(b,j=0):
    return b*M+B*j

def rubric():
    for base in STARTS:
        for bar in (base+2,base+4,base+6,base+8,base+10):
            for j in range(4):GRID[bar*4+j]=4
        for j in range(4):GRID[(base+3)*4+j]=4
        GRID[(base+3)*4+3]=6 if base==107 else 4
        for j in range(4):GRID[(base+7)*4+j]=4
        GRID[(base+7)*4+2]=6
    for bar in (*PIANO,*CADENCE):
        for j in (2,3):GRID[bar*4+j]=3
    for bar in CADENCE:
        for j in (0,1):GRID[(bar+1)*4+j]=3
        GRID[bar*4+1]=4
    for b in (114,179):GRID[4*b+3]=6
    for b in (109,117,174,182):GRID[4*b+3]=6
rubric()

def vocals():
    # Preserve inherited sung notes in all refrains. Replace the former
    # coarse syllable grouping at the entrance to verse two's crescendo.
    return {(t,c):d for (t,c),d in p.voice().items()
            if any(a*M<=t<b*M for a,b in ((55,75),(107,123),(172,192)))}

def score():
    rows=defaultdict(dict)
    for t,c,d in v.compose():
        rows[t][c]=d
    lead=vocals()
    def erase(a,b):
        for t in range(a,b):
            rows.pop(t,None)
    def place(t,keys,held='',length=6):
        for c in keys:
            rows[t][int(c)]=length if c in held else 0
    def pattern(t,delta,seq):
        for i,token in enumerate(seq.split()):
            keys,_,held=token.partition('/')
            place(t+i*delta,keys,held,delta)
    # Keep the exact drum onsets and answer the wide chords on both hands.
    erase(WIDE,WIDE+M)
    for j,keys in zip((0,12,24,32,40,48,56,64,72,84),
                      ('1357','26','1457','236','1457','236','157','246','1357','26')):
        place(WIDE+j,keys)
    # Ta - chi su ku mu to ki mo. The middle two pairs anticipate the beat.
    erase(WORDS,WORDS+2*M)
    syllables=[
        ('123567','2:48 5:42 6:36'),
        ('13467','1:30 3:24 6:12'),
        ('2457','2:12 4:18 7:12'),
        ('1356','3:6 5:6'),
        ('2467','2:12 6:12 7:12'),
        ('1357','1:12 5:12'),
        ('246','2:6 4:6'),
        ('13567','3:42 5:36 7:42')]
    for offset,(keys,holds) in zip(ACCENTS,syllables,strict=True):
        place(WORDS+offset,keys)
        for spec in holds.split():
            c,d=map(int,spec.split(':'))
            lead[WORDS+offset,c]=d
    for step,keys in [(12,'4'),(24,'17'),(36,'4'),(156,'24'),(168,'16'),(180,'24')]:
        place(WORDS+step,keys)

    for level,base in enumerate(STARTS):
        # In syllabic passages let the eighth-note pulse show. Keep the
        # strong beats and strip the extra attacks on the weak sixteenths.
        for off in (1,2,4,5,6,8,9,10):
            b=base+off
            for j in range(4):
                t=barbeat(b,j)
                if off in (2,10) and j>=3 or off==6 and j>=2:continue
                if v.grid(t//B)==6:
                    erase(t,t+B)
                    pattern(t,6,'1357/37 24/2 156/56 37/3')
                if j==2 or (j==0 and off in (2,4,8,10)):
                    for s in (t+6,t+18):
                        if not rows[s]:continue
                        if (j+off)%4==2 and s==t+18:
                            rows.pop(s)
                        else:
                            c=max(rows[s],key=lambda k:(rows[s][k],-abs(4-k)))
                            rows[s]={c:rows[s][c]}
        # First held vowel. A piano accent on the beat, a snare response
        # and a fast, high answer in the second refrain.
        t=(base+3)*M
        erase(t,t+M)
        pattern(t,6,'1356/36 24/2 135/15 46/4 1235/23 46/6 135/35 24/4')
        pattern(t+48,6,'1356/136 24/4 156/56 237/23')
        if level==1:
            pattern(t+72,4,'1467/17 3/3 5/5 16/1 2/2 5/5')
        else:
            pattern(t+72,6,'14567/157 23/23 1467/46 25/2')
        # The long "ru" is held in the centre. Keep the two hands running
        # on either side, then play the second drum accent at +60 ticks.
        t=(base+6)*M+48
        erase(t,t+144)
        pattern(t,6,'12567/267 35/3 126/16 357/57 126/26 35/35 167/17 25/2')
        pattern(t+48,6,'1367/137 25/25 136/36 27/2 13567/156 24/24 13567/357 24/2')
        pattern(t+96,4,'1357/157 2/2 4/4 367/36 1/1 5/5')
        pattern(t+120,6,'2467/267 13/13 2457/45 36/3')
        if level>0:
            # Additional held harmony underneath the answering runs.
            for s in range((base+3)*M,(base+4)*M,6):
                for c,d in rows.get(s,{}).items():
                    if d==0 and (c+level)%2:rows[s][c]=6
        if level==2:
            for s in range(t,t+144,6):
                for c,d in rows.get(s,{}).items():
                    if d and grid(s//B)==4:rows[s][c]=9

        if level:
            # Backing climbs into the note held on 7, then breaks into a
            # faster run on the opposite hand in the later refrains.
            for off in (2,10):
                s=barbeat(base+off,3)
                erase(s,s+B)
                pattern(s,4,'1357/135 26/26 4/4 135/15 6/6 4/4')
            erase(t+120,t+144)
            pattern(t+120,4,'2467/247 13/13 5/5 267/26 13/13 4/4')

    # The high piano falls in twelfths and turns back on itself. Keep the
    # same six notes audible through the three different vocal parts.
    for i,b in enumerate(PIANO):
        t=b*M+48
        erase(t,t+48)
        patterns=('16/1 34/3 25/5 147/17 26/6 45/5',
                  '156/15 34/3 257/57 146/16 25/5 347/37',
                  '156/15 47/7 235/35 1467/167 235/35 467/67')
        pattern(t,8,patterns[i])
        for k,c in enumerate(PIANO_KEYS):
            rows[t+8*k][c]=8 if k in (0,3) else 0
    # Seven ringing chords 16 ticks apart: voices sing against an eighth-
    # triplet piano. Lighter intervening notes follow the rhythm section.
    for i,b in enumerate(CADENCE):
        t=b*M+48
        erase(t-24,t+120)
        pattern(t-24,6,'1356/36 24/2 157/15 36/3')
        seq=('13467/146 25/2 1367/37 25/5 13467/167 25/2 1367/13 45/4 1267/16 35/3 12467/247 35/5 12467/167',
             '13467/346 25/25 3467/67 25/2 3467/347 25/5 13467/147 25/25 1347/137 256/26 1347/347 256/25 1347/137',
             '23567/2367 14/14 23567/257 14/14 2356/356 147/147 2356/236 147/14 23567/567 14/14 2357/257 146/146 2357/2357')
        pattern(t,8,seq[i])
        if b!=190:
            place(t+108,'24','2')
        else:
            pattern(t+102,6,'14/1 26/2 37')
    # Speed exit. Each hand advances in a three-note sweep while the other
    # answers. At the end the short notes open into the returning vocal.
    erase(SPEED,SPEED+72)
    pattern(SPEED,6,'145 36 14 25 36 47 15 26 37 14 25 47')
    # Give the bass and keyboard accents more weight between the phrases.
    for level,base in enumerate(STARTS):
        for off in (1,2,4,5,6,8,9,10,11,12,13,14):
            b=base+off
            for k in range(16):
                t=b*M+6*k
                if grid(t//B)!=4 or not rows.get(t):continue
                if k%2 and (off<11 or level==0):continue
                if k%2==0 and off<11 and level==0 and k%4:continue
                target=(5,2,4,2)[k%4]
                for c in map(int,'1726354' if k%4 else '7162534'):
                    if len(rows[t])>=target:break
                    if any(c in rows.get(t+i,{}) for i in range(-8,9)):continue
                    if any(j==c and a-8<=t<a+d+4 for (a,j),d in lead.items()):continue
                    rows[t][c]=9 if k%4 else 12
    # Protect the piano line and vocal durations at the boundaries.
    fixed={(b*M+48+8*k,c) for b in PIANO for k,c in enumerate(PIANO_KEYS)}
    for (t,c),d in lead.items():
        for s in range(t-8,t+d+4):
            if s!=t and (s,c) not in lead:rows.get(s,{}).pop(c,None)
        rows[t][c]=d
    for t,c in fixed:
        assert c in rows[t],(t,c)
        for j in range(t-8,t+9):
            if j!=t:rows.get(j,{}).pop(c,None)
    # Keep the hand under the sung note active. Accentuate the piano attacks,
    # then delay one release into the next attack on the other hand.
    for level,base in enumerate(STARTS):
        for t in sorted(rows):
            if not (barbeat(base+1)<=t<barbeat(base+12)):continue
            b=t//M-base
            response=(b in (3,7,11) or b in (2,10) and t%M>=72 or b==6 and t%M>=48)
            row=rows[t]
            step=grid(t//B)
            if step==3:continue
            if not response and level and step==4 and t%12==0 and row:
                for c in (1,7,2,6,3,5,4):
                    if len(row)>=(5 if t%B==0 else 4):break
                    if any(c in rows.get(t+i,{}) for i in range(-8,9)):continue
                    if any(k==c and a-8<=t<a+d+4 for (a,k),d in lead.items()):continue
                    row[c]=9
            if response:
                target=([5,2,4,2] if level==0 else [5,3,4,3])[t%B//6] if step==4 else 2
                for c in (range(1,8) if t//B%2 else range(7,0,-1)):
                    if len(row)>=target:break
                    if any(c in rows.get(t+i,{}) for i in range(-8,9)):continue
                    if any(k==c and a-8<=t<a+d+4 for (a,k),d in lead.items()):continue
                    row[c]=9 if step==4 else 8
            if step==4:
                for c,d in row.items():
                    if (t,c) in lead:continue
                    if response and d in (6,9):row[c]=9 if (c+t//6)%3 else 12
                    elif response and d==0 and (c+t//6)%3!=0:row[c]=6
                    elif not response and d==6 and (t//6+c)%2:row[c]=9
    for b in (109,117,174,182):
        t=b*M+88
        rows[t]={6:8}
        rows[t+4]={4:8}
        rows[t+8].pop(6,None)
    for b in (114,179):
        t=b*M+88
        rows[t-4]={6:8,7:8}
        rows[t]={2:8}
        rows[t+4]={4:8}
    # Never turn a join into a jack. Keep the stronger attack on the beat.
    for t in sorted(rows):
        if p.START<=t<p.STOP:continue
        for c in list(rows[t]):
            for j in range(t+1,t+9):
                if c not in rows.get(j,{}):continue
                if t%B==0 and len(rows[j])>1 and (j,c) not in lead:
                    del rows[j][c]
                else:
                    assert (t,c) not in lead and (t,c) not in fixed
                    del rows[t][c]
                    break
    # On the second and last responses keep part of the chord sounding
    # over the next note. On the last pass add the delayed inner releases.
    for t,row in rows.items():
        b=t//M
        if not (108<=b<=122 or 173<=b<=191 and t<SPEED):continue
        for c,d in row.items():
            if (t,c) in lead:continue
            if grid(t//B)==4:
                if d==9 and (b>=173 or (c+t//6)%3==0):row[c]=15
                elif d in (6,12):row[c]=d+3
            elif grid(t//B)==3:
                if (t,c) in fixed:row[c]=12
                elif d:row[c]=12 if (c+t//8)%3 else 8
            elif d and (t//4+c)%2==0:row[c]=12
    return rows,lead

def compose():
    rows,lead=score()
    ns=[]
    next_t=[10**6]*8
    for t in sorted(rows,reverse=True):
        for c,d in rows[t].items():
            length=min(d,next_t[c]-t-(3 if d%6==3 else 4))
            if length<d and (t,c) not in lead:
                length-=length%(3 if grid(t//B)==4 else 4)
            if (t,c) in lead:assert length==d,(ms(t),c,length,d)
            ns.append((t,c,length if length>=3 else 0))
            next_t[c]=t
    # Free the short backing finger when it would create another 1-4-7
    # hold under the melody. Long vocal tones always win.
    final=[]
    active={}
    for t,c,d in sorted(ns):
        final.append((t,c,d))
        if d and c in (1,4,7):
            active={k:j for k,j in active.items() if final[j][0]+final[j][2]>t}
            active[c]=len(final)-1
            if len(active)==3 and any(a*M<=t<b*M for a,b in ((56,75),(108,123),(173,192))):
                options=[(final[j][2],k,j) for k,j in active.items()
                         if final[j][:2] not in lead and final[j][2]<=12]
                if options and (t//B+t%B//6)%5==0:
                    _,lane,j=min(options)
                    final[j]=(*final[j][:2],0)
                    del active[lane]
    return final

def render(ns):
    raw=v.render(ns).replace(b'Version:Trinity',b'Version:Counterpoint')
    line=next(l for l in raw.splitlines() if l.startswith(b'Bookmarks:'))
    cues={int(x) for x in line.split(b':')[1].split(b',')}
    cues.update(ms(t) for t in [WIDE,WORDS,SPEED]+[b*M+48 for b in (*PIANO,*CADENCE)])
    return raw.replace(line,b'Bookmarks: '+b','.join(str(x).encode() for x in sorted(cues)))

def build():
    DEST.write_bytes(render(compose()))
    with ZipFile(PACKAGE,'w',ZIP_DEFLATED) as z:
        for path in (DEST,DEST.with_name('Nautical Star.mp3')):
            z.write(path,path.name)

if __name__=='__main__':
    build()
