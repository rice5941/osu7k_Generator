"""Kill Them All [Backlash] — second score, built from Venom plus the 18 review cues."""
from collections import defaultdict
from itertools import combinations
from zipfile import ZipFile, ZIP_DEFLATED
import venom as v
from venom import AUDIO, M, ROOT, BRAKE, ms

DEST = v.DEST.with_name(v.DEST.name.replace('[Venom]', '[Backlash]'))
PACKAGE = ROOT/'Kill Them All 7K - Backlash.osz'
OLD = v.compose()
LEADS = v.plan()[1]
LANES = set(range(1,8))

def at(b,slot=0):
    return b*M+slot*6

# Each word is a chord. Subdivisions inside an impact stretch with that impact.
GROOVE = (
    '1357 246 357 16', '2347 156 247 35',
    '12467 35 246 357', '1246 57 136 24',
)
# Pin the rising / falling 24ths to the free keys around the held vocal.
STAIRS = (
    '157 3 4 5 7 1   3 4 5 7 3 1   45 7 3 1 5 7   1 3 5 7 4 1',
    '36 5 4 67 2 1   45 6 7 1 2 3   46 1 5 37 4 6   12 3 5 6 4 1',
    '14 3 5 6 1 3   5 6 1 3 5 6   1 3 4 5 6 7   4 3 2 17 4 5',
    '236 4 5 7 2 1   45 7 2 1 4 5   7 1 2 3 5 6',
)
# Four-key offbeats pull the hats out of the wash. In the final
# two bars the distorted bass instead punches on 0, 6, 10, 12, 14.
HATS = {at(b,i) for b in range(106,110) for i in (2,6,10,14) if b<109 or i==2}
BASS = {at(b,i) for b,slots in [
    (111,(8,12,14)),(112,(0,6,10,12,14)),(113,(0,8,10,12,14)),
    (114,(0,6,10,12,14)),(115,(0,4))] for i in slots}
# Short rakes follow the vocal onset. Inter-key interval 36 ms at 206,
# 38 ms at 130. Avoid reattacking held vowels.
DELAYS = [
    (13,0,3,'27 6 4 3 1'), (15,0,3,'14 3 5 6 7'),
    (20,12,3,'16 5 4 3 2'), (23,14,3,'17 2 4 6'),
    (24,2,3,'36 5 4 2'), (24,6,3,'17 3 5 6 4'),
    (78,8,2,'16 2 3 5 7'), (78,12,2,'47 6 3 2'),
    (82,8,2,'25 3 4 6 7'), (82,12,2,'17 5 4 3 2'),
    (91,6,3,'5 7 4 2'), (91,12,3,'4 3 2 5'),
    (92,2,3,'1 2 4 7'), (92,6,3,'2 3 5 7'),
    (92,12,3,'7 6 4 1'), (93,4,3,'6 5 2 1'),
    (93,8,3,'25 3 4 7'), (93,12,3,'17 2 3 5'),
]

def score():
    cells = {}
    spans = []
    fixed = defaultdict(dict)
    def region(b,i,c,j,keep=True):
        a,z = at(b,i),at(c,j)
        spans.append((a,z))
        if keep:
            for t,row in LEADS.items():
                if a<=t<z:fixed[t].update(row)
    def line(t,step,words,style):
        for k,word in enumerate(words.split()):
            if word!='-':
                cells[t+k*step] = (set(map(int,word)),style)
    def put(b,slot,words,step=6,style='accent'):
        line(at(b,slot),step,words,style)
    region(8,12,10,0,False)
    put(8,12,'1245 - 12567 34')
    put(9,0,'12567 34 26 15 37 4 12367 45 26 3 12457 36 45 2 13467 -')
    fixed[at(9)][7]=30
    # The calls begin on the downbeat. The following sung line resumes on +4.
    for b,c in [(13,7),(15,1)]:
        region(b,0,b,4,False)
        fixed[at(b)][c]=24
        put(b,3,'26' if b==15 else '47')
    region(17,0,21,9,False)
    put(17,0,'135 4 2 6 7 5  14 3 2 6 7 4  15 3 2 4 6 7  35 2 1 4 6 3',4,'fast')
    put(18,0,'157 4 2 3 6 7  14 5 3 2 1 4  567 3 2 1 4 6  35 2 4 13567 - -',4,'fast')
    fixed[at(17)][3]=18
    fixed[at(18,14)].update({3:20,6:18})
    put(19,2,'12457 - 1367 - - - 12467 - 1357 - 12467 35 1267 34')
    put(20,0,'24567 - 13467 - 12567 - 13467 - 123567 - 257 -')
    fixed[at(20,8)][1]=18
    put(21,0,'13467 25 1367 24 13567 - 1467 3 12567')
    region(23,0,24,11,False)
    put(23,0,'13567 2 1457 36 12467 35 1467 25 13467 25 137 46 12567')
    put(24,0,'1457',style='accent')
    put(24,4,'1267')
    put(24,10,'1357')
    # The processed voice is still audible across the 12th-note drum rolls.
    region(32,0,35,8)
    for b,words in enumerate((
        '13467 125 37  1457 236 15  1347 245 36  1257 136 457',
        '1247 136 35  1367 245 27  13467 125 36  1457 246 357',
        '1347 236 125  1456 236 17  12457 346 16  2357 145 46',
        '13567 124 26  1247 346 157'),32):
        put(b,0,words,8,'triplet')
    region(66,0,75,0,False)
    for j,words in enumerate(GROOVE*2):
        line(66*M+j*24,6,words,'drive')
    for b in range(68,73):
        lo,hi = v.ANCHORS[b],v.ANCHORS[b+1]
        stride=M//(hi-lo)
        for j in range(lo,hi):
            line(b*M+(j-lo)*stride,stride//4,GROOVE[j%4],'brake')
    fixed[at(73)].update({1:84,6:60})
    fixed[at(73,8)][4]=36
    fixed[at(74)][7]=48
    fixed[at(74,4)][2]=54
    put(73,0,'1367 4 5 2 3 4  57 3 2 4 5 7  34 2 5 7 3 2  56 7 3 2 5 4',4,'roll')
    put(74,0,'1367 2 4 5 6 3  12 4 5 6 3 1  47 6 5 3 1 4  67 5 3 1 2 4',4,'roll')
    # The rap switches jack fingers with the consonants. Each anchor can
    # catch an LN on the second attack, leaving the opposite hand moving.
    region(75,0,86,0)
    rap = (
        '1357 146 246 257 1357 236 145 467  1236 257 347 156 1247 236 345 157',
        '1467 125 236 457 1357 246 124 357  1346 256 357 124 1467 235 346 257',
        '12357 246 346 157 2367 125 345 467  1356 147 245 257 13467 236 145 257',
        '1347 246 256 137 12457 236 346 157  - - - - - - - -',
    )
    for b,idx in enumerate((0,1,2,3,2,1,0,3,1,2,0),75):
        words=rap[idx]
        # Let the last consonant of each pair release before the next downbeat.
        tokens=words.split()
        for j in ((3,7,11,15) if b in (75,79,83) else (3,7,11)):
            if tokens[j]!='-':tokens[j]=tokens[j][::2]
        for j in (0,8) if b%2==0 else (4,12):
            if len(tokens[j])>=4:tokens[j]=tokens[j][0]+tokens[j][2:]
        if b in (76,78,80,82,84,85):
            # The gaps after a short word and before an answer are lighter.
            for j in ((5,13) if b<84 else (1,5,9,13)):
                if len(tokens[j])>=3:tokens[j]=tokens[j][::2]
        words=' '.join(tokens)
        if b>=79:words=words.translate(str.maketrans('1234567','7654321'))
        put(b,0,words,6,'rap')
    for b in (78,82):
        put(b,10,'1367 245',6,'rap')
        put(b,14,'1246 357',6,'rap')
    # Preserve the paired a cappella vocal, ornament only its free lanes.
    region(91,2,94,0)
    put(91,2,'14 27 15 146 37 45 26',12,'quiet')
    put(92,0,'36 15 47 2 25 36 347 15',12,'quiet')
    put(93,0,'236 14 16 7 25 4 17 36',12,'quiet')
    for b,i,step,words in DELAYS:
        put(b,i,words,step,'delay')
    for b,i,c,j in [(106,0,109,4),(111,8,115,6)]:
        region(b,i,c,j)
        original=defaultdict(set)
        for t,l,d in OLD:
            if at(b,i)<=t<at(c,j):original[t].add(l)
        for t,row in original.items():
            if t in HATS or t in BASS:
                target=('12567' if (t//12)%2 else '1357') if t in BASS else ('1357' if (t//24)%2 else '1267')
                cells[t] = (set(map(int,target)),'bass' if t in BASS else 'hat')
            else:
                beside=any(t+k in BASS or t+k in HATS for k in (-6,6))
                cells[t]=(set(sorted(row)[:1]) if beside else row,'back')
    for b,keys in ((112,(1,2,6,7)),(114,(2,3,4,7))):
        cells[at(b,6)]=(set(keys),'bass')
        for key in (1,7) if b==112 else (7,):
            fixed[at(b,6)][key]=0
    region(116,0,119,12)
    for b,words in enumerate(STAIRS,116):put(b,0,words,4,'stair')
    assert all(any(a<=t<z for a,z in spans) for t in cells)
    for t in fixed:
        if t not in cells:cells[t]=(set(fixed[t]),'quiet')
    return cells,spans,fixed

def arrange(cells,spans,fixed):
    saved=[n for n in OLD if not any(a<=n[0]<z for a,z in spans)]
    for t,c,d in saved:fixed[t][c]=d
    schedule=sorted(set(cells)|set(fixed))
    future={}
    nxt=[99999]*8
    for t in reversed(schedule):
        future[t]=nxt.copy()
        for c in fixed[t]:nxt[c]=t
    rows={}
    opened=[-9999]*8
    last=[-9999]*8
    def chain(t,c):
        for j in range(1,9):
            if c not in rows.get(t-j*12,()):return j-1
        return 8
    for t in schedule:
        req=set(fixed[t])
        if t not in cells:
            chosen=req
        else:
            target,style=cells[t]
            step={'triplet':8,'rap':6}.get(style,12)
            if style in ('roll','stair','fast','delay'):step=10
            def legal(c):
                tail=0
                while c in fixed.get(t+12*(tail+1),{}):tail+=1
                if chain(t,c)+tail>=5:return False
                if t-last[c]<step or t-opened[c]<(3 if 73*M<=t<86*M else 4):return False
                if t==86*M-6 and c not in {1,2,7}:return False
                if future[t][c]-t<step:return False
                if step in (6,8) and t-last[c]==step:
                    if c in rows.get(t-2*step,()) or future[t][c]==t+step:return False
                return True
            free={c for c in LANES-req if legal(c)}
            n=min(len(free),max(0,len(target)-len(req)))
            prev=rows.get(t-step,set())
            def penalty(opt):
                group=set(opt)|req
                score=3*len(group-target)
                if style in ('rap','triplet'):
                    overlap=len(group&prev)
                    score+=7*abs(overlap-(1+int(len(group)>3 and (t//step)%4==0)))
                    score+=2*(group==prev)
                if style=='back' and t+6 in (HATS | BASS):
                    score+=8*len(group&{1,7})
                if style in ('hat','bass','accent') and len(group)>=3:
                    score+=6*(6-max(group)+min(group))
                score+=sum(40*max(0,chain(t,c)-4) for c in group)
                score+=sum(0.01*((t//3+c*5)%9) for c in group)
                return score
            chosen=req|set(min(combinations(sorted(free),n),key=penalty))
        for c in chosen:
            last[c]=t
            opened[c]=t+fixed[t].get(c,0)
        rows[t]=chosen
    return rows

RATES=dict(rap=85,triplet=40,drive=65,brake=65,roll=60,fast=45,delay=38,
           accent=71,back=68,hat=74,bass=75,quiet=60,stair=65)

def compose():
    cells,spans,fixed=score()
    rows=arrange(cells,spans,fixed)
    out=[]
    nxt=[99999]*8
    for t in sorted(rows,reverse=True):
        for c in sorted(rows[t]):
            if c in fixed[t]:d=fixed[t][c]
            else:
                style=cells[t][1]
                gap=nxt[c]-t
                margin=3 if 73*M<=t<85*M else 4
                shield=(style in ('rap','triplet') and c in rows.get(t-(6 if style=='rap' else 8),()))
                if shield:
                    # Dry pairs punctuate the tails of words. Let downbeats catch an LN.
                    use=(t%24==0 or (t//2+5*c+t//24)%7<4)
                else:
                    use=(t//2*17+c*39+t//24*13)%100<RATES[style]
                length=(12,9,6,18,12,15,9)[(c+t//6)%7]
                if style in ('rap','triplet') and shield:length=min(length,9)
                if style in ('brake','drive'):
                    # Repeat the same holds/releases relative to the slowing drum.
                    unit=6 if t<70*M else 12 if t<71*M else 24
                    phase=(t%M)//unit
                    if 70*M<=t<73*M:phase+=(0,8,12)[t//M-70]
                    use=(phase*17+c*39+(phase//4)*13)%100<RATES[style]
                    length=unit*(2 if c%2 else 1)
                    margin=unit*2//3
                if style=='stair':length=8 if t%12 else 12
                d=min(gap-margin,length) if use and gap>=10 else 0
            out.append((t,c,d))
            nxt[c]=t
    return sorted(out)

def render(notes):
    text=v.render(notes).decode().replace('Version:Venom','Version:Backlash')
    # Integrate the same screen distance for each stretch of four attacks.
    # Use the original red lines for the review bar boundaries.
    lines=[]
    for line in text.splitlines():
        if line.startswith('Bookmarks:'):
            marks={int(x) for x in line.split(':')[1].split(',')}
            marks.update(ms(at(b,i)) for b,i in [(8,12),(15,0),(17,0),(23,0),(78,8),
                                                 (82,8),(91,6),(111,8),(116,0)])
            line='Bookmarks: '+','.join(map(str,sorted(marks)))
        if line.split(',')[0].isdigit() and len(line.split(','))==8:
            fields=line.split(',')
            t=int(fields[0])
            if BRAKE[0]<=t<BRAKE[-1] and fields[6]=='0':
                j=BRAKE.index(t)
                k=min(index for index in ANCHORS if index>j)
                beat=(BRAKE[k]-t)/4
                for h in range(j,k):
                    rate=v.FAST/(BRAKE[h+1]-BRAKE[h])
                    fields[0]=str(BRAKE[h])
                    fields[1]=f'{-100*v.FAST/beat/rate:.9f}'
                    lines.append(','.join(fields))
                continue
        lines.append(line)
    return ('\r\n'.join(lines)+'\r\n').encode()

ANCHORS=tuple(v.ANCHORS.values())

def build():
    DEST.write_bytes(render(compose()))
    with ZipFile(PACKAGE,'w',ZIP_DEFLATED) as z:
        for path in (DEST,AUDIO):z.write(path,path.name)

if __name__=='__main__':build()
