"""Nautical Star / Guiding Light. Hand-scored beat cells, at 32 ticks/bar.
Each cell has four 16ths. Digits are columns, / splits a 16th into 32nds.
Capital letters mirror the fingering. A held voice takes priority over backing.
"""
from collections import defaultdict, Counter
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]
BPM = 182
OFFSET = 1390
TITLE = 'La priere - Nautical Star (Codex) [Guiding Light]'
def ms(t):
    return round(OFFSET + t * 60000 / BPM / 8)

# Spaces between subdivisions, one letter per beat. Variants with a common
# accent have different exits to lead into the next hand.
cells = {
    # bell or voice and light accompaniment
    'a':'15 - 6 -', 'b':'24 - 57 -', 'c':'136 - 25 -', 'd':'147 - 36 5',
    'e':'13 5 27 -', 'f':'246 - 15 3', 'g':'1357 - 246 -','h':'126 4 357 -',
    'i':'136 5 24 7','j':'156 - 234 7','k':'145 2 36 47','l':'1357 2 46 3',
    # paired 16th stream / staggered thumb
    'm':'1367 25 14 36','n':'1457 36 25 47','o':'1246 37 15 26','p':'1356 24 57 13',
    'q':'146 25 37 24','r':'357 14 26 35','s':'125 36 47 25','t':'2467 13 45 27',
    'u':'1257 46 23 56','v':'1346 25 17 34','w':'1357 246 15 36','x':'12467 35 26 14',
    'y':'1357 26 145 37','z':'1467 23 456 27',
    # high strings: a rolled approach, or a sweep to a common release
    '0':'1357 2/4 6/3 5/1', '1':'246 1/3 5/7 4/2',
    '2':'1267 3/5 4/2 6/7', '3':'1346 2/5 37 46',
    '4':'1257 36 4/2 5/1', '5':'1357 2/6 14 3/5',
    '6':'1467 25 3/1 6/4', '7':'135 2/4 6/7 5/3',
    '8':'1357 246 1357 246','9':'1267 345 1267 345',
    # syncopated bass, double-time guitars, response figures
    '!':'1357 4 26 137','?':'246 15 37 1246','+':'12567 34 256 137',
    '*':'14567 23 4567 23','~':'136 25 347 16','=':'1357 246 135 467',
    '<':'123 46 57 34','>':'567 24 13 45',':':'12457 36 157 24',
    '[':'1235 67 24 36',']':'3567 12 46 25','%':'1457 236 47 125',
    '_':'- - - -','-':'14 - - -','.':'5 - 2 -',
}
# Touch per beat: t tap, b light, c clipped, s stream, h handover,
# l legato, w accumulating chord, i inverse, g chord gate.
score = {}
def phrase(at, patterns, touch):
    for j, pat in enumerate(patterns.split()):
        assert len(pat)==4 and at+j not in score, (at,j,pat)
        art = touch.split()[j % len(touch.split())]
        assert len(art) in (1,4)
        score[at+j] = (pat,art*4 if len(art)==1 else art)

# First bells alternate high and low, then the voices converge.
phrase(0, 'aAaA aAbB cBaA bAcB d-.. .--_ -___','t b b b l b t')
# The first instrumental riff is quoted at the two turnarounds and the coda.
phrase(7, 'mQ3n vR0k Mq3N vR4! mQ3n vR0L xT5w','hssg shwc hhsg shwc glsg shwh ihwg')
phrase(14,'c.E! gG..','lttg gcbt')
# Verse 1. The 3+3+3+3 bass at 18 is written separately.
phrase(16,'cBeD fA.c ebCd gG.a CbEd FA.C hDcE iJlK','lbbc cbbl tbbc gcbb blbc clbl hccb shcg')
phrase(24,'q!Kh mD?f Q!kH oD?I s!Jh mE?K v!~3','cghc hscc cghc hscs hlhc csgh chsw')
phrase(31,'gJcH lBcD CkFj gIhC dLfJ HcEi cJfK iHkL','gbhc lbcl chcl gshc')
phrase(39,'mIqH nKjR tLsJ vQ4K','hshc ghcl gssl hhwh')
phrase(43,'g.-. c.a. b.-. gGgG','lbtb lbbb lbtb cccg')
# Pre-chorus, first swell
phrase(47,'oUqM uSnR 2s4T lHqG OuQm UsNr 5Q6V wYz+','ghhl lhsh wswg cclg ihhl lhsh wswg hhii')
phrase(55,'c-dK','ctbl')
# Three chorus texts share a contour but have distinct subdivisions and gates.
phrase(56,'wQrY mN5u xTrM qV0! yUsP nR4X gGgD 3n2w','lhsh hhwh issh shwg ghlh hswi gggc whwh')
phrase(64,'WqRy Mn5U XtRm qV6s mQpT uNlR tQ4v 0S3Y','lssh hhwh issh shwl hshg lghc hswh wswi')
phrase(72,'yR~w mN5Y +qg_ -cJw','hhsg glwh ihct tclh')
phrase(76,'xTmP uN2R mQ3n vR0k Mq3N vR4! lK.c gHgB','llsh hhws hssg shwc hhsg shwg hstb cgcg')
# Second verse, thinner entrances and a more articulated crescendo.
phrase(84,'aCBd eAbC aCBd EAjF cDiH eKlF hDeI gHlQ','bbcl tbbc bbcl cbhc lhsc chgc cbls ghgs')
phrase(92,'gKiH mFqJ gkIh MfQj lRiT nQhL xT~3','gcsh hlsc gcsh hlsc gssh hhcg ghhw')
phrase(99,'tYqV mQoR xT2n 5S4! TyQv MqOr Xt2N 0S6+','ghhl lhsh iswh wswh ghhl lhsh iswh wswi')
phrase(107,'gHjY','gccl')
phrase(108,'y~qW nR6m tXrN sP5? Y~Qw Nr6M tX2q 0S4x','lhsh hhwh hish shwg lhsh hhwh hiws wswi')
phrase(116,'wTqY oM3x xRnU 2s4! [Q]r yN5w +~gG gGjw','lhsh hhwi ihsh wswg ghlg hhwi ihgc cglh')
# Big sustained note then synth lead and a straight four-on-the-floor section.
phrase(124,'xQpM uN2R 3q6W tS5! XqPm Un2r 3Q6w tS5+','llsh hhws wswg hswh llsh hhws wswg hswi')
phrase(132,'[0]1 mN4! ]0[1 Mn6? 3Q2W 5n4Y 0S8g gG3+','gwgw hswh gwgw hswh wswi whwh wsig ggwi')
phrase(140,'mQnR tUsV MqNr TuSv yQxR vS3U oT2X 5s6+','gshs hghs gshs hghs ghis hswh ghwi wswi')
phrase(148,'[r]Q vT4w ]R[q Vt4W xY~z 0S5W 3M2X gg__','gssh hswh gssh hswh ihhi wswi whwi gctt')
# Vocal break. Isolated piano, then sparse claps, then silence.
phrase(156,'_.a. b.aB c.-a b.A- .a.b c.Ba b.a. -.a.','tbtt blbb lbtl lblt bbbb lbbl lbbl ltbb')
phrase(164,'aCb. eBjD aCb. EBjD cDiH gBgH cB-. ____','blbb chcl blbb chcl lcbc glgh cblt bttt')
phrase(172,'_aDW','ttbl')
phrase(173,'wQrY mN5u xTrM qV0! yUsP nR4X gGgH 3n2+','lhih hhwh iish shwg ghih hswi gggc whwi')
phrase(181,'WqRy Mn5U XtRm qV6s mQpT uNlR tQ4v 0S3Y','lihh hhwh iish shwl hihg lghc hiwh wswi')
phrase(189,'yR~w mN5Y +qY3 2gjw','hhig glwi ihhw wglh')
phrase(193,'xQpM uN2R 3q6W tS5! XqPm Un2r lK.c','llsh hhws wswg hswh llsh hhwi hstb')
phrase(200,'3GgG','wggc')
assert sorted(score)==list(range(201))

# Foreground voice. Start positions and lengths in 16ths, including ties
# across bar lines. A zero length is a single accent.
voices = defaultdict(list)
def voice(bar, text):
    for token in text.split():
        pos, keys, length = token.split(':')
        for key in keys:
            voices[int(key)].append((bar*32+int(pos)*2, int(length)*2))

voice(0, '0:3:0 8:2:0')
voice(1, '12:4:4')
voice(2, '0:35:8 8:26:8')
voice(3, '0:17:6 6:6:6 12:35:4')
voice(4, '0:2:4 4:47:18 4:1:12')
voice(5, '6:36:22 8:2:12')
voice(6, '12:4:0 14:12467:2')
voice(14,'0:35:5 6:27:3 10:16:2 14:35:2')
voice(15,'0:4:8 14:7:2')
voice(16,'0:4:4 6:6:4 12:3:4')
voice(17,'0:2:11')
voice(18,'0:1:2 3:2:2 6:1:2 9:2:2 12:1:3')
voice(19,'0:5:8 14:7:2')
voice(20,'0:3:6 6:5:4 10:6:6')
voice(21,'8:4:5')
voice(22,'4:6:6 14:17:5')
voice(23,'4:5:6 10:3:4')
voice(24,'3:3:3 6:5:4 10:6:12')
voice(25,'6:4:4 10:3:6')
voice(26,'0:7:4 6:5:4 10:6:5')
voice(27,'0:6:6 10:7:3')
voice(28,'2:2:4 6:6:4 10:3:4')
voice(29,'0:5:6 10:2:4')
voice(30,'8:4:5')
voice(31,'8:6:12')
voice(32,'0:3:8 11:5:4')
voice(33,'0:2:4 8:4:6')
voice(34,'4:3:8')
voice(35,'6:6:4 12:7:4')
voice(36,'0:5:8 12:6:4')
voice(37,'4:4:4 8:6:8')
voice(38,'2:7:6 12:3:4')
voice(39,'4:6:4 8:5:4')
voice(40,'2:2:4 6:5:4 12:6:4')
voice(41,'8:7:8')
voice(42,'10:4:5')
voice(43,'0:17:44 0:4:16 8:3:12')
voice(44,'4:5:12 8:2:14')
voice(45,'0:6:14')
voice(46,'0:4:3 4:3:3 8:2:3 12:1:3')
for b in (47,51,99,103):
    voice(b,'0:3:4 4:5:4 8:6:4 12:17:24')
    voice(b+1,'0:4:12')
    voice(b+2,'0:5:8 8:2:4')
    voice(b+3,'8:3:4 12:6:4')
for b in (55,107,172):
    voice(b,'8:3:4 12:5:4')
    voice(b+1,'0:6:8 8:7:4 14:2:6')
    voice(b+2,'4:4:4 8:6:4 12:7:12')
    voice(b+3,'8:5:4 12:3:4')
    voice(b+4,'0:6:4 4:5:4 8:4:4 12:2:4')
    voice(b+5,'2:3:4 6:5:4 10:6:4')
    voice(b+6,'4:7:4 8:4:12')
    if b!=107:
        voice(b+7,'0:16:4 4:25:3 8:37:3 12:46:3')
    voice(b+8,'4:2:4 8:3:4 12:5:4')
    voice(b+9,'0:7:8 8:6:4 12:5:4')
    voice(b+10,'4:4:4 8:6:4 12:7:14')
    voice(b+11,'10:3:4 14:5:4')
    voice(b+12,'4:6:4 8:4:4 12:3:4')
    voice(b+13,'0:1:12 8:6:8')
    voice(b+14,'0:7:10 12:5:4')
    voice(b+15,'4:3:7 12:4:4')
for b in (76,124,128,193,197):
    voice(b-1,'8:3:4 12:5:4')
    voice(b,'0:17:22 0:4:12')
    voice(b+1,'6:6:3')
voice(55,'0:137:1 4:26:4')
voice(107,'4:26:4')
voice(172,'4:26:4')
voice(74,'8:146:3')
voice(75,'4:26:2 6:47:2')
voice(82,'8:36:1 12:4:1 14:17:2')
voice(83,'4:4:6')
for b in (84,86,88):
    voice(b,'2:3:4 6:5:4 12:6:4')
    voice(b+1,'2:7:4 6:4:6 12:2:4')
voice(90,'0:17:8 8:4:4 13:6:3')
voice(91,'0:5:6 8:2:6')
voice(92,'4:3:4 8:5:4 12:6:4')
voice(93,'0:7:8 12:6:4')
voice(94,'0:5:4 6:4:6 12:6:4')
voice(95,'4:3:4 8:2:8')
voice(96,'4:4:4 8:5:6')
voice(97,'0:6:8 12:7:4')
voice(98,'8:4:4 14:17:2')
voice(123,'0:17:1 4:26:1')
voice(138,'8:17:3 12:26:3')
voice(139,'0:35:3 4:26:3 8:17:4')
for b in (140,144,148):
    voice(b,'0:3:4 6:4:4 12:6:4')
    voice(b+1,'0:5:6 8:2:4 12:3:4')
    voice(b+2,'4:4:4 8:6:4 12:7:6')
    voice(b+3,'4:6:4 8:4:6')
voice(152,'0:3:6 8:5:4 12:6:4')
voice(153,'0:7:6 8:4:4 12:16:28')
voice(154,'0:4:22')
voice(156,'3:7:5 8:2:4 14:4:2')
voice(157,'0:5:4 4:4:2 6:5:2 8:6:4 12:4:4')
voice(158,'0:6:4 4:3:4 8:4:4 12:5:4')
voice(159,'0:7:8 8:6:4 12:5:4')
voice(160,'0:3:6 8:4:4 12:3:2 14:2:2')
voice(161,'0:1:4 6:3:2 8:4:4 12:6:4')
voice(162,'0:3:4 4:4:4 8:5:14')
voice(163,'6:4:4 12:2:4')
for b in (164,166,168):
    voice(b,'4:5:4 8:1:2 8:3:6')
    voice(b+1,'0:4:4 6:1:2 8:5:2 10:2:2 12:1:2')
voice(168,'12:7:27')
voice(169,'0:6:24 0:3:21')
voice(170,'6:1:4')
voice(171,'0:24:4 6:5:3')
voice(191,'14:17:2')
voice(199,'8:36:1 12:4:1 14:17:2')
voice(200,'0:4:2 6:26:2 8:17:4 12:35:1 14:12467:2')

# Deliberate cuts, including the short gap after the first chorus.
cuts = [(b*32+p*2,b*32+q*2) for b,p,q in [
    (6,13,14),(14,9,10),(55,2,4),(74,11,20),(82,9,12),
    (123,1,4),(123,5,8),(155,8,19),(170,10,16),(171,9,20),
    (199,9,12),(200,13,14),(201,0,8)]]

def arrange():
    # Explicit long voices displace the backing in their own column.
    events = defaultdict(dict)
    for col, seq in voices.items():
        for t,d in sorted(seq):
            events[t][col] = ('voice', d)
    for bar,(pat,art) in score.items():
        for j,letter in enumerate(pat):
            for k,slot in enumerate(cells[letter.lower()].split()):
                for r,keys in enumerate(slot.split('/')):
                    t = bar*32 + 8*j + 2*k + r
                    if keys=='-' or any(a<=t<b for a,b in cuts):
                        continue
                    for key in keys:
                        c=int(key) if not letter.isupper() else 8-int(key)
                        if any(u-3<=t<u+d+2 for u,d in voices[c]):
                            continue
                        events[t].setdefault(c,(art[j],0))
    # Drums and treble figures. Each mask specifies the target chord at
    # each 16th. Brass hits and synth turns have a separate 32nd pickup.
    accents = {'back':(4,1,2,1),'drive':(4,2,2,2),'hit':(5,2,3,2),
               'run':(4,2,2,2),'fill':(5,3,3,2)}
    for bar,(pat,art) in score.items():
        if bar<7 or 14<=bar<23 or 43<=bar<47 or 82<=bar<91 or 156<=bar<173 or bar in (55,75,107,123,199,200):
            continue
        for j,letter in enumerate(pat):
            if letter in '_.-' or (bar in (74,155) and j>=2):
                continue
            beat=bar*32+j*8
            if bar in (62,122,138,139) and letter.lower()=='g':
                continue
            if 31<=bar<43 or 91<=bar<99:
                kind='back'
            elif letter.isdigit():
                kind='run'
            elif bar in (13,30,54,63,71,73,81,106,115,121,130,131,135,137,147,153,154,180,188,190,191,196,198):
                kind='fill'
            elif bar>=173 or 132<=bar<=139 or j in (1,3):
                kind='hit'
            else:
                kind='drive'
            for k,n in enumerate(accents[kind]):
                t=beat+2*k
                if any(a<=t<b for a,b in cuts): continue
                row=events[t]
                if not row and kind=='back': continue
                order='7126354' if (j+bar+k)%2 else '1762534'
                for c in map(int,order):
                    if len(row)>=n: break
                    if c in row or any(u-3<=t<u+d+2 for u,d in voices[c]):continue
                    if any(c in events.get(t+off,{}) for off in [-3,-2,-1,1,2,3]):continue
                    row[c]=('w' if kind=='fill' and j==3 else 'c' if k==0 else 't',0)
            if kind=='run' or (kind=='fill' and j>=2) or (kind=='hit' and j==3 and bar in (7,11,77,79,133,173,181,185)):
                for r in ([3,5,7] if kind=='run' else [5,7]):
                    t=beat+r
                    if events.get(t) or any(a<=t<b for a,b in cuts):continue
                    for c in (range(1,8) if j%2 else range(7,0,-1)):
                        if any(u-3<=t<u+d+2 for u,d in voices[c]):continue
                        if any(c in events.get(t+off,{}) for off in [-2,-1,1,2]):continue
                        events[t][c]=('t',0)
                        break
    # At a cell boundary move a repeated finger to its nearest open neighbor.
    last = [-100]*8
    for t in sorted(events):
        row = events[t]
        for c in sorted(list(row)):
            mode,d = row[c]
            if mode=='voice' or t-last[c]>=3:
                continue
            del row[c]
            choices = [k for k in range(1,8) if k not in row and t-last[k]>=4
                       and not any(k in events.get(t+u,{}) for u in range(1,4))]
            if choices:
                col=min(choices,key=lambda k:abs(k-c))
                row[col]=(mode,0)
        for c,(_,d) in row.items():
            last[c]=t+max(0,d-2)
    return events

def compose():
    events=arrange()
    upcoming=[10**6]*8
    result=[]
    for t in sorted(events,reverse=True):
        row=events[t]
        for i,c in enumerate(sorted(row)):
            mode,d=row[c]
            gap=upcoming[c]-t
            pos=t%8
            # Phrase-specific gates. Lengths are counted in 32nds, never ms.
            if mode=='b':
                d=4 if pos==0 and i==0 else 0
            elif mode=='l':
                d=(8-pos) if pos in (0,4) else 2
            elif mode=='s':
                d=2 if pos==0 and i==0 else 0
            elif mode=='c':
                d=1 if pos in (0,4) else 0
            elif mode=='w':
                d=7-pos if pos<7 else 0
            elif mode=='h':
                d=(6,2,2,0)[pos//2] if (pos!=2 or i==0 and c%2==0) else 0
            elif mode=='g':
                d=(3,1,2,0)[pos//2]
            elif mode=='i':
                d=8-pos if pos!=6 else 1
            cap = min([a-t for a,b in cuts if a>t]+[201*32-t])
            d=min(d, gap-(1 if mode in 'wi' and gap>=4 and (pos!=0 or mode=="i") else 2),cap)
            if d<0:
                raise ValueError((t,c,mode,gap))
            result.append((t,c,d))
            upcoming[c]=t
    return sorted(result)

def render(notes):
    cues=[0,2,7,15,23,31,39,43,47,55,63,71,75,83,91,99,107,115,123,131,139,147,155,164,172,180,188,192,196,200]
    points=[f"{OFFSET},{60000/BPM:.14f},4,2,0,20,1,0"]
    for b,vol,kiai in [(2,14,0),(7,18,1),(15,15,0),(31,17,0),(43,13,0),
                      (47,18,0),(55,16,0),(56,18,1),(82,15,0),(99,18,0),
                      (108,18,1),(140,17,0),(156,12,0),(164,15,0),(173,18,1),(201,15,0)]:
        points.append(f"{ms(b*32)},-100,4,2,0,{vol},0,{kiai}")
    out=f"""osu file format v14

[General]
AudioFilename: Nautical Star.mp3
AudioLeadIn: 0
PreviewTime: {ms(55*32+16)}
Countdown: 0
SampleSet: Soft
StackLeniency: 0.7
Mode: 3
LetterboxInBreaks: 0
SpecialStyle: 0
WidescreenStoryboard: 0

[Editor]
Bookmarks: {','.join(str(ms(b*32)) for b in cues)}
DistanceSpacing: 1
BeatDivisor: 8
GridSize: 4
TimelineZoom: 1.5

[Metadata]
Title:Nautical Star
TitleUnicode:Nautical Star
Artist:La priere
ArtistUnicode:La prière
Creator:Codex
Version:Guiding Light
Source:
Tags:7K LN La priere kasokaso Itsuki Natsume Nakuru Aitsuki nayuta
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
    out+='\n'.join(points)+'\n\n[HitObjects]\n'
    for t,c,d in notes:
        end = f"{ms(t+d)}:" if d else ""
        out+=f"{(2*c-1)*512//14},192,{ms(t)},{128 if d else 1},0,{end}0:0:0:0:\n"
    return out.replace('\n','\r\n').encode('utf-8')

if __name__=='__main__':
    notes=compose()
    dest=ROOT/'songs'/(TITLE+'.osu')
    dest.write_bytes(render(notes))
    package=ROOT/'Nautical Star 7K.osz'
    with zipfile.ZipFile(package,'w',zipfile.ZIP_DEFLATED) as z:
        for f in (dest,dest.with_name('Nautical Star.mp3')):
            z.write(f,f.name)
    print(len(notes), 'heads,', sum(d>0 for t,c,d in notes),'holds')

