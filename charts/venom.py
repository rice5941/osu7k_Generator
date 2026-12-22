"""Kill Them All [Venom]. 24 ticks per beat. Bar 0 follows the two bells."""
from collections import defaultdict
from itertools import combinations
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
AUDIO = ROOT / 'songs' / 'キルゼムオール.mp3'
DEST = AUDIO.with_name('lapix feat. Aitsuki Nakuru - Kill Them All (Codex) [Venom].osu')
PACKAGE = ROOT / 'Kill Them All 7K - Venom.osz'
M, B, S = 96, 24, 6
FAST = 60000 / 206
SLOW = 60000 / 130
# Matching transients in the slowing hit sample. Group into bars of 4,4,2,1,1 hits.
BRAKE = (80305, 80604, 80929, 81285, 81677, 82117, 82613, 83185,
         83857, 84675, 85719, 87165, 89041)
ANCHORS = {68:0, 69:4, 70:8, 71:10, 72:11, 73:12}

def ms(t):
    if t < 68*M:
        return round(1082 + FAST*t/B)
    if t < 73*M:
        b, r = divmod(t,M)
        stride = M//(ANCHORS[b+1]-ANCHORS[b])
        i = ANCHORS[b]+r//stride
        return round(BRAKE[i]+(BRAKE[i+1]-BRAKE[i])*(r%stride)/stride)
    if t < 86*M:
        return round(89041 + SLOW*(t-73*M)/B)
    return round(113041 + FAST*(t-86*M)/B)

# Sparse vocal score and independent upper voices. slot:key:duration in 16ths.
# The same syllabic pickup can have a different sustained partner on its return.
LEAD = {
 -1:'8:5:7 12:3:3',
 0:'0:2:14 4:6:4 8:5:4 12:4:4',1:'0:3:12 6:7:4 10:5:4 14:4:3',
 2:'0:1:11 4:6:4 8:5:3 14:2:26 14:6:22',3:'8:4:6',
 4:'0:5:7 8:3:4',
 5:'0:7:8 8:4:6',6:'0:7:6 8:2:7',7:'0:1:8 8:4:6',
 8:'0:1:6 8:6:6',9:'0:7:7 8:4:3',10:'0:2:4 8:6:4 14:3:15 14:5:12',
 11:'4:7:6',12:'0:6:6 8:2:4 14:5:3',
 # Alternating quoted voices and the retort in the drum cut.
 13:'0:7:4 4:3:2 6:4:6 12:5:4',14:'0:6:2 2:5:6 8:4:2 10:3:4 14:2:3',
 15:'0:1:4 4:5:4 8:4:5 14:6:4',16:'2:7:4 6:5:4 10:4:5 14:2:2',
 17:'0:3:3 4:6:6 10:5:4 14:4:2',18:'0:5:4 4:3:6 10:4:4 14:6:4',
 19:'0:7:4 2:5:3 8:2:2 10:3:2 12:4:3',20:'0:5:3 4:6:3 8:7:4 12:3:4',
 21:'0:6:6 6:5:4 10:4:2 12:3:4',22:'0:4:3 4:5:4 8:3:3 12:2:4',
 23:'0:6:6 6:5:4 10:4:2 12:3:4',24:'0:2:4 4:6:5 10:5:2 14:3:4',
 25:'2:4:4 6:6:4 12:2:4',26:'0:3:4 4:6:6 10:5:4 14:4:2',
 27:'0:5:11 4:2:6 12:7:4',28:'0:6:4 4:4:4 8:5:4',
 29:'0:2:3 4:4:4 8:6:4',30:'0:3:4 4:6:4 8:5:4 12:4:4',
 31:'0:7:7 0:3:5 8:2:7',32:'0:6:8 8:4:4',
 33:'0:2:6',34:'0:7:6',35:'8:3:6',
 36:'0:2:3 4:3:3 8:5:3 12:6:3',37:'0:5:3 4:4:3 8:3:3 12:2:3',
 38:'0:3:4 4:5:4 8:4:4 12:6:4',39:'0:5:4 0:2:4',
 # First chorus. Long vowels leave a free hand for the instrumental answer.
 40:'0:3:4 4:5:4 8:6:5 14:4:2',41:'0:6:6 6:5:3 10:3:4 14:4:3',
 42:'2:5:3 6:4:3 10:6:4 14:7:6',43:'0:3:4 8:2:4 12:4:4',
 44:'0:3:4 4:5:4 8:4:6 14:2:3',45:'0:6:3 4:5:3 8:3:6 14:4:2',
 46:'0:2:4 4:4:4 8:6:4 12:5:4',47:'0:6:6 0:2:5 8:4:4 12:3:4',
 48:'0:4:4 4:5:4 8:6:6 14:4:2',49:'0:6:4 4:5:4 8:3:6 14:4:2',
 50:'0:5:5 6:6:4 10:4:3 14:7:6',51:'0:3:4 6:5:4 10:4:3 14:6:3',
 52:'0:7:3 4:5:3 8:4:4 12:3:3',53:'0:2:4 4:4:4 8:3:4 12:2:19',
 54:'0:6:13 8:4:5',55:'4:5:4 8:3:4 12:6:4',
 56:'0:4:4 4:2:4 8:5:5 14:3:3',57:'0:6:5 6:4:4 10:3:5',
 58:'0:3:3 4:5:3 8:4:4 12:2:6',59:'0:6:4 4:5:4 8:7:7',
 60:'0:3:4 4:5:4 8:4:4 12:6:4',61:'0:5:4 4:7:4 8:4:5 14:6:3',
 62:'0:3:4 4:5:4 8:4:3 12:2:4',63:'0:4:3 4:3:4 8:2:17 12:6:12',
 64:'0:4:6',65:'0:5:3 4:3:3 8:6:4',
 # A sustained pitch survives the progressively wider gaps between impacts.
 68:'0:2:13 8:6:16',69:'0:4:13 8:1:12',
 70:'0:6:31 8:3:18',71:'0:1:15',72:'0:2:15 0:5:13 4:7:9',
 73:'0:1:14 0:6:10 8:4:6',74:'0:7:8 4:2:9',
 # 130 BPM. The repeated consonants here are intentionally dry.
 75:'0:3:3 4:5:3 7:4:4 12:2:3',76:'0:6:3 4:5:2 6:3:4 12:4:3',
 77:'0:5:4 6:3:3 10:4:3',78:'0:6:6 6:4:2 10:3:3 14:2:2',
 79:'0:5:3 4:4:3 8:2:4',80:'0:3:3 4:5:4 10:4:4',
 81:'0:5:3 4:6:3 8:3:4 12:2:3',82:'0:4:3 4:6:4 8:5:4 12:3:3',
 83:'0:3:3 4:4:4 8:6:4 12:5:3',84:'0:7:4 4:5:4 8:6:3 12:3:4',
 85:'0:2:3 4:5:3 8:4:2 10:6:2 12:3:3',
 86:'0:3:25 0:6:20 8:1:12',87:'8:4:4 12:2:4',
 88:'0:5:5 0:7:4',89:'8:3:4 12:5:4',
 # The reprise opens a cappella. Keep the upper and lower parts separate.
 90:'0:3:4 0:6:8 4:4:4 8:5:5 8:2:6 14:7:2',
 91:'0:6:6 0:3:6 6:5:4 8:1:6 12:4:4',
 92:'0:3:3 0:6:6 4:4:4 8:5:4 8:2:4 12:7:6',
 93:'0:3:5 4:6:6 10:4:5 12:1:4',
 94:'0:5:7 4:2:4 8:4:4 12:3:4',95:'0:7:7 0:4:6 8:6:5 14:3:3',
 96:'0:5:5 6:4:4 10:6:11 12:2:8',97:'0:4:6',
 112:'0:6:4 4:4:3 8:3:3 12:5:4',113:'0:2:3 4:5:4 8:6:4 12:4:4',
 114:'0:6:6 6:4:4 10:3:3 14:5:4',
 115:'0:7:4 6:6:3 10:4:3 14:2:19',116:'0:6:15 8:4:6',
 117:'0:3:5 4:5:5 10:7:21 12:2:16',118:'0:4:9',
 119:'0:6:9 0:3:8 12:4:3',120:'0:5:3 4:6:3 8:4:4 12:3:3',
 121:'0:2:3 4:4:3 8:5:3 12:3:3',122:'0:6:25 0:2:22 4:4:14',
 123:'8:5:4',124:'8:3:21 8:7:16',125:'0:1:13 8:5:9',126:'0:2:30 0:6:27 6:4:20',
}

# Each symbol gives the desired attack widths for one beat. Entirely silent
# beats and short fills are part of the score, independent of LN density.
BEATS = dict(zip('-abcdefghijklmnopqrstuvwxy',
  '0000 1000 2000 3000 4000 5000 1010 2010 2020 3020 4020 4030 2111 2121 3121 3131 4131 4231 4232 5232 4242 5242 3232 2222 4111 3111'.split()))
BARS = {
 0:'cgih hghg iigw d-b- hglw',
 5:'rqpp rnqw qrrp rqrw swrr',
 10:'chbi e-a- glgf',
 13:'jhig igih jhig ihiw jhih jgih if-f',
 20:'jhik',
 21:'kind pjoj qinj pji- pqno ppqo qppq qpob qnoa qrpp rmgf',
 32:'---- ---- ---- ----',
 36:'hihi higf iggg b--h',
 40:'somo qpop qopp rpql soqv ppop qnom rpow',
 48:'somo rpoq qopq rrql soro rqmv rwrw qpor',
 56:'sorp rpoq rqor srow rqrp sqqo sqrs rqiw',
 64:'dga- cccw swrq rsqw',
 68:'dddd dddd e-d- e--- e---',
 73:'jphm nigf',
 75:'qgmg phol sqpp rqrv sqsv rtrq sqsq stvv stsr tqsv srrw',
 86:'jgjg khki dah- b-fg',
 90:'chig ihih hghi iggh rnom qrnv qpf- g--h',
 98:'sopr sqqr rroq srqw strq sqpv srrt qspr',
 106:'tqrp srqs stpr srqw srrp strq uqrr tssr',
 114:'upvr rghg twrs qtsv strq srqw srpo chig',
 122:'ehjg hgb- --dh kmhg dih-',
}
# Exact flourishes and call/response shapes. Slot offsets are in sixteenths.
FIGURES = [
 (2,10,'1 2 3 4 2567'), (4,12,'13 24 35 46'),
 (5,9,'12 56 23 67 12 56'), (6,1,'46 35 24 35 46'),
 (7,9,'67 23 56 12 67 23'), (8,1,'24 35 46 57 46'),
 (9,9,'17 26 35 4 35 26 17'),
 (16,12,'13 57 12 67'), (19,8,'12 6 35 7 24 5 13 67'),
 (22,9,'67 1 56 23 67 13 45'), (26,1,'12 57 14 67 23'),
 (28,5,'13 6 12 5 23 7'), (30,9,'67 12 67 234'),
 (39,12,'13 24 35 46'),
 (41,9,'67 23 56 12 67'), (43,1,'6 5 4 2'),
 (46,9,'12 57 23 45 13'), (47,9,'67 12 56 23 67 12 56'),
 (49,1,'12 57 23 45 12'), (51,7,'1 2 3 4'),
 (54,1,'1 3 4 5 4 3 1'), (55,0,'17 26 35 4 35'),
 (58,5,'13 67 2 46 3 57 1 2'), (59,9,'14 25 36 25 14'),
 (62,5,'67 23 67 124 56'), (63,1,'57 26 15 34'),
 (65,12,'13 24 35 46'), (66,0,'1357 24 35 46 157 46 35 24'),
 (66,9,'67 123 56 234 67 123'), (67,1,'17 26 35 4 35 26 17'),
 (67,9,'12 567 23 456 12 567'),
 (73,5,'2 3 5 4 3 2 1'),
 (76,9,'12 57 3 46 2 57 13'), (78,9,'15 36 47 5 16 24 37'),
 (81,9,'57 12 56 23 67 13'), (84,9,'13 24 57 13 56 12 67'),
 (85,1,'67 13 46 25 67 13'), (95,9,'13 24 35 24 13'),
 (97,12,'47 36 25 13'),
 (101,9,'12 46 13 57 13 26 57'), (104,1,'1 5 4 3 4 5 1'),
 (105,0,'17 26 35 4 35'), (108,5,'57 12 6 24 5 13 7 6'),
 (109,9,'47 36 25 36 47'), (112,9,'12 67 124 56 123 67'),
 (113,9,'17 25 36 47 35 26 57'),
 (116,1,'13 45 1 57 3 45 1'), (118,1,'13 56 1 6 3 5 13 56 1 45 3 67 23 56'),
 (119,9,'1 2 3 4 57 26 13'), (120,9,'567 12 56 123 67 12'),
]
# Triplets in the processed vocal response. The last two beats fall away.
TRIPLETS = [
 '13457 26 35 147 25 36 1457 26 35 146 257 36',
 '1257 346 25 147 236 45 1237 456 23 567 124 56',
 '1347 256 37 145 236 47 1356 24 357 124 56 23',
 '1567 234 57 123 456 27',
]
# At 130 the snare and clipped rap share one changing finger for two successive
# sixteenths. The second attack catches a hold (shield) when the lane clears.
JACKS = { (77,8):'136 146 245 257 357', (79,0):'157 125 236 346 457',
          (80,8):'235 357 467 246 124', (82,0):'146 346 235 125 157',
          (83,8):'146 245 357 367 246' }
CUES = {-1:13,0:15,3:13,5:19,10:15,13:14,19:15,21:17,25:18,32:19,
        36:14,40:17,48:18,56:19,64:13,66:20,68:19,69:18,70:18,71:18,
        72:18,73:16,75:15,77:17,79:18,83:19,86:16,88:13,90:12,94:15,
        98:18,106:19,114:20,116:19,120:18,122:14,124:16}

def plan():
    widths={}
    for bar,words in BARS.items():
        for j,word in enumerate(words.split()):
            assert len(word)==4
            for i,ch in enumerate(''.join(BEATS[k] for k in word)):
                if int(ch):widths[(bar+j)*M+i*S]=int(ch)
    # Tailored cut-offs, the two isolated kicks and the final laugh.
    for b,word in {
      2:'3020202020101040',3:'0000000020000000',10:'4030200040303240',11:'0000200000000000',12:'2010212120101020',
      19:'3010200020202020',20:'4030403040304030',
      24:'4131403041300010',28:'4231413141300000',29:'4131313141300000',
      31:'5231403020002000',39:'4000000000002122',
      64:'5030100000000100',65:'3000300040202222',
      74:'3120202020101010',88:'5000200040000000',89:'4000000020002000',
      96:'5241421000202010',97:'3000200000002122',
      115:'5130202010200020',121:'4010202030202010',
      122:'5010201020102010',123:'3010202020100000',
      124:'0000000050001020',125:'3020202002002001',126:'3020002000100000',
    }.items():
        for i,ch in enumerate(word):
            t=b*M+i*S
            if ch=='0':widths.pop(t,None)
            else:widths[t]=int(ch)
    lead=defaultdict(dict)
    for b,seq in LEAD.items():
        for token in seq.split():
            i,c,d=map(int,token.split(':'))
            lead[b*M+i*S][c]=d*S
            if 48<=b<=61:
                lead[(b+50)*M+i*S][8-c]=d*S
    for b,i,c,d in [(98,0,1,8),(99,8,7,6),(100,4,1,6),(102,0,6,7),
                     (103,10,7,16),(106,0,1,7),(107,6,7,7),(109,4,6,6),
                     (110,0,7,6),(111,0,6,6),(113,0,7,7),(114,0,1,6)]:
        lead[b*M+i*S][c]=d*S
    for t,row in lead.items():
        widths[t]=max(widths.get(t,0),len(row))
    shapes={}
    def figure(t,line,step=S):
        for j,word in enumerate(line.split()):
            u=t+j*step
            shapes[u]=set(map(int,word))
            widths[u]=len(word)
    for b,i,line in FIGURES:figure(b*M+i*S,line)
    for b,line in enumerate(TRIPLETS,32):figure(b*M,line,8)
    for (b,i),line in JACKS.items():figure(b*M+i*S,line)
    return widths,lead,shapes

def rows_for(widths,lead,shapes):
    blocked=defaultdict(set)
    for t,row in lead.items():
        for c,d in row.items():
            for u in range(t-11,t+d+3):
                if u!=t:blocked[u].add(c)
    rows={}
    prev=[-999]*8
    jack={b*M+(i+j)*S for (b,i),line in JACKS.items() for j in range(1,len(line.split()))}
    recent=[]
    times=sorted(widths)
    for idx,t in enumerate(times):
        a=t//M
        must=set(lead.get(t,{}))
        assert not must&blocked[t], (a,t%M,must&blocked[t])
        goal=shapes.get(t,set())
        upcoming=shapes.get(t+6,set())
        def chain(c):
            for n in range(1,8):
                if c not in rows.get(t-12*n,()):return n-1
            return 7
        runs=[0]+[chain(c) for c in range(1,8)]
        free=[c for c in range(1,8) if c not in blocked[t]|must
              and (t-prev[c]>=12 or (t in jack and c in goal and prev[c]==t-6
                                     and c not in rows.get(t-12,())))]
        safe=[c for c in free if runs[c]<4 and not
              (runs[c]>=3 and c in lead.get(t+12,{}))]
        if safe or must:free=safe
        # Leave room for the next attack, including the first note of a figure.
        ahead=times[idx+1] if idx+1<len(times) else t+96
        avail={c for c in range(1,8) if c not in blocked[ahead] and ahead-prev[c]>=12}
        need=min(len(free),max(0,widths[t]-len(must)))
        if ahead-t<12 and ahead not in lead and avail<=set(free)|must:
            need=min(need,len(free)-1)
        focus=1+((t//6*3+a*2+t//24)*(1 if a%4<2 else -1))%7
        def cost(group):
            keys=must.union(group)
            score=0
            for c in group:
                score+=.28*abs(c-focus)+.63*sum(c in s for s in recent[-12:])-.04*min(t-prev[c],48)
                score+=max(0,runs[c]-1)*1.8
                if runs[c]>=4 or (runs[c]>=3 and c in lead.get(t+12,{})):score+=45
                if c in goal:score-=18
                if c in upcoming and c not in goal:score+=12
            if len(keys)>1:
                score+=abs(sum(c<4 for c in keys)-sum(c>4 for c in keys))*.88
                score-=(max(keys)-min(keys))*.35
                if {1,4,7}<=keys:score+=2
            if keys in recent[-4:]:score+=3
            if ahead-t<12 and ahead not in lead:
                left=avail-keys
                if not left:score+=1000
                score+=max(0,widths[ahead]-len(left))*1.5
            return score
        options=combinations(free,max(0,need))
        chosen=must.union(min(options,key=cost))
        assert chosen,(t//M,t%M,'no finger')
        rows[t]=chosen
        recent.append(chosen)
        for c in chosen:prev[c]=t
    return rows

def sustain(b):
    if b<5:return 50
    if b<13:return 55
    if b<21:return 65
    if b<32:return 68
    if b<36:return 62
    if b<40:return 55
    if b<64:return 72
    if b<68:return 62
    if b<75:return 80
    if b<86:return 62
    if b<98:return 70
    if b<122:return 77
    return 58

def compose():
    widths,lead,shapes=plan()
    rows=rows_for(widths,lead,shapes)
    out=[]
    nxt=[100000]*8
    for t in sorted(rows,reverse=True):
        b=t//M
        extra=sorted(rows[t]-set(lead.get(t,{})),reverse=(b+t//12)%2==0)
        rate=sustain(b)+(11 if t%B==0 else -5)+(10,-8,7,-9)[b%4]
        if t in shapes:rate-=12
        count=(len(extra)*max(0,min(98,rate))+(t//3*31+b*17)%100)//100
        for i,c in enumerate(sorted(rows[t])):
            gap=nxt[c]-t
            if c in lead.get(t,{}):
                d=lead[t][c]
                assert d+3<=gap,(b,t%M,c,d,gap)
            elif c in extra[:count] and gap>=12:
                target=(9,15,6,9,12,18,9,12,6,15,12,9,18,6,12,9)[(t//6+b+i*3)%16]
                d=min(gap-(4 if b<68 or b>=86 else 3),target)
                if b in (11,19,24,28,29,35,39,64,88,89,97,115,123,126):d=min(d,6)
            else:d=0
            out.append((t,c,d))
            nxt[c]=t
    return sorted(out)

def render(notes):
    marks=','.join(str(ms(b*M)) for b in CUES if b>=0)
    raw=f"""osu file format v14

[General]
AudioFilename: {AUDIO.name}
AudioLeadIn: 0
PreviewTime: {ms(40*M)}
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
Title:Kill Them All
TitleUnicode:キルゼムオール
Artist:lapix feat. Aitsuki Nakuru
ArtistUnicode:lapix feat. 藍月なくる
Creator:Codex
Version:Venom
Source:
Tags:7K LN MEGAREX Genexx Nova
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
    # Compensate BPM changes with inherited SV, keeping note travel predictable.
    for b,volume in CUES.items():
        time=ms(b*M if b>=0 else -48)
        kiai=int(b in (5,32,40,48,56,66,79,83,98,106,114,116,120))
        beat=SLOW if 73<=b<86 else FAST
        if 68<=b<73:beat=(ms((b+1)*M)-time)/4
        if b in (-1,0,86) or b in ANCHORS:
            raw+=f'{time},{beat},{2 if b<0 else 4},2,0,{volume},1,{kiai}\n'
            if beat==FAST:continue
        raw+=f'{time},{-100*FAST/beat:.8f},4,2,0,{volume},0,{kiai}\n'
    raw+='\n[HitObjects]\n'
    for t,c,d in notes:
        x=int((c-.5)*512/7)
        tail=f'{ms(t+d)}:' if d else ''
        raw+=f'{x},192,{ms(t)},{128 if d else 1},0,{tail}0:0:0:0:\n'
    return raw.replace('\n','\r\n').encode('utf8')

def build():
    DEST.write_bytes(render(compose()))
    with ZipFile(PACKAGE,'w',ZIP_DEFLATED) as z:
        for path in (DEST,AUDIO):z.write(path,path.name)

if __name__=='__main__':build()
