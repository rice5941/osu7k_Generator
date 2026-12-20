"""Nautical Star [Undertow] – v3. 24 ticks/beat (steps of 6, 8 or 4).
Timing, lyric cues and shared riffs are read from the earlier scores.
"""
from collections import defaultdict
from zipfile import ZipFile, ZIP_DEFLATED
import nautical as song
import crosscurrent as v2

ROOT = song.ROOT
VERSION = 'Undertow'
DEST = ROOT/'songs'/('La priere - Nautical Star (Codex) ['+VERSION+'].osu')
PACKAGE = ROOT/'Nautical Star 7K - Undertow.osz'
B, M = 24, 96
CUTS = [(3*a,3*b) for a,b in song.cuts]
def ms(t):
    return round(song.OFFSET+t*60000/(B*song.BPM))

# These beats have an audible flutter, synth turn or drum fill. Split only
# these across six. The triplet song section starts at 3:06.005.
sixes = {
    7:[2],11:[2],13:[2],30:[3],42:[2],49:[2],53:[2,3],
    57:[2],63:[0],71:[3],73:[3],78:[2],79:[2],81:[2],
    98:[3],101:[3],105:[2,3],109:[2],115:[0],119:[3],121:[3],
    126:[0],130:[2],131:[2],133:[2],135:[2],137:[3],138:[0,1],139:[2],
    147:[0,1],151:[3],174:[2],176:[2,3],178:[3],180:[0,2],182:[2],184:[1],185:[2],188:[2,3],
    190:[2,3],194:[2],195:[2],196:[2,3],198:[2,3],200:[0]
}
SIX = {b*4+j for b,beats in sixes.items() for j in beats}
THREE = set(range(140*4,155*4+2)) | {46*4+1,46*4+2,131*4+3,139*4+3}
def grid(beat):
    return 6 if beat in SIX else 3 if beat in THREE else 4

def put(rows,t,c,d=0):
    rows[t][c]=max(d,rows[t].get(c,0))

def tune(rows,bar,score):
    """pos:columns:length, in sixteenths. Sustains are reserved first."""
    for tok in score.split():
        pos,keys,d=tok.split(':')
        for c in keys:
            put(rows,bar*M+int(pos)*6,int(c),int(d)*6)

def solo(v):
    # Opening harmonies bloom from two notes. Inner voices resolve first.
    tune(v,2,'0:3:8 0:5:12 8:2:8 8:6:6')
    tune(v,3,'0:7:6 0:1:12 6:6:6 12:35:4')
    tune(v,4,'0:2:4 4:7:18 4:4:12 4:1:8 12:3:6')
    tune(v,5,'6:6:22 6:3:18 8:2:12 12:5:8')
    tune(v,6,'12:4:0 14:127:2')
    # Sustained backing vowels with a controlled hand change before the fill.
    tune(v,43,'0:1:44 0:7:24 0:4:16 0:35:0 8:3:12 8:6:6')
    tune(v,44,'0:4:0 4:5:12 4:6:4 8:2:14 8:4:8 12:7:16')
    tune(v,45,'0:6:14 0:3:8 4:4:6 8:5:4 14:24:0')
    # Bass is absent at the break. Keep the principal note across the
    # answering piano, then release the two hands at different syllables.
    tune(v,156,'3:7:5 4:1:12 8:3:6 8:5:8 14:4:2')
    tune(v,157,'0:5:4 0:2:14 4:4:2 6:5:2 8:6:4 8:1:12 10:3:2 12:4:4 14:7:2')
    tune(v,158,'0:6:4 0:2:8 4:3:4 8:4:4 8:7:6 10:1:6 12:5:4 14:2:2')
    tune(v,159,'0:7:11 0:3:10 0:4:6 6:1:6 8:6:4 12:5:4 12:2:6 14:4:0')
    tune(v,160,'0:3:6 0:7:14 2:5:4 4:1:8 8:4:4 8:6:4 12:3:2 14:2:2')
    tune(v,161,'0:1:12 0:7:8 4:4:2 6:3:2 8:4:4 10:2:6 12:6:4 14:3:2')
    tune(v,162,'0:3:4 0:7:16 4:4:4 4:1:14 8:5:16 8:2:8 12:6:6')
    tune(v,163,'0:3:6 6:4:4 6:2:6 8:7:4 10:5:0 12:1:2 14:3:0')
    # Claps and bass answer the lead. Each repeat adds one sustained voice.
    for b in (164,166,168):
        tune(v,b,'0:2:6 0:6:4 4:5:4 6:4:0 8:1:2 8:3:6 8:7:8 12:5:4')
        tune(v,b+1,'0:4:4 0:2:6 2:5:0 6:1:2 8:5:2 10:2:2 12:1:2')
    tune(v,165,'0:6:8 8:37:4 10:4:0 12:6:3')
    tune(v,166,'4:7:3 8:6:6')
    tune(v,167,'0:6:4 6:4:6 8:7:4 12:35:3 14:6:2')
    tune(v,168,'2:3:0 8:6:4 12:7:27')
    tune(v,169,'0:6:24 0:3:21 6:4:8 10:5:4 12:2:4')
    tune(v,170,'0:4:6 4:5:4 6:1:4 8:2:0')
    tune(v,171,'0:2:6 0:4:3 6:5:3')
    # Vocal peaks; all three choruses start with the same contour.
    for b in (47,51,99,103):
        tune(v,b,'0:3:4 4:5:4 8:6:4 12:7:24 12:1:16')
        tune(v,b+1,'0:4:12')
    for b in (55,107,172):
        tune(v,b,'4:6:4 8:3:4 12:5:4')
        tune(v,b+1,'0:6:8 8:7:4 14:2:6')
        tune(v,b+2,'4:4:4 8:6:4 12:7:12')
        tune(v,b+6,'8:4:12')
        tune(v,b+10,'12:7:14')
        tune(v,b+13,'0:1:12')
        tune(v,b+14,'0:7:10')
    for b in (76,124,128,193,197):
        tune(v,b,'0:7:22 0:1:16 0:4:10')

# Triplet cells, durations counted in triplet steps. Chords with a single
# bass note move towards broader held chords as the voices join.
tri={
    'a':'1467:2001 25:10 36:01',
    'b':'2357:0201 14:01 56:10',
    'c':'1357:1010 246:020 35:01',
    'd':'1256:2001 347:012 15:10',
    'e':'1367:2030 245:110 36:02',
    'f':'1457:3020 236:021 47:11',
    'g':'1257:0221 346:112 15:20',
    'h':'2356:1122 147:211 36:12',
    'i':'1357:2121 246:121 357:111',
    'j':'12467:21201 35:22 146:112',
    'k':'14567:12111 23:22 456:121',
    'm':'1267:2112 345:121 267:112',
    'n':'1357:2121 246:111 13:12',
    'p':'136:220 257:112 46:12',
    'r':'17:33 26:22 35:11',
    's':'146:121 25:21 37:12',
}
# One letter per beat. Uppercase means mirror. The last six beats sit
# underneath a single tied vowel. The sustained voice is scored separately.
triplet_score='aBcD bAdC AcBd DaCb eFgH fEgH EhGd mmRr iJkM KjMi nMeH GhrR jIkM mJnp sPsP sR'.split()
def bridge(rows,lead):
    for bar,letters in enumerate(triplet_score,140):
        for j,name in enumerate(letters):
            beat=bar*4+j
            if beat in SIX:continue
            for n,token in enumerate(tri[name.lower()].split()):
                keys,lens=token.split(':')
                for c,d in zip(keys,lens):
                    put(rows,beat*B+8*n,8-int(c) if name.isupper() else int(c),8*int(d))
    # Longer sung endings, alternating left and right phrases.
    for bar,step,col,length in [(141,7,6,5),(143,7,2,5),(145,8,7,4),
                                (146,6,3,7),(147,3,6,8),(149,7,1,5),
                                (151,6,7,6),(153,8,7,22),(154,0,1,16),(154,6,4,12)]:
        put(lead,bar*M+step*8,col,length*8)

# Deliberately short same-column repeats. The center is the snare, then
# the high tom answers on 6 before the last refrain.
drums = {
    46*4:   ['1357','-','26','-'],
    46*4+1: ['147','24','46'],
    46*4+2: ['357','26','45'],
    46*4+3: ['1367','-','25','-'],
    191*4+3:['1357','26','147','36'],
    192*4:  ['2457','14','46','25'],
    192*4+1:['1367','26','56','47'],
}
fills=[
    ['147','2','5','36','1','4'],
    ['1367','2','4','57','3','6'],
    ['1257','3','6','14','2','5'],
    ['1467','3','5','27','4','1'],
]
def backing(rows):
    base=v2.compose()
    for t,c,d in base:
        beat=t//8
        bar=beat//4
        if (bar in (2,3,4,5,6,43,44,45,46) or 140<=bar<=171 or
                beat in drums or grid(beat)!=4 or t%2):
            continue
        # Ease into the first chorus. Keep bass & melody, let some fills breathe.
        if bar<43 and t%8 in (2,6) and c==4 and not d:continue
        if bar<43 and d<=1:d=0
        if 55<=bar<75 and t%8 in (2,6) and d==1:d=0
        put(rows,3*t,c,3*d)
    for beat in SIX:
        b=beat//4
        pattern=fills[(beat+b)%4]
        for n,keys in enumerate(pattern):
            for j,key in enumerate(keys):
                c=int(key) if beat%2 else 8-int(key)
                # Carry the first accents into the roll; don't fill every triplet.
                d=0
                if n==0 and (j==0 or (j==2 and b>=99)):d=12
                if b>=99 and n in (1,2,3,4):d=4*(5-n) if j==0 else 0
                if b>=172 and n==5:d=4
                put(rows,beat*B+4*n,c,d)
    for beat,steps in drums.items():
        for n,keys in enumerate(steps):
            if keys=='-':continue
            for key in keys:
                put(rows,beat*B+n*(B//len(steps)),int(key),0)
    for n,keys in enumerate(('1267','345','26')):
        for c in keys:put(rows,131*M+72+8*n,int(c),8*(3-n))
    for n,keys in enumerate(('17','26','345')):
        for c in keys:put(rows,139*M+72+8*n,int(c),8*(3-n))

def compose():
    rows=defaultdict(dict)
    lead=defaultdict(dict)
    backing(rows)
    bridge(rows,lead)
    solo(lead)
    # Resolve ties in the sparse score first. A backing attack cannot
    # interrupt a tied vocal, nor force its start to move.
    reserved=defaultdict(list)
    for t in sorted(lead,reverse=True):
        for c,d in lead[t].items():
            if reserved[c]:
                d=min(d,max(0,reserved[c][-1][0]-t-6))
            reserved[c].append((t,d))
            lead[t][c]=d
    for t,row in rows.items():
        for c in list(row):
            if any(a-8<t<a+d+5 or abs(a-t)<8 for a,d in reserved[c]):
                del row[c]
    for t,row in lead.items():rows[t].update(row)
    shape(rows,lead)
    # Reserve the next downbeat before filling the six-note turns.
    for t in sorted(rows,reverse=True):
        if t//B in drums:continue
        for c in list(rows[t]):
            if any(c in rows.get(t+j,{}) for j in range(1,9)):
                assert c not in lead.get(t,{})
                del rows[t][c]
    # Complete the ornaments from the inside out. Where all fingers
    # would be busy, borrow a short tap from the adjacent chord.
    for beat in sorted((THREE|SIX)-drums.keys()):
        for t in range(beat*B,(beat+1)*B,B//grid(beat)):
            if rows[t]:continue
            choices=[]
            for c in range(1,8):
                if any(u-9<t<u+max(9,d+4) for u,d in reserved[c]):continue
                collisions=[j for j in range(t-8,t+9) if c in rows.get(j,{})]
                if any(len(rows[j])<2 or j//B in drums for j in collisions):continue
                cost=sum(10+rows[j][c]+(4 if j%B==0 else 0) for j in collisions)
                choices.append((cost,abs(4-c),c,collisions))
            if choices:
                _,_,c,collisions=min(choices)
                for j in collisions:del rows[j][c]
                rows[t][c]=4 if beat>=396 else 0
    # Give the snare a wider response in the second and final refrain.
    for t in sorted(rows):
        b=t//M
        if not (99<=b<122 or 124<=b<140 or 173<=b<=198):continue
        beat=t//B
        if b in (132,134) and t%M<72:continue
        if not rows[t] or beat in drums or grid(beat)!=4:continue
        loud=(b in (106,112,113,118,119,121,130,131,136,137,138,177,178,182,183,187,188,189,190,194,196,198))
        for c in (range(7,0,-1) if beat%2 else range(1,8)):
            if len(rows[t]) >= ((5,3,4,3) if loud else ((5,3,3,3) if b>=173 else (5,2,3,2)))[t%B//6]:break
            if any(c in rows.get(t+j,{}) for j in range(-8,9)):continue
            if any(u-9<t<u+max(9,d+4) for u,d in reserved[c]):continue
            rows[t][c]=6 if (loud or b>=173) and t%B else (3 if t%B else 0)
        if loud:
            # Punch out the inner notes one half subdivision early.
            for c,d in rows[t].items():
                if c not in lead.get(t,{}) and c in (2,4,6) and d==6:
                    rows[t][c]=3
    # Carry selected chord tones across the next tap and leave a 32nd
    # for the re-grip in the denser responses.
    for t,row in rows.items():
        b=t//M
        if b in (132,134) and t%M<72:continue
        if grid(t//B)!=4 or t//B in drums:continue
        if not (56<=b<=73 or 99<=b<=121 or 124<=b<=139 or 173<=b<=198):continue
        for c,d in row.items():
            if c in lead.get(t,{}):continue
            if (c+t//24)%4 < (1 if b<99 else 2 if b<123 else 3) and d>=6:
                row[c]=d+3
            if b>=173 and d==0 and t%B in (6,18) and (c+t//6)%2==0:row[c]=9
            if b>=173 and d==3 and c in (1,3,5,7):row[c]=9
    upcoming=[10**6]*8
    notes=[]
    for t in sorted(rows,reverse=True):
        if any(a<=t<b for a,b in CUTS):continue
        cap=min(a-t for a,b in CUTS if a>t)
        beat=t//B
        for c,d in sorted(rows[t].items()):
            gap=upcoming[c]-t
            if gap<9 and not (beat in drums and gap>=6):
                assert c not in lead.get(t,{}),(t,c,gap)
                continue
            reset=8 if grid(beat)==3 else 4 if grid(beat)==6 else 6
            if grid(beat)==3 and t//M in (144,145,148,149,152,153) and d>=16:
                reset=4
            if d>0 and d%6==3 and reset==6:reset=3
            length=max(0,min(d,cap,gap-reset))
            # Land releases on one of the two musical grids at transitions.
            length-=length%(4 if grid(beat)!=4 else 3)
            if length<3:length=0
            notes.append((t,c,length))
            upcoming[c]=t
    return sorted(notes)

def shape(rows,lead):
    # Accents get thicker on each return, especially the snare and
    # offbeat bass. Leave the cutoffs clear.
    for t,row in sorted(rows.items()):
        b=t//M
        beat=t//B
        if b in (132,134) and t%M<72:continue
        if not row or beat in drums or grid(beat)!=4 or b<23 or b in (55,74,75,82,107,122,123,172,199,200) or 156<=b<173 or 43<=b<=46:continue
        k=t%B//6
        if b<56: target=(3,1,2,1)[k]
        elif b<99: target=(4,1,2,1)[k]
        elif b<108: target=(4,2,3,2)[k]
        elif b<123:target=(5,2,3,2)[k]
        elif b<140:target=(5,2,3,2)[k]
        elif b<192:target=(5,3,4,2)[k]
        else:target=(5,2,4,2)[k]
        order='1726354' if (beat+k)%2 else '7162534'
        for c in map(int,order):
            if len(row)>=target:break
            if c in row or any(c in rows.get(t+j,{}) for j in range(-8,9)):continue
            if any(u+lead[u][c]>t-5 for u in range(t-210,t) if c in lead.get(u,{})):continue
            if any(u+rows[u][c]>t-4 for u in range(t-48,t) if c in rows.get(u,{})):continue
            row[c]=0 if b<99 or k in (1,3) else (9 if k==0 else 6)
    # Keep the three/six-step phrases continuous even when a tied lead
    # removes a backing note. Relocate conflicts to a free finger.
    for beat in sorted(SIX|THREE):
        if beat in drums:continue
        step=B//grid(beat)
        for k,t in enumerate(range(beat*B,(beat+1)*B,step)):
            row=rows[t]
            blocked=set(c for j in range(-8,9) if j for c in rows.get(t+j,{}))
            for c in list(row):
                if c in lead.get(t,{}):continue
                if any(c in rows.get(t+j,{}) for j in range(-8,0)):del row[c]
            target=((4,3,3) if beat>=144*4 else (4,3,2))[k] if step==8 else ((4,2,2,2,2,1) if beat>=396 else (3,1,1,2,1,1))[k]
            for c in (range(1,8) if beat%2 else range(7,0,-1)):
                if len(row)>=target:break
                if c in row or c in blocked:continue
                if any(u+lead[u][c]>t-5 for u in range(t-210,t) if c in lead.get(u,{})):continue
                row[c]=(16 if k==0 and beat>=144*4 else 8 if k==1 else 0) if step==8 else ((8 if k%2==0 else 4) if beat>=396 else 0)

def render(notes):
    # Use the original timing points; no fake tempo or scroll changes.
    head=song.render([]).decode().replace('Version:Guiding Light','Version:'+VERSION)
    markers=next(line for line in head.splitlines() if line.startswith('Bookmarks:'))
    cues={int(x) for x in markers.split(':')[1].split(',')}
    cues.update(ms(b*M) for b in (56,108,140,156,173))
    cues.update(ms(t) for t in (46*M+B,153*M+64,168*M+72))
    head=head.replace(markers,'Bookmarks: '+','.join(map(str,sorted(cues))))
    head=head.replace('BeatDivisor: 8','BeatDivisor: 4')
    out=[]
    for t,c,d in notes:
        end=f'{ms(t+d)}:' if d else ''
        out.append(f'{(2*c-1)*512//14},192,{ms(t)},{128 if d else 1},0,{end}0:0:0:0:')
    return (head+'\r\n'.join(out)+'\r\n').encode('utf-8')

def build():
    DEST.write_bytes(render(compose()))
    with ZipFile(PACKAGE,'w',ZIP_DEFLATED) as z:
        for f in (DEST,DEST.with_name('Nautical Star.mp3')):
            z.write(f,f.name)

if __name__=='__main__':
    build()

