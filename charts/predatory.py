"""Predatory [Afterimage]. Written for the supplied 185 BPM recording.
Score offsets and note lengths are in sixteenths, internal ticks are 96/bar.
"""
from collections import defaultdict
from itertools import combinations
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

ROOT=Path(__file__).resolve().parents[1]
AUDIO=ROOT/'songs'/'Predatory.mp3'
DEST=AUDIO.with_name('Aitsuki Nakuru - Predatory (Codex) [Afterimage].osu')
PACKAGE=ROOT/'Predatory 7K - Afterimage.osz'
BPM=185
OFFSET=768
M,B,S=96,24,6
def ms(t):
    return round(OFFSET+t*60000/(BPM*B))

# offset : key : length. The lead and its overhangs are scored before
# the other parts. On repeated words, the vocal keeps its original key.
LEAD={
 17:'14:2:2',18:'0:4:14',19:'14:3:2',
 20:'0:6:4 4:5:4 8:4:4 12:3:4',21:'0:2:8 12:3:4',
 22:'0:5:4 4:4:12',23:'14:2:2',24:'0:4:4 4:3:4 8:2:5',
 25:'0:5:7 8:4:5 14:3:2',26:'0:6:13',27:'12:4:4',
 28:'0:6:4 4:5:4 8:4:4 12:3:4',29:'0:2:7 12:4:4',
 30:'0:5:4 4:3:4 8:2:9',31:'14:2:2',
 32:'0:4:4 4:3:4 8:2:4 12:5:4',33:'0:6:6 8:3:3 11:4:3 14:5:2',
 34:'0:6:4 4:5:2 6:4:2 8:3:2 10:5:4 14:4:2',
 35:'0:6:4 4:5:4 8:4:5 14:2:2',36:'0:3:4 4:4:2 6:5:10',
 37:'12:2:3 15:3:1',38:'0:5:6 6:3:4 10:4:4 14:5:2',
 39:'0:4:4 4:3:4 8:5:4 12:7:4',40:'0:6:14',
 41:'8:2:2 10:4:2 12:5:4',42:'0:3:2 2:4:2 4:5:2 6:3:2 8:6:4 12:5:2 14:4:2',
 43:'0:6:4 4:5:2 6:4:2 8:6:4 12:5:3',
 44:'4:2:2 6:3:2 8:5:2 10:4:2 12:6:4',45:'0:5:4 4:4:2 6:3:5',
 46:'2:2:2 4:4:4 8:3:4 12:2:4',47:'0:5:4 4:4:4 8:6:4 12:5:4',48:'0:6:15',
 # Faster, syllabic passage. Pick out the rhymes, leave the consonants
 # to the interleaved drum part.
 78:'4:3:2 6:4:2 8:5:3 12:3:2 14:4:2',79:'2:6:2 4:5:2 6:3:2 8:4:5',
 80:'4:5:2 6:3:2 8:4:2 10:2:2 14:5:2',81:'2:4:2 4:6:2 6:5:2 8:3:5',
 82:'4:2:2 6:4:2 8:5:3 12:4:2 14:3:2',83:'2:5:2 4:6:2 6:4:2 8:5:4 12:2:2 14:3:2',
 84:'0:4:2 4:6:2 6:5:2 8:3:2 12:4:2 14:5:2',
 85:'0:6:2 2:3:2 6:4:2 8:5:3 11:3:2 14:2:3',
 86:'4:3:4 8:5:4 12:6:2 14:4:2',87:'0:5:4 4:6:2 6:4:2 8:3:5',
 88:'4:6:4 8:4:4 12:3:2 14:5:2',89:'0:4:4 4:3:2 6:5:2 8:6:4',
 90:'4:2:2 6:3:2 8:5:2 10:4:2 12:6:4',91:'0:4:3 4:5:2 6:3:2 8:4:3 12:2:2 14:3:2',
 92:'0:4:3 4:5:2 6:4:2 8:3:3 12:6:2 14:5:2',93:'0:4:2 2:5:2 4:3:4 8:5:2 10:4:2 12:2:4',
 # Broad legato and the held vowel at the second cut.
 94:'8:2:8',95:'0:4:8 8:6:6',96:'0:5:8 8:3:7',
 97:'0:2:8 8:4:8',98:'0:3:15',99:'12:4:4',
 100:'0:5:6 6:3:6 12:6:4',101:'0:7:8 8:5:8',102:'0:6:6 8:3:8',
 103:'0:5:12 12:3:4',104:'0:6:15',
 122:'0:3:8 8:6:4 12:5:6',123:'8:2:2 10:4:2 12:6:2 14:5:2',
 124:'0:4:4 4:7:2 6:5:2 8:4:4 12:6:2 14:5:2',
 125:'0:7:4 4:6:4 8:5:4 12:4:4',126:'0:3:10',
 127:'8:2:6',128:'0:3:8 8:5:8',129:'0:4:8 8:6:22',
 132:'0:5:6 6:3:6 12:6:6',133:'2:4:6 8:2:7',134:'0:5:8',
}
HOOK={
 0:'0:3:7 8:6:4 12:5:4',1:'0:3:4 8:4:2 10:5:2 12:6:4',
 2:'0:5:2 2:4:2 4:3:2 6:5:2 8:6:4 12:7:4',3:'0:6:6 12:2:2 14:4:2',
 4:'0:5:7 8:7:4 12:4:2 14:3:2',5:'0:5:4 4:6:3 8:2:2 10:3:2 12:5:4',
 6:'0:6:2 2:5:2 4:4:2 6:3:2 8:5:4 12:7:4',7:'0:6:8',
 8:'0:3:7 8:6:4 12:5:4',9:'0:3:4 8:4:2 10:5:2 12:6:4',
 10:'0:5:2 2:4:2 4:3:2 6:5:2 8:6:4 12:7:4',11:'0:6:6 12:3:2 14:4:2',
 12:'0:5:7 8:7:4 12:4:2 14:3:2',13:'0:5:4 4:6:3 8:2:2 10:3:2 12:5:4',
 14:'0:6:2 2:5:2 4:4:2 6:3:2 8:5:4 12:4:4',15:'0:3:12',
}
# Bass, synth and backing voice. Sustains travel across the hands.
BED={
 0:'0:2:12 0:5:19 0:7:8',1:'0:3:7 8:6:3',
 2:'0:2:6 6:5:4 12:3:7',3:'0:6:6 6:4:6 12:2:4',
 4:'0:5:12 6:2:8 12:6:7',5:'0:3:10 10:4:5',
 6:'0:6:6 6:3:4 12:5:7',7:'0:2:6 6:4:6 12:6:4',
 8:'0:3:12 6:6:8 12:2:4',9:'0:4:5 8:5:4',
 10:'0:1:6 6:6:4',11:'2:2:4 8:7:6',12:'0:6:3 3:3:3 8:1:4',
 13:'2:6:4 8:2:6',14:'0:7:6 6:3:4',15:'2:5:4 8:1:6',
 16:'0:2:6 6:7:6',17:'0:5:6',
 18:'0:7:8 8:2:7',19:'0:5:8 8:1:6',20:'0:1:10 12:7:4',
 21:'0:6:10',22:'0:2:9 8:6:7',23:'0:3:8 8:7:5',24:'0:6:10',
 25:'0:1:8 8:7:6',26:'0:2:11 6:1:7',27:'0:2:7 8:6:4',
 28:'0:2:9',29:'0:6:10',30:'0:7:12',31:'0:3:8 8:5:6',
 32:'0:1:12',33:'0:2:6',34:'0:2:7',35:'0:1:10',36:'6:2:9',
 37:'0:6:9',38:'0:1:8',39:'8:2:8',40:'0:3:12 8:1:6',
 41:'0:6:7',42:'0:7:9',43:'0:2:9',44:'0:1:8',45:'0:7:9',
 46:'0:6:10',47:'0:1:12',48:'0:2:12 6:4:10',
 66:'0:2:7 8:5:6',67:'0:6:7 8:3:6',69:'0:4:6',
 70:'0:2:6 8:6:4',71:'0:7:6 8:2:4',72:'0:5:6 8:1:4',
 73:'8:6:5',74:'0:3:6 8:7:4',75:'0:6:6 8:1:4',76:'0:2:6 8:5:4',
 78:'0:1:7',79:'8:7:6',80:'0:7:7',81:'8:1:6',
 82:'0:1:7',83:'8:7:6',84:'0:1:7',85:'8:7:6',
 86:'0:7:10',87:'8:1:6',88:'0:1:10',89:'8:7:6',
 90:'0:7:10',91:'8:1:6',92:'0:1:10',93:'8:7:7',
 94:'0:5:7 8:6:8',95:'0:1:12 8:3:7',96:'0:2:12 8:7:8',
 97:'0:6:12 8:1:12',98:'0:5:13 6:7:8',99:'0:2:10 8:6:7',
 100:'0:1:12',101:'0:2:12 8:4:8',102:'0:1:12 8:5:7',
 103:'0:2:12 6:7:10',104:'0:2:14 6:1:10',
 122:'0:7:10 8:2:9',123:'0:3:9',124:'0:2:10',125:'0:1:12',
 126:'0:6:7 7:2:8',127:'0:4:11 8:7:8',128:'0:6:10 8:1:7',
 129:'4:2:9 8:3:13',130:'0:1:6 4:4:9',131:'0:2:6 6:5:6',
 132:'0:1:7 8:7:7',133:'0:3:9 8:6:8',134:'0:2:9 8:4:5',
}
CHORDS=['0:1:10 8:4:7','0:7:7','0:1:8','0:3:7','0:2:9','0:1:7',
        '0:2:8','0:3:9 8:1:6','0:7:11 8:2:7','0:6:6','0:2:8',
        '0:3:7','0:1:10','0:2:7','0:1:8','0:7:10']
LAST=['0:7:7','8:2:8','8:3:7','0:1:9','8:6:7','8:7:7','8:1:7','0:2:7',
      '0:1:8','8:2:7','8:4:8','0:1:9','8:2:7','8:4:6','8:7:7','4:5:9']
for base in (50,106):
    for i,phrase in HOOK.items():
        LEAD[base+i]=phrase
        BED[base+i]=CHORDS[i]+(' '+LAST[i] if base==106 else '')

def read_part(part):
    for b,phrase in part.items():
        for item in phrase.split():
            slot,c,length=map(int,item.split(':'))
            yield b*M+slot*S,c,length*S

# Each character of a bar describes the attack widths of one beat.
# Rolls in the chopped lead have short, explicitly placed 32nd pickups.
BEATS={
 'a':'3020','b':'4120','c':'3031','d':'4121','e':'3131','f':'5121',
 'g':'4231','h':'5131','i':'4232','j':'5132','k':'3242','l':'5222',
 'm':'4132','n':'3132','o':'2222','p':'3123','q':'3232','r':'2132',
 's':'4030','t':'5221','u':'5122','v':'4141','w':'3142','x':'2323',
 'y':'2213','z':'3322','A':'5030','B':'3030','C':'4020','D':'5141',
 'E':'4223','F':'5232','G':'4242','H':'5231','I':'3233','J':'5142',
}
BARS={
 2: 'hcms dkgs tcem sngh  Hcmg ekgs tvmi',
 10:'Diko hkix Hpki jigq  Hkio jkmx Fpky',
 18:'Caba acbd dccb bace  ebca dabe cdda sbce',
 26:'sade bced decc bdce  fbad ebce degh mdpe',
 34:'hddv gbed fggi cbem  hdce egve hnmi cegi',
 42:'ghvn tegi dvmk hcem  smgi dhgm Fihn',
 50:'HImk gHkm JGvi Fiqp  HgmH ikgm Jkmv FqIx',
 58:'DikI ihgm Hgwv JiIp  HkIj mHGi Jwmi Fqig',
 66:'HnHm HmHi',
 70:'FmkI zoJq JkwI xpHi  HryG GnIi DisG kqIx',
 78:'sdgm ekgb fmhn skde  tggm epgi svgm gbdk',
 86:'hDmk vgmi Hgnk igmi  hvgi Eknm Dmkw Hqkg',
 94:'Acbf mbce shgi dbeh  hcbi egmi hvmi gcmh  Fbir hghk Jihg',
 106:'JIkG iHgm FkvI JiGq  HiwF ikGm JImG FqIx',
 114:'FIkI GHkm JkwG FIqz  JIkF whGI JwGI FqGI',
 122:'JihG mFgk FIwk DkGi  FqkI JkmH GJki jIkD',
}
# Through-composed hits. Each cell gives a sixteenth index, keys and an
# optional common duration. Vocal and bass ties have priority.
CUTS={
 0:'0/257',
 1:'0/3 4/25:3 8/16 10/37:3 12/25 13/46 14/13 15/57',
 9:'0/1346 2/25 3/7 4/136:1 5/25 8/257 9/36 10/14 11/37 12/246:1',
 17:'0/13567 1/24 2/36 3/17 4/24 5/36 6/124 7/357 8/146 10/25 11/37 12/46 14/257',
 49:'2/2:5 6/4:4 8/6:4 11/7:3 12/13 14/5',
 68:'0/13467:1 1/25 2/136 3/247 4/156:1 5/37 6/245 7/16 '
    '8/347 9/25 10/146 11/37 12/1256 13/34 14/1257 15/36',
 69:'0/4 2/25 4/36 8/1367 9/24 10/357 12/1234567:2',
 105:'2/2:6 6/4:5 8/6:5 11/7:3 12/13 14/5',
 130:'0/15 4/24 6/37:2 12/25 13/37 14/15 15/36',
 131:'0/24 5/16 6/35 8/27 10/46:1 12/13 13/26 15/47',
 132:'0/135 4/27:2 6/36 8/17 11/25 12/46 14/15:2',
 133:'0/37 2/14 6/25 8/26 12/35:2 14/17',
 134:'0/25 4/37 8/14 12/26 14/15',
 135:'0/36 3/12467 9/25 12/3 13/1467:3',
}
# One short extra flick at the crest of each high buzz.
FLICKS={12:(6,),16:(6,),70:(13,14),71:(10,11),72:(6,7),73:(4,5,6,7),
        74:(14,15),75:(6,7,10,11),76:(13,14),77:(10,11,12,13,14,15)}
# Points along each moving line, read left to right per beat.
ROUTES=('1357','6424','7531','2464','3625','4731','5263','1473',
        '2574','6315','3572','7425','2635','4316','7524','3146')
# Subdivision, width and sustain colour change independently.
def intensity(b):
    if b<10:return 0
    if b<18:return 2
    if b<34:return 0
    if b<50:return 1
    if b<66:return 2
    if b<70:return 1
    if b<78:return 3
    if b<94:return 2
    if b<106:return 1
    return 4

def layout():
    fixed=defaultdict(dict)
    for part in (LEAD,BED):
        for t,c,d in read_part(part):
            assert c not in fixed[t]
            fixed[t][c]=d
    widths={}
    for bar,seq in BARS.items():
        for i,word in enumerate(seq.split()):
            assert len(word)==4
            for j,w in enumerate(''.join(BEATS[k] for k in word)):
                t=(bar+i)*M+j*S
                if int(w):widths[t]=int(w)
    # Clear the quiet offbeats around the inhalations. Hit both hands
    # together on the next vowel. The second pass keeps the high answer.
    for bar in (51,53,59,61):
        t=bar*M
        widths.pop(t+7*S,None)
        widths[t+8*S]=5
        if bar in (51,59):widths[t+4*S]=5
    for bar,slots in FLICKS.items():
        for slot in slots:widths[bar*M+slot*S+3]=1
    for bar,sequence in CUTS.items():
        for spec in sequence.split():
            slot,word=spec.split('/')
            keys,_,length=word.partition(':')
            t=bar*M+int(slot)*S
            for c in map(int,keys):
                fixed[t].setdefault(c,int(length or 0)*S)
    # The sung resolves keep ringing across a hand change. Break the
    # alternating blocks into lifted notes before the next downbeat.
    for bar,slot,keys in (
        (65,3,'4'),(65,4,'256'),(65,6,'26'),(65,7,'15'),(99,15,'3'),(121,3,'1'),
        (121,5,'24'),(121,6,'16'),(121,7,'2'),(121,8,'14'),
        (126,5,'7'),(128,13,'3'),(129,5,'7'),
    ):
        t=bar*M+slot*S
        for c in map(int,keys):fixed[t].setdefault(c,0)
        widths[t]=len(keys)
    for t in fixed:widths[t]=max(widths.get(t,0),len(fixed[t]))
    assert {t//M for t in widths}==set(range(136))
    return fixed,widths

def attacks(fixed,widths):
    reserved=defaultdict(set)
    for t,row in fixed.items():
        for c,d in row.items():
            for u in range(t-11,t+max(12,d+3)):
                if u!=t:reserved[u].add(c)
    rows={}
    last=[-999]*8
    recent=[]
    for t in sorted(widths):
        b=t//M
        must=set(fixed.get(t,{}))
        assert not must&reserved[t],(b,t%M,must&reserved[t])
        assert all(t-last[c]>=12 for c in must)
        route=ROUTES[b%len(ROUTES)]
        pos=int(route[t//B%4])
        direction=1 if route[0]<route[2] else -1
        focus=1+(pos-1+direction*(t%B//6)*2)%7
        # Keep the last used shapes moving, including concealed eighths
        # in otherwise different chords.
        def run(c):
            for n in range(1,10):
                if c not in rows.get(t-12*n,()):return n-1
            return 9
        free=[c for c in range(1,8) if c not in must|reserved[t]
              and t-last[c]>=12 and run(c)<(4 if c==1 else 5) and not (run(c)>=3 and c in fixed.get(t+12,{}))]
        need=min(len(free),max(0,widths[t]-len(must)))
        if not must and not need:
            free=[c for c in range(1,8) if c not in reserved[t] and t-last[c]>=12]
            need=1
        def cost(keys):
            shape=must.union(keys)
            score=0
            for c in keys:
                score+=abs(focus-c)*.47+sum(c in r for r in recent[-12:])*.65
                score+=max(0,run(c)-1)*1.45-min(40,t-last[c])*.055
                if b in (66,67) and t%B==0 and c in (2,5):score-=2
            if len(shape)>1:
                score+=abs(sum(c<4 for c in shape)-sum(c>4 for c in shape))*1.2
                score-=(max(shape)-min(shape))*.4
                if {1,4,7}<=shape:score+=2.4
            if shape in recent[-4:]:score+=3.2
            return score
        # Leave at least one usable finger for each of the next attacks,
        # especially a falling 32nd between two large chord accents.
        def reachable(keys):
            busy=must.union(keys)
            for u in range(t+3,t+12,3):
                if u not in widths or u in fixed:continue
                choices=[c for c in range(1,8) if c not in busy and c not in reserved[u]
                         and u-last[c]>=12]
                if not choices:return False
                if len(choices)==1:busy.add(choices[0])
            return True
        options=[]
        for count in range(need,-1,-1):
            if not count and not must:break
            options=[x for x in combinations(free,count) if reachable(x)]
            if options:break
        selected=min(options,key=cost) if options else tuple(free[:need])
        row=must.union(selected)
        assert row,(b,t%M,'missing attack')
        rows[t]=row
        for c in row:last[c]=t
        recent.append(row)
    return rows

# Each beat has its own release order. A sustained chord can pass a
# finger to the other hand without the two sides releasing together.
GATES=(9,6,12,9,18,6,9,15,12,6,9,12,6,15,9,18)
RATES=(48,59,65,56,77)
def compose(score=None,gate_rate=None):
    fixed,widths=layout() if score is None else score
    rows=attacks(fixed,widths)
    out=[]
    nxt=[10**6]*8
    for t in sorted(rows,reverse=True):
        b=t//M
        level=intensity(b)
        group=sorted(rows[t],reverse=(t//B+b)%2==0)
        extra=[c for c in group if c not in fixed.get(t,{})]
        phase=(t//3*17+b*23+(t//B)*13)%100
        rate=RATES[level]+(9 if t%B==0 else -5)
        if 50<=b<66:
            rate+=(10,3,6,4,12,4,7,8)[(b-50)%8]
        if 70<=b<78:
            rate+=14 if t%B==0 else 0
        # Short chopped phrases interleave with legato answers. The
        # last two beats of the machine-gun run are dry on purpose.
        if 10<=b<17 or 70<=b<78:
            rate+=(21,-16,16,-20)[(b-2)%4]
            if b==77 and t%M>=48:rate=15
        elif 18<=b<49 or 94<=b<105:
            rate+=(18,-18,12,-12)[(b-2)%4]
        elif 50<=b<66 or 106<=b<130:
            rate+=(10,-9,8,-3)[(b-50)%4]
        elif 78<=b<94:
            rate+=(14,-14,16,-13)[(b-2)%4]
        if gate_rate is not None:rate=gate_rate(t,rate)
        count=(min(98,rate)*len(extra)+phase)//100
        start=(t//6+b)%max(1,len(extra))
        held=(extra[start:]+extra[:start])[:count]
        for i,c in enumerate(group):
            gap=nxt[c]-t
            if c in fixed.get(t,{}):
                d=fixed[t][c]
                assert d+3<=gap,(b,t%M,c,d,gap)
            elif c in held:
                d=min(gap-3,GATES[(b+t//6+i*3)%16])
                if gap==12 and rate<65 and (b+t//6+i)%4==1:d=6
                if b in (8,16,48,104,129):d=min(d,(b+1)*M-t)
            else:d=0
            out.append((t,c,d))
            nxt[c]=t
    return sorted(out)

# Inherited points control sample volume and kiai only.
CUES={0:16,2:18,9:14,10:19,18:14,34:16,49:11,50:19,66:17,69:14,
      70:20,78:17,94:14,105:11,106:19,122:20,130:12,135:16}
def render(notes,version='Afterimage',volumes=None):
    raw=f"""osu file format v14

[General]
AudioFilename: {AUDIO.name}
AudioLeadIn: 0
PreviewTime: {ms(49*M)}
Countdown: 0
SampleSet: Soft
Mode: 3
WidescreenStoryboard: 0

[Editor]
Bookmarks: {','.join(str(ms(b*M)) for b in CUES)}
DistanceSpacing: 1
BeatDivisor: 4
GridSize: 4
TimelineZoom: 1.5

[Metadata]
Title:Predatory
TitleUnicode:Predatory
Artist:Aitsuki Nakuru
ArtistUnicode:藍月なくる
Creator:Codex
Version:{version}
Source:
Tags:7K LN wotaku Nakuru Aitsuki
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
        kiai=int(b in (10,50,66,70,106,122))
        raw+=f'{ms(b*M)},{-100 if b else 60000/BPM},4,2,0,{volume},{int(not b)},{kiai}\n'
    raw+='\n[HitObjects]\n'
    for t,c,d in notes:
        x=int((c-.5)*512/7)
        tail=f'{ms(t+d)}:' if d else ''
        volume=volumes.get(t,0) if volumes else 0
        raw+=f'{x},192,{ms(t)},{128 if d else 1},0,{tail}0:0:0:{volume}:\n'
    return raw.replace('\n','\r\n').encode('utf8')

def build():
    DEST.write_bytes(render(compose()))
    with ZipFile(PACKAGE,'w',ZIP_DEFLATED) as z:
        for item in (DEST,AUDIO):z.write(item,item.name)

if __name__=='__main__':
    build()
