"""Nautical Star Crosscurrent. v2 uses the same vocal transcription and timing.
Each beat contains four 16th-note rows. A slash splits a row into 32nds.
Explicit scores give durations in 32nds after a colon, one per key.
"""
from collections import defaultdict
from zipfile import ZipFile, ZIP_DEFLATED
import nautical as sheet

ROOT = sheet.ROOT
TITLE = 'La priere - Nautical Star (Codex) [Crosscurrent]'
PACKAGE = ROOT/'Nautical Star 7K - Crosscurrent.osz'
DEST = ROOT/'songs'/(TITLE+'.osu')

# Backing articulation for every bar. R = drums alone beneath the voice,
# P = offbeat stabs, M = split chord voices, H = exchanging holds,
# W = connected waves, F = full legato, B = sustained bells.
parts={}
def section(start, text):
    for bar,word in enumerate(text.split(), start):
        assert bar not in parts and len(word) in (1,4)
        parts[bar]=word*4 if len(word)==1 else word

section(0,   'R R B B B B R')
section(7,   'MHHM WWMH HMWP PRRP MHMW FWHM WHHF MPPR RRPP')
section(16,  'MRRP R PPMH HRRR PRRM R HMPP MHMW')
section(24,  'MHPM HPHM PHMH MPRP RMHH HMWM WFHM')
section(31,  'R R PMPP MMHP W MWHM WWHM WWPP')
section(39,  'P PHHM HHHW FWHW B B B MPHH W F MPPM RRPH W F WHHM HHFF')
section(55,  'RPPM MHHW WHHM WPMR R PHHM HHWW MMHH FWWF')
section(64,  'MHHM WHMW F HPMM R PRMP MWHM WWWF MWHP WHMF HMMM RPHM')
section(76,  'F WHMP RRPM MHHW W FWHM MPRP PMPP')
section(84,  'P R P R MHHM WHMP WMHP MHHW')
section(92,  'M MHPM HMMH HPPH WHWH WWWM HWFF')
section(99,  'W F WPMP R HWWW F WWHM HFFW')
section(107, 'RMMH MMHW WHHH MPPR R H WHWF PPMH W')
section(116, 'HHWW MWHH W F HMPM PPHH MHMP PPMW')
section(124, 'F HHMW MPPR MHHM F WWMH WWHM HHFF')
section(132, 'H H W W F F MHWM HMMH')
section(140, 'R R P RPPM MHHM WPMP HHWW F')
section(148, 'H PPMH MWHM W HMWH F F HMPR')
section(156, 'R B B B R B B B P MPMH P HMMH H B B R')
section(172, 'RPPH WHHW F WMPM PRRR MHHW FHWW MMHW FFWH')
section(181, 'WMHW F HHWF WHHM PMRP MHWM WWFM FHWH MWHP WHWF F MMHW')
section(193, 'F HWWM MWHH HHHW F WHHP MPRP MHHM')
assert set(parts)==set(range(201))

def color(style, t, row):
    """Orchestrate the inner chord tones around a tied melody."""
    pos=t%8
    down=pos==0
    tie={c:d for c,(kind,d) in row.items() if kind=='voice'}
    # Alternate the leading side, favoring outside columns for bass.
    direction=(t//8+t//32)%2
    free=sorted(row.keys()-tie.keys(),key=lambda c:(abs(c-4), c if direction else -c),reverse=True)
    n=len(row)
    voiced=sum(d>0 for d in tie.values())
    if style=='R': want=0
    elif style=='B': want=1 if pos in (0,4) else 0
    elif style=='P': want=int(pos in (0,4) and (n<4 or direction))
    elif style=='M': want=(max(1,n//2) if pos in (0,4) else int(pos==2 and n>1))
    elif style=='H': want=max(1,n-1) if pos!=6 else int(n>=2)
    elif style=='W': want=n
    elif style=='F': want=n
    else: raise KeyError(style)
    # Off-grid high percussion stays dry unless played as a roll.
    if pos%2 and style!='F':want=0
    for j,c in enumerate(free):
        d=0
        if j+voiced<want:
            if style=='B':d=8-pos
            elif style=='P':d=1
            elif style=='M':d=4 if j==0 and down else 2
            elif style=='H':d=(7,5,4,3)[pos//2] if j==0 else 1
            elif style=='W':d=(8,6,4,3)[pos//2] if j==0 else (3 if pos<=2 else 2)
            elif style=='F':d=8-pos if not j else (4,3,2,1)[pos//2]
        tie[c]=d
    return tie

# Explicit new fingerings, including their local releases. A cell can be
# mirrored without changing the duration assigned to each note.
beats={}
def cell(name, text):
    tokens=text.split()
    assert len(tokens)==4
    notes=[]
    for step,slot in enumerate(tokens):
        for half,item in enumerate(slot.split('/')):
            if item=='-':continue
            keys,_,lengths=item.partition(':')
            lengths=lengths or '0'*len(keys)
            assert len(keys)==len(lengths) and len(set(keys))==len(keys),item
            for c,d in zip(keys,lengths):
                notes.append((step*2+half,int(c),int(d,36)))
    beats[name]=notes

# Four entries share the same ascending line. The bass accents stay detached.
cell('rise',  '127:060 36:60 41:60 57:60')
cell('join',  '127:080 36:60 41:40 5:2')
cell('pair',  '127:060 36:60 41:20 5:2')
cell('carry', '126:006 37:06 14:22 25:02')
cell('close', '126:046 37:04 14:22 25:02')
cell('fan',   '17:66 26:44 35:22 4:1')
cell('bloom', '4:7 35:55 26:33 17:11')
cell('harp',  '14:44 25:44 36:44 47:24')
cell('flush', '14:66 25:44 36:22 47:11')
# Dance riff: two voices carry the sustained sound, with dry middle attacks.
cell('hook',  '1367:4006 25:22 36:02 24:22')
cell('echo',  '1367:0602 25:20 36:22 24:42')
cell('answer','167:402 25:20 36:22 24:22')
cell('crest', '12467:62004 35:24 246:020 37:02')
cell('coil',  '1357:4402 26:22 14:22 35:24')
cell('turn',  '1357:4004 2/4 6/3 5/2')
cell('skim',  '1367 24 15/3 6/2')
cell('trill', '1457:6002 23 567:020 24')
cell('spray', '1246:6204 3:3/5 7:2/4 2/6')
cell('surf',  '1357:6226 246:424 35:22 14:22')
cell('drop',  '1357:2222 246:222 1357:2222 246:222')
cell('lift',  '1357:0420 246:202 1357:2024 246:020')
# Arpeggio and release pairs. Hold the outside lane, then pass through centre.
cell('shell', '1267:6206 35:44 24:22 56:22')
cell('arc',   '136:662 257:224 46:42 235:222')
cell('spill', '1467:6204 25:42 37:22 16:24')
cell('bell',  '17:88 26:66 35:44 4:2')
cell('wave',  '1357:6042 246:240 15:22 37:24')
cell('roll',  '1267:6006 3:5/4:4 5:3/2:2 6:1/3')
cell('glide', '1257:4206 36:22 145:202 36:42')
cell('relay', '1257:0442 36:44 145:202 36:24')
# A straight drum break followed by a pitched answer from the same keys.
cell('rock', '1457 26 35 14')
cell('rock2','1367 45 26 35')
cell('rock3','12467 35 146 27')
cell('tail', '1457:6024 26:20 35:44 14:02')
cell('tail2','1367:4206 45:42 26:24 35:22')
cell('tail3','12467:42402 35:24 146:220 27:42')

# Bar beat -> (cell name, mirrored). Lead turns displace the backing.
solos={}
def line(bar, text, beat=0):
    for j,token in enumerate(text.split(),bar*4+beat):
        if token=='.':continue
        assert j not in solos and token.lstrip('~') in beats,token
        solos[j]=(token.lstrip('~'),token.startswith('~'))

line(7, 'hook echo turn ~crest ~hook ~echo ~turn coil rise carry spray ~trill skim rock turn ~skim')
line(11,'hook echo turn ~crest  ~hook ~echo ~turn wave  surf ~surf roll bell')
line(24,'glide relay . .')
line(28,'~glide ~relay . .')
line(30,'. . fan bloom')
line(38,'. . ~rise ~close')
line(42,'. . fan bell')
line(49,'. . skim ~skim')
line(53,'. . roll ~roll')
line(54,'shell ~arc surf bell')
line(58,'. . rise carry')
line(59,'rock ~rock2 skim ~turn')
line(62,'fan bloom ~fan ~bloom')
line(63,'roll . . .')
line(67,'. . ~rise ~carry')
line(71,'wave ~arc ~wave arc')
line(73,'. . spray ~roll')
line(78,'~hook ~echo ~turn crest  hook echo turn ~coil  ~rise ~carry ~spray trill  shell ~arc roll bell')
line(91,'. . fan ~bloom')
line(98,'. . ~harp flush')
line(101,'. . ~skim skim')
line(105,'. . ~roll roll')
line(106,'~shell arc ~surf bell')
line(110,'. . ~rise ~carry')
line(111,'~rock rock2 ~skim turn')
line(114,'~glide ~relay . .')
line(115,'bloom . . .')
line(119,'harp ~harp flush ~flush')
line(121,'. . ~spray roll')
line(126,'turn ~skim rock ~turn')
line(130,'~hook ~echo roll spill')
line(131,'surf ~arc ~surf bell')
# Synth solo: ascending and descending answers over the four-on-the-floor kick.
line(132,'rise carry join answer  hook echo turn ~crest')
line(134,'~rise ~carry ~pair ~answer  ~hook ~echo ~turn crest')
line(136,'harp ~harp wave ~arc  fan bloom drop lift')
line(138,'spray ~spray . .')
line(139,'. . roll bell')
line(140,'rock ~rock2 rock3 ~rock  ~rock rock2 ~rock3 rock')
line(142,'rock ~rock2 rock3 ~rock  ~tail tail2 ~tail3 tail')
line(146,'. . ~glide ~relay')
line(147,'spray roll ~spray ~roll')
line(151,'. . rise close')
line(153,'arc ~wave . .')
line(175,'. . rise carry')
line(176,'tail ~tail2 skim ~turn')
line(179,'~fan ~bloom fan bloom')
line(180,'~roll . . .')
line(184,'. . ~rise ~carry')
line(188,'~wave arc wave ~arc')
line(190,'. . spray ~roll')
line(191,'. . drop lift')
line(195,'hook echo turn ~crest')
line(196,'~hook ~echo ~spray wave')
line(198,'. . roll ~roll')

def compose():
    src=sheet.arrange()
    events=defaultdict(dict)
    for t,row in src.items():
        if row and t//8 not in solos:
            events[t]=color(parts[t//32][t//8%4],t,row)

    for beat,(name,mirror) in solos.items():
        for p,c,d in beats[name]:
            events[beat*8+p][8-c if mirror else c]=d

    # Short approach notes on drum rolls and bright synth attacks.
    for bar in (12,29,39,41,48,52,57,61,65,69,72,77,81,97,100,104,109,113,117,
                120,125,129,133,135,145,149,152,154,174,178,182,186,189,194,198):
        for beat in (1,3):
            for i in (3,5,7):
                t=bar*32+8*beat+i
                if events.get(t):continue
                order=range(1,8) if (beat==1)^(bar%2==0) else range(7,0,-1)
                for c in order:
                    if any(c in events.get(t+j,{}) for j in (-2,-1,1,2)):continue
                    if any(c in events.get(u,{}) and u+events[u][c]>t-1 for u in range(max(0,t-48),t)):continue
                    events[t][c]=1 if i!=7 else 0
                    break

    for bar in (24,28):
        events[bar*32+16]={2:1,4:0,7:0}

    # The same lyric in the first and last chorus has a different harmony.
    # On the return, leave the high voice under the next attack.
    for bar,harmony in [(56,0),(108,4),(173,6)]:
        events[bar*32+28]={2:12,3:0,4:0,7:harmony}

    # Keep column 7 free while the high harmony crosses the bar line.
    events[174*32]={3:4,4:2,6:4}
    events[109*32]={1:3,4:3,5:2}
    # Give the vocal arrival priority over the last sixteenth of a fill.
    # Repair only collisions at seams, leaving the written steps intact.
    for t in sorted(events,reverse=True):
        row=events[t]
        if any(a<=t<b for a,b in sheet.cuts):
            row.clear()
            continue
        for c in list(row):
            if not any(c in events.get(t+i,{}) for i in (1,2)):continue
            d=row.pop(c)
            options=[x for x in range(1,8) if x not in row and not any(
                x in events.get(t+j,{}) for j in (-2,-1,1,2)) and not any(
                u+events[u].get(x,0)>=t for u in range(max(0,t-88),t))]
            if options:
                col=min(options,key=lambda x:(abs(c-x),abs(x-4)))
                row[col]=min(2,d)

    upcoming=[10**6]*8
    notes=[]
    for t in sorted(events,reverse=True):
        limit=min(a for a,b in sheet.cuts if a>t)
        for c,d in events[t].items():
            gap=upcoming[c]-t
            assert gap>=3,(t,c,gap)
            # Leave a 16th to reset, or a 32nd for tight offbeat releases.
            rest=1 if gap>=4 and d%2 and d>=3 else 2
            length=min(d,limit-t,gap-rest)
            notes.append((t,c,length))
            upcoming[c]=t
    return sorted(notes)

def render(notes):
    return sheet.render(notes).replace(b'Version:Guiding Light',b'Version:Crosscurrent')

def build():
    notes=compose()
    DEST.write_bytes(render(notes))
    with ZipFile(PACKAGE,'w',ZIP_DEFLATED) as z:
        for f in (DEST,DEST.with_name('Nautical Star.mp3')):
            z.write(f,f.name)
    print(len(notes),'heads',sum(bool(d) for t,c,d in notes),'LN')

if __name__=='__main__':
    build()

