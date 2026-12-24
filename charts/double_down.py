"""La prière - Bad Beat Baby [Double Down]. 24 ticks/beat at 128 BPM."""
from collections import defaultdict
from itertools import combinations
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
AUDIO = ROOT / 'songs' / 'バッドビートベイビー.mp3'
DEST = AUDIO.with_name('La priere - Bad Beat Baby (Codex) [Double Down].osu')
PACKAGE = ROOT / 'Bad Beat Baby 7K - Double Down.osz'
M = 96
CUES = {0:19, 4:21, 7:18, 8:24, 12:24, 16:16, 18:19, 20:15, 23:16,
        24:26, 28:27, 32:24, 36:25, 40:19, 41:24, 45:25, 49:20, 53:24,
        56:17, 57:27, 61:28, 65:24, 69:26, 73:21}


def ms(t):
    return round(975 + 468.75*t/24)


# Each digit is the chord size at 1/6 beat intervals. A dot leaves space.
# The 3rd and 6th slots catch the late sixteenths in the rap.
SCORE = """
4.12.. 3..2.. 3..2.. 4..2..
3.12.. 4..21. 3..2.. 4..2..
3.12.1 3..2.1 3.12.. 4..21.
3..211 4..2.. 3..211 4..2..
4.12.1 4..2.. 3.12.1 4..21.
3.12.1 4..2.1 3.12.. 4.12..
4..211 4.12.1 3.12.1 4..21.
3..211 4..2.. 1.12.1 4.22.2

4..3.1 4.22.1 4.2.2. 4.121.
4.12.2 4.22.1 3..321 4.12.2
4.22.1 411212 4.2.2. 4.131.
3.22.2 4.12.2 4.22.1 5.12.2
5..3.1 4.22.2 4..221 4.22.1
4.131. 4.2.3. 4..31. 5.12.1
4..3.2 4.22.2 4.22.1 4.3.2.
4.3.2. 4.2.3. 5..3.. 4..3.1

311211 3..211 311211 3..211
3..211 311211 3..211 411211
4..2.. 4..21. 4..2.. 4.12..
3..3.. 4..2.. 3..211 4..21.
311211 311211 3..211 3..211
3..211 3..211 311211 311211
4..2.. 4..21. 3..21. 4..3..
3..... 1..... 1..... 4..3..

5.13.1 411211 4..3.2 4.3.3.
4..3.2 4.22.1 5..3.. 4..321
4..3.1 411221 4.23.. 4.3.2.
5..3.. 4..3.. 4.1211 5..3..
5.13.1 411211 4.23.1 4.3.2.
4..3.2 4.22.2 5..3.. 4..321
4..3.2 411221 4.23.1 4.3.3.
4..3.2 4.22.2 5..3.. 4..311

4..311 4..31. 4..311 4..321
4..3.1 4..311 4.13.2 4..3.1
4..311 4..3.1 4.2.3. 4..311
4..3.1 4..311 4.13.2 4..3.1
5..311 4..3.1 4..311 4..321
4..3.1 4..311 4.13.2 4..3.1
4..311 4..3.1 4.3.2. 4..311
4..3.1 4..311 4.13.2 5..3..
2..1.1 311111 2.11.1 4.22.2

5..3.1 4.22.2 4.3.2. 4.131.
4.23.1 4.22.2 4..311 4.22.1
4..311 4..3.1 4.13.1 4.3.2.
4.22.2 4.22.1 4..321 5.22.2
5..3.1 4.22.1 4..3.1 4.22.1
4.22.1 4.22.2 4.3.2. 4.3.2.
4.22.2 4..321 4.22.2 4..321
411212 411212 4.13.1 3.12..

4.13.2 4..3.. 3.13.2 4..3..
4.13.2 4..311 3.13.2 4..3..
4.13.2 4..3.. 3.13.2 4..311
4.13.2 4.2211 ..2..1 3.12..
5.23.2 4..3.2 4.23.2 4.23.2
4.23.2 4.23.2 4.23.2 5.23.2
4.23.2 5.23.2 411222 5.13.2
5.1..1 ..1..1 ...... 5..3..

5.23.2 411221 4.23.2 5.3.3.
4..3.2 5.23.1 5..3.1 4..322
5..3.1 411222 4.23.2 4.3.3.
5..3.2 5..3.1 4.2211 5..3..
5.23.2 411221 4.23.2 5.3.3.
4..3.2 5.23.1 5..3.1 4..322
5.13.2 411222 4.23.2 5.3.3.
5.13.2 4.23.2 5..3.. 4..321

4.2.2. 4..311 4.2.2. 4..311
5..3.1 4..321 4.13.2 4.23.1
4..321 4..3.2 5.13.2 4..32.
4.3.3. 4.3.3. 4..3.2 4.3.3.
5..321 4..3.2 4..321 5..321
5..3.1 4..321 4.23.2 5..3.1
5..321 4..3.2 4.3.3. 5..321
4..3.2 5..311 4.23.. 5..3..
2..... 21121. ...... ......
"""


def plan():
    lines = [s.split() for s in SCORE.splitlines() if s.strip()]
    assert len(lines) == 74 and all(len(line)==4 for line in lines)
    width, fixed = {}, defaultdict(dict)
    for b, line in enumerate(lines):
        for beat, word in enumerate(line):
            assert len(word) == 6
            for i, ch in enumerate(word):
                if ch != '.':
                    width[b*M + 24*beat + 4*i] = int(ch)

    def voice(bar, text, mirror=False):
        # position:keys:duration. Overlapping voices stay down across the next accent.
        for spec in text.split():
            p, keys, d = spec.split(':')
            t = M*bar+int(p)
            for c in map(int,keys):
                key = 8-c if mirror else c
                assert key not in fixed[t], (bar,spec)
                fixed[t][key] = int(d)
                width[t] = max(width.get(t,0),len(fixed[t]))

    def roll(bar, p, keys, step=4, tail=None, length=0):
        for i,k in enumerate(keys):
            x = p+i*step
            voice(bar,f'{x}:{k}:{tail-x if tail is not None else length}')

    # Three questions, backing replies in the gaps.
    voice(0,'0:2:8 8:3:4 12:5:8 24:6:8 36:4:24 48:1:12 60:2:8')
    voice(1,'0:6:8 8:5:4 12:3:8 24:2:8 36:4:28 48:7:16 60:6:8')
    voice(2,'0:2:8 8:3:4 12:5:8 24:6:8 36:5:12 48:4:8 60:3:12 72:2:30')
    for b in (3,7):
        roll(b,12,'567' if b==3 else '321',tail=32)
        if b==3:
            roll(b,60,'321',tail=80)
    voice(4,'0:7:12 8:5:8 12:3:8 24:2:16 48:1:12 56:3:8 60:5:8 72:6:16')
    voice(5,'0:2:8 8:4:8 12:6:12 36:3:12 48:4:12 60:5:12 72:6:16')
    voice(6,'0:7:12 12:6:8 24:5:8 36:4:8 48:3:8 60:2:12 72:1:36')
    voice(7,'48:5:8 56:4:12 68:6:4')

    # Heartbeat pickups. One hand voices the syllables, the other answers the bass.
    for b in (7,11,40,44):
        voice(b,'72:13:8 80:5:4 84:24:8 92:6:4 96:13:8 108:57:12',b in (11,40))
    voice(8,'32:3:8 36:5:12 48:6:8 56:4:8 64:2:12 72:5:20')
    voice(9,'0:1:16 12:4:8 24:7:12 36:5:8 48:2:20 72:6:20')
    voice(10,'0:6:12 12:5:8 24:4:12 48:1:16 64:2:8 72:3:18')
    voice(11,'0:1:8 8:2:8 12:3:8 24:7:12 36:6:12 48:5:16')
    voice(12,'24:2:12 36:3:12 48:5:20 72:4:16')
    voice(13,'0:6:20 24:1:8 32:3:8 40:5:8 48:7:16 72:3:16')
    voice(14,'0:13:8 12:13:8 24:6:12 36:5:12 48:4:12 72:2:20')
    voice(15,'0:57:8 8:4:8 16:2:8 24:13:8 32:4:8 40:6:8 48:7:20 60:5:12 72:2:12')

    # A rotating figure, shared release on the whisper, then reverse its direction.
    for b in (16,17,20,21):
        turn = (b in (20,21))
        for i in range(4):
            p = i*24
            hand = (i%2==1) ^ turn
            if p+4+b*M in width:
                roll(b,p,'765' if hand else '123',tail=p+12)
            else:
                voice(b,f'{p}:17:12',hand)
            roll(b,p+12,'456' if hand else '432',tail=p+28)
    voice(18,'0:7:12 12:4:12 24:3:12 36:2:12 48:4:16 60:6:12 72:7:20')
    voice(19,'0:6:12 12:5:12 24:4:12 36:3:12 48:2:20 60:7:24 72:1:20')
    voice(22,'0:15:16 12:6:16 24:3:16 36:5:16 48:4:16 60:7:18 72:26:24 84:3:8')
    voice(23,'0:35:12 24:4:0 48:6:0')

    # Showdown: the main voice crosses a falling line. The extra voices enter late.
    for b in (24,28,57,61):
        flip = b in (28,57)
        voice(b-1,'72:26:20 84:4:8',flip)
        voice(b,'0:1:40 0:5:20 8:6:12 12:7:8 48:2:12 60:3:8 72:4:8 80:5:8 88:6:8',flip)
        roll(b,24,'12345' if flip else '76543',tail=44)
        voice(b+1,'0:7:20 12:2:12 24:6:12 36:5:12 48:3:20 60:4:12 72:2:24',flip)
        roll(b+1,84,'321' if flip else '567',tail=100)
        voice(b+2,'0:3:24 12:1:12 24:7:12 48:2:12 60:4:12 72:5:8 80:6:8 88:7:8',flip)
        roll(b+2,28,'456',tail=44)
        if b in (24,57):
            voice(b+3,'0:26:16 12:4:12 24:15:20 36:3:12 48:26:20 56:5:12 60:4:8',flip)
        else:
            voice(b+3,'0:2:12 12:3:12 24:5:16 36:6:12 48:4:20 60:2:12 72:5:16',flip)
    voice(31,'84:6:20 88:7:16 92:4:12')
    # Final high note on top of the first bar of the returning sax.
    voice(64,'84:7:116 88:6:40 92:3:36')

    # Brass riffs, a short slide into each stab. The second pass changes sides.
    for b in (32,36,65,69):
        reverse=b in (36,69)
        if b==32:
            voice(b,'0:2:12 12:1:12 24:2:12 36:1:12 48:2:12 60:1:12')
        elif b==65:
            voice(b,'0:1:20 8:2:12 16:4:8 24:2:16 48:1:12 56:2:12 64:4:12')
        else:
            voice(b,'0:6:12 12:7:12 24:6:12 36:7:12 48:6:12 60:7:12')
        roll(b,84,'345' if reverse else '543',tail=100)
        voice(b+1,'0:2:20 12:7:8 24:6:12 36:5:12 48:2:12 60:4:16 72:6:8',reverse)
        voice(b+2,'0:7:16 12:3:12 24:7:12 36:2:12 48:1:12 60:6:12 72:4:16',reverse)
        voice(b+3,'0:2:12 12:7:12 24:3:12 36:6:12 48:4:12 60:5:12 72:2:12',reverse)
        if b != 65:
            roll(b+1,40,'54' if reverse else '43',tail=52)
            roll(b+2,84,'321' if reverse else '567',tail=100)
    voice(40,'0:4:12 48:2:12')
    roll(40,24,'1234567',length=8)
    voice(41,'24:2:12 36:3:12 48:4:12 64:5:12 72:7:18')
    voice(42,'0:6:16 12:4:12 24:2:12 36:1:12 48:5:16 72:3:18')
    voice(43,'0:25:12 12:4:12 24:16:20 48:37:12 60:4:12 72:25:20')
    voice(44,'0:3:12 12:4:12 24:5:12 36:6:12 48:7:16')
    voice(45,'24:6:12 36:5:12 48:3:16 72:2:20')
    voice(46,'0:7:16 24:5:12 36:4:12 48:2:16 72:3:16')
    voice(47,'0:1:12 12:3:12 24:5:16 36:6:12 48:7:12 60:5:12 72:3:16')
    roll(48,0,'123456765432',length=4)
    voice(48,'48:6:12 60:7:8 72:4:12 80:3:12 84:1:32')

    # The whispered loop now has a brass answer on slots 2 and 5.
    for b in (49,50,51,52,53,54,55):
        for i in range(4 if b!=52 else 2):
            p=24*i
            flip=(b+i)%2==0
            voice(b,f'{p}:6:12 {p+12}:2:8',flip)
            if b*M+p+8 in width:
                voice(b,f'{p+8}:5:12',flip)
            if b*M+p+20 in width:
                voice(b,f'{p+20}:3:8',flip)
    voice(52,'56:4:0 68:5:8 72:3:12 80:4:12 84:7:36')
    voice(56,'0:26:8 8:4:0 20:5:0 32:3:0 44:6:0')
    voice(66,'60:3:12 72:2:12 80:4:8 84:6:20')
    voice(67,'0:5:20 12:4:12 24:1:20')
    voice(68,'0:6:8 8:5:8 16:4:8 24:2:8 32:4:8 40:5:8 48:3:16 72:7:20')
    voice(73,'0:26:0 24:16:48 28:2:44 32:3:36 36:47:24 40:5:24')
    # Swung piano pickups, breath into the drop, slides on the answering horns.
    for b, beats in {
        0:[1], 1:[1], 2:[2], 4:[0,2], 5:[3], 6:[1,2], 7:[3],
        8:[1], 9:[0,1], 10:[0], 11:[0,2], 12:[1,3], 13:[3], 14:[1,2],
        24:[0,2], 25:[0,1], 26:[2], 27:[0,2], 28:[0,2], 29:[1], 30:[2], 31:[0,1],
        41:[1], 42:[0,1,3], 43:[2], 44:[0,1,3], 45:[1], 46:[0,1], 47:[0,2],
        49:[0,2], 50:[0,2], 51:[0,2], 52:[0], 53:[0,2], 54:[0,1,2,3], 55:[0,1,3],
        57:[0,2], 58:[0,1], 59:[2], 60:[0,1,2], 61:[0,2], 62:[0,1], 63:[0,2], 64:[0,1],
        65:[1,3], 66:[2,3], 67:[2], 68:[2]
    }.items():
        for beat in beats:
            t=b*M+24*beat
            width.setdefault(t+4,1)
            if t+8 not in width and t+12 in width:
                width[t+8]=1

    # A quick cascade between kick and hi-hat. Keep the snare distinct.
    for b in (32,33,34,35,36,37,38,39,66,67,69,70,71,72):
        for beat in ([0,1,3] if b in (36,39,69,71) else [0,1]):
            t = b*M+24*beat
            for x in (3,6,9):
                width[t+x]=1

    for t in width:
        b, off = divmod(t,M)
        if b in (23,56,73) or (b in (7,40,52) and off<72):
            continue
        if off%12==0 and (b>=8 or off%24==0):
            width[t]+=1
        elif off%24 in (8,20) and (b in (9,11,13,14,41,42,44,46,47,53,54,55) or 57<=b<=72):
            width[t]+=1
    # A brass slide is one gesture. Let each finger arrive separately and
    # release together. The answering slide travels back across the keyboard.
    for b in (32,33,34,35,36,37,38,39,66,67,69,70,71,72):
        for beat in (0,1,3):
            p = 24*beat
            if b*M+p+3 not in width:
                continue
            up = (b+beat)%2==0
            start = b*M+p
            free = set(range(1,8))
            for x in range(start-48,start+18):
                for k,d in fixed.get(x,{}).items():
                    if x+max(6,d+3)>start+3 and x<start+15:
                        free.discard(k)
            if len(free)>=3:
                keys=min(combinations(sorted(free),3),key=lambda a:(a[2]-a[0],abs(a[1]-4)))
                roll(b,p+3,keys if up else keys[::-1],step=3,tail=p+12)
    # Second voice answering the singer and the repeated horn hits.
    for b, beats in {
        8:'23',9:'13',10:'03',11:'02',12:'23',13:'12',14:'23',15:'01',
        18:'13',19:'02',22:'12',
        24:'023',25:'013',26:'123',27:'02',28:'023',29:'013',30:'123',31:'013',
        32:'023',33:'12',34:'023',35:'12',36:'023',37:'12',38:'023',39:'12',
        41:'123',42:'0123',43:'023',44:'0123',45:'13',46:'0123',47:'0123',48:'01',
        49:'02',50:'012',51:'023',52:'01',53:'0123',54:'0123',55:'0123',
        57:'0123',58:'0123',59:'0123',60:'012',61:'0123',62:'0123',63:'0123',64:'0123',
        65:'0123',66:'0123',67:'0123',68:'0123',69:'0123',70:'0123',71:'0123',72:'012'
    }.items():
        for beat in map(int,beats):
            p = b*M+beat*24
            for i in (4,8,16,20):
                if i in (4,8) and p+3 in width:
                    continue
                if (i in (4,16) and (b+beat)%2==0) or i in (8,20):
                    width.setdefault(p+i,1)
            # A short double on the answering hand, with room for the next bass note.
            for i in (4,8,16,20):
                if p+i in width and width[p+i]<3 and (b+beat+i//4)%3!=0:
                    width[p+i]+=1
    # Let the stressed triplets stand alone. Peel the middle chord down to
    # one finger, and answer the next one with both hands.
    for b,p,shape in [
        (8,48,'523'), (10,48,'414'), (13,24,'533'), (14,72,'423'),
        (15,0,'513'), (15,24,'342'), (24,72,'423'), (26,72,'333'),
        (28,72,'513'), (30,72,'333'), (34,48,'424'), (38,48,'343'),
        (41,48,'514'), (43,72,'333'), (46,48,'433'), (46,72,'343'),
        (57,72,'434'), (59,72,'523'), (61,72,'424'), (63,72,'343'),
        (65,0,'323'), (65,48,'333'), (68,0,'413'), (68,24,'343'),
        (68,72,'434'), (71,48,'423')
    ]:
        for i in range(6):
            t=b*M+p+4*i
            if i%2==0:
                width[t]=max(int(shape[i//2]),len(fixed.get(t,{})))
            elif t not in fixed:
                width.pop(t,None)
    # Short lead-ins to the brass answers and vocal cut-ups. Play the main
    # offbeat with the whole chord, then let the extra voices spill across it.
    for b, offsets in {
        9:[48], 12:[48], 15:[60],
        19:[24], 25:[48], 26:[0],
        29:[48], 30:[0],
        32:[36], 33:[60], 34:[36], 35:[60], 36:[36], 37:[60], 38:[36], 39:[60],
        42:[48], 43:[24], 44:[48], 45:[48], 47:[36,84],
        49:[24,72], 50:[24], 51:[72], 52:[24],
        58:[48], 59:[0], 60:[24], 62:[48], 63:[0],
        66:[60], 67:[36], 69:[36], 70:[60], 71:[36], 72:[36]
    }.items():
        for p in offsets:
            t=b*M+p
            if t+4 in fixed or t+8 in fixed:
                continue
            width.pop(t+4,None)
            width.pop(t+8,None)
            width[t+3],width[t+6],width[t+9]=1,1 if b in (19,25,29,49,50,51,52) else 2,1
    return width, dict(fixed)

def arrange(width, fixed):
    """Voice backing chords around the reserved vocal/lead keys."""
    blocked = defaultdict(set)
    for t,row in fixed.items():
        for c,d in row.items():
            for x in range(t-5,t+max(6,d+3)):
                blocked[x].add(c)
    rows = {}
    counts = [0]*8
    last = [-500]*8
    recent = ()
    for t in sorted(width):
        must=set(fixed.get(t,{}))
        pool=[k for k in range(1,8) if k not in blocked[t] and t-last[k]>=6]
        n=min(len(pool),width[t]-len(must))
        b, off = divmod(t,M)
        direction = 1 if ((b//2 + off//24)%2)==0 else -1
        center = 4+direction*((off%24)/4-2.5)
        def cost(added):
            keys=must.union(added)
            value=0
            for c in added:
                dt=t-last[c]
                value+=.08*counts[c]+.09*abs(c-center)
                if dt<12:
                    value+=2 if dt>=8 else 6
                for gap,weight in ((8,14),(12,5),(16,2),(24,1)):
                    if c in rows.get(t-gap,()) and c in rows.get(t-gap*2,()):
                        value+=weight
                        if c in rows.get(t-gap*3,()):
                            value+=15
                if c in recent:
                    value+=1.3
            if len(keys)>=3:
                value+=abs(sum(c-4 for c in keys))*.18
                value+=sum(1 for c in keys if c+1 in keys and c+2 in keys)*.5
            elif len(keys)==2:
                span=max(keys)-min(keys)
                value+=abs(span-3)*.25
            if keys==set(recent):
                value+=3
            if len(keys)==1 and len(recent)==1:
                interval=(next(iter(keys))-next(iter(recent)))*direction
                value+=min(abs(interval-1)*.9,2)
            return value
        # Leave at least one available finger for each pickup.
        for x in range(t+1,t+6):
            if x not in width or x in fixed:
                continue
            eligible = {k for k in range(1,8) if k not in blocked[x] and x-last[k]>=6}
            if not eligible or eligible.difference(pool):
                continue
            n=min(n,len(pool)-1)
            pool.sort(key=lambda k:k in eligible)
            pool.pop()
        selected=min(combinations(sorted(pool),n),key=cost)
        chosen=must.union(selected)
        for k in selected:
            if len(chosen)<2:
                break
            for step in (8,12):
                chain=1
                for side in (-1,1):
                    x=t+side*step
                    while k in rows.get(x,fixed.get(x,{})):
                        chain+=1
                        x+=side*step
                if chain>=5:
                    chosen.remove(k)
                    break
        recent=tuple(sorted(chosen))
        rows[t]=recent
        for c in recent:
            counts[c]+=1
            last[c]=t
    # A forced single pickup can extend a jack. Break its preceding chord
    # instead, keeping the vocal lane and every attack time.
    for step, count in ((8,5),(6,3)):
        for t,keys in rows.items():
            for k in keys:
                span=[t-step*i for i in range(count)]
                if all(k in rows.get(x,()) for x in span):
                    for x in sorted(span,key=lambda x:-len(rows[x])):
                        if len(rows[x])>1 and k not in fixed.get(x,{}):
                            rows[x]=tuple(c for c in rows[x] if c!=k)
                            break
    return rows


def compose():
    width, fixed=plan()
    rows=arrange(width,fixed)
    notes=[]
    next_key=[10**6]*8
    for t in sorted(rows,reverse=True):
        b,off=divmod(t,M)
        for c in rows[t]:
            room=next_key[c]-t-3
            if c in fixed.get(t,{}):
                d=fixed[t][c]
                assert d<=room,(b,off,c,d,room)
            elif b in (23,56,73) and off<72:
                d=0
            else:
                # Chord sweeps share a tail. Short inner notes leave space for the next voice.
                phase=(t*5+c*7+b*3)%13
                edge=off%12
                goal=(12,16,12,8,16,12,12)[(t//12+b)%7]-edge
                if edge in (3,6,9):
                    goal=15-edge
                elif phase in (1,6,9):
                    goal+=4
                if phase<5 and edge not in (3,6,9):
                    d=0
                else:
                    d=min(goal,room)
                    if phase==10 and d>=8:
                        d-=2
                    if d<3:
                        d=0
                    elif d>4 and d%4 and edge%4==0 and phase!=10:
                        d-=d%4
            notes.append((t,c,d))
            next_key[c]=t
    return sorted(notes)


def render(notes):
    marks=','.join(str(ms(b*M)) for b in CUES)
    raw=f"""osu file format v14

[General]
AudioFilename: {AUDIO.name}
AudioLeadIn: 0
PreviewTime: {ms(24*M-24)}
Countdown: 0
SampleSet: Soft
Mode: 3
WidescreenStoryboard: 0

[Editor]
Bookmarks: {marks}
DistanceSpacing: 1
BeatDivisor: 6
GridSize: 4
TimelineZoom: 1.5

[Metadata]
Title:Bad Beat Baby
TitleUnicode:バッドビートベイビー
Artist:La priere
ArtistUnicode:La prière
Creator:Codex
Version:Double Down
Source:
Tags:7K LN swing delay La priere Itsuki Natsume Aitsuki Nakuru nayuta Natsuyama Yotsugi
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
        kiai=int(24<=b<40 or 57<=b<73)
        raw+=f'{ms(b*M)},{-100 if b else 468.75},4,2,0,{volume},{int(b==0)},{kiai}\n'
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
