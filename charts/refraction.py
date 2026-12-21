"""Predatory [Refraction] — second score, based on Afterimage review revision 12."""
from collections import defaultdict
from zipfile import ZipFile, ZIP_DEFLATED
import predatory as first
from predatory import ROOT, AUDIO, M, S, ms

VERSION='Refraction'
DEST=AUDIO.with_name(f'Aitsuki Nakuru - Predatory (Codex) [{VERSION}].osu')
PACKAGE=ROOT/f'Predatory 7K - {VERSION}.osz'

# Half-open edit windows, in sixteenths from the first downbeat.
EDITS=[(18*16,33*16+3),(49*16-1,50*16),(57*16+8,58*16),
       (70*16,78*16),(79*16+8,80*16+4),(81*16+14,82*16+10),
       (83*16+12,86*16+4),(92*16+4,106*16),(122*16,137*16)]

def edited(t):
    return any(a*S<=t<b*S for a,b in EDITS)

# Bass sustains are intentionally longer than the moving eighth-note chords.
VERSE={
 18:'0:7:10 8:2:7',19:'0:5:11 8:1:6',20:'0:1:13 12:7:5',
 21:'0:6:12 8:3:3',22:'0:2:10 8:6:8',23:'0:3:11 8:7:6',
 24:'0:6:14 12:1:4',25:'0:2:10 8:7:7',26:'0:2:12 6:1:8',
 27:'0:2:9 8:6:6',28:'0:2:12 10:7:6',29:'0:6:13 8:3:6',
 30:'0:7:13 8:1:7',31:'0:3:10 8:5:7',32:'0:1:14 10:6:5',33:'0:2:6',
}
# Each digit is the size of one attack. One group per beat.
SOLO=[
 '5332 4242 3343 5232','4243 3332 5233 4242',
 '5332 4333 5242 3343','4242 3232 5332 3343',
 '5243 3343 4242 5232','4333 5232 4242 3333',
 '5342 4243 5242 4333','4243 5342 3232 3232',
]
# Attacks on stressed syllables keep one or two fingers between chords.
# Short gates stop 40ms before the next strike on the same key.
JACKS={
 84:'4/26 6/25 8/23 10/47 12/47 14/57',
 85:'0/16 2/13 4/15 6/45 8/56 11/36 14/26',
 86:'0/37 2/35',
 92:'4/57 6/47 8/37 10/26 12/16 14/15',
 93:'0/24 2/25 4/23 6/16 8/56 10/46 12/25 14/35',
 94:'0/57 2/47 4/24',
}
# Last harp figure: bass, paired treble strings, then two descending plucks.
# The existing long vowel on key 6 rings right through the first arpeggio.
OUTRO={
 130:'0:1:11 4:2:6 4:4:9 6:5:1 6:7:3 8:3:3 8:5:2 10:7:3 12:2:2 12:5:3 14:1:1 15:3:1',
 131:'0:2:12 0:4:4 4:1:5 4:3:6 5:5:3 6:6:5 6:7:3 8:4:3 10:5:2 10:1:4 12:3:3 12:6:3 14:2:2 15:4:1',
 132:'0:1:11 0:3:4 0:5:6 4:2:6 4:7:5 6:3:6 6:6:4 8:4:3 10:5:4 12:2:3 12:6:6 14:1:1 15:4:1',
 133:'0:3:11 0:7:3 2:4:6 4:1:5 4:5:6 6:6:5 6:2:1 8:7:3 8:2:7 10:4:2 12:1:2 12:5:3 14:3:1 15:6:1',
 134:'0:2:10 0:5:8 0:7:4 4:1:7 4:3:6 6:4:5 6:6:3 8:7:3 10:5:4 12:2:3 12:4:2 14:1:1 15:3:1',
 135:'0:2:2 0:5:2 1:4:1',
}

def layout():
    fixed=defaultdict(dict)
    widths={}
    # Freeze the first score outside the marked phrases, including tails.
    for t,c,d in first.compose():
        if not edited(t):
            fixed[t][c]=d
    _,old_widths=first.layout()
    for t,w in old_widths.items():
        if edited(t) and 78*M<=t<130*M and t//M!=105:
            widths[t]=w
    def put(t,c,d):
        assert c not in fixed[t],(t//M,t%M/S,c)
        fixed[t][c]=d
    def chord(bar,slot,keys,hold=0):
        for c in map(int,keys):put(bar*M+round(slot*S),c,round(hold*S))
    def widths_for(bar,pattern):
        for j,w in enumerate(pattern.replace(' ','')):
            if int(w):widths[bar*M+j*S]=int(w)

    for t,c,d in first.read_part(first.LEAD):
        if edited(t) and t<130*M:put(t,c,d)
    for t,c,d in first.read_part(first.BED):
        if edited(t) and 78*M<=t<130*M:put(t,c,d)
    for t,c,d in first.read_part(VERSE|OUTRO):put(t,c,d)

    for i,row in enumerate(('42333232','43234233','42324233','33234323',
                            '43233243','42334323','43324332','43234323',
                            '43234233','42334332','43234323','43324233',
                            '43234233','43324323','43234333','43')):
        widths_for(18+i,'0'.join(row))

    for b in range(18,33):
        for slot in (0,4,8,12):
            t=b*M+slot*S
            widths[t]=min(5,widths[t]+1)
    for b in (19,23,27,31):
        for slot in (11,13):widths[b*M+slot*S]=1
    chord(48,15,'2',1)
    # C6 E6 G6 Bb6 C7 Db7 C7 Bb6, overlapping as the chimes decay.
    for i,(key,gate) in enumerate(zip('12456765',(5,5,5,5,3,4,3,1.5))):
        chord(49,2*i,key,gate)
    chord(49,12,'3',3)
    # The same bell returns before the final hook. Sustain its lower harmony.
    fixed[104*M+6*S][1]-=3
    for i,(key,gate) in enumerate(zip('12456765',(7,6,5,6,3,5,3,1.5))):
        chord(105,2*i,key,gate)
    chord(105,4,'3',5)
    chord(105,12,'2',3)
    # Two-voiced ascending run, preserving every sixteenth.
    for i,keys in enumerate(('15','26','357','14','25','36','27','146')):
        chord(57,8+i,keys,1.5 if i in (0,2,4) else 1 if i in (1,5) else 0)

    # Keep the bass and answering lead tied through the 32nd cut-ins.
    ties={
        70:'0:2:6 8:1:5 12:5:4',
        71:'0:7:6 8:6:5 12:2:4',
        72:'0:1:5 8:3:6 12:7:5',
        73:'0:4:7 8:6:6 12:1:4',
        74:'0:3:6 4:7:5 8:2:5 12:5:5',
        75:'0:6:6 4:1:5 8:5:6 12:3:5',
        76:'0:2:7 4:6:5 8:4:5 12:7:4',
        77:'0:1:6 4:5:6 8:3:6',
    }
    for t,c,d in first.read_part(ties):
        put(t,c,d)
    for i,row in enumerate(SOLO):widths_for(70+i,row)
    for b,slots in first.FLICKS.items():
        if 70<=b<78:
            for slot in slots:widths[b*M+slot*S+3]=1

    # Answer the two bent ornaments with the same arch and sustained top.
    for b in (79,83):
        for slot,key,d in [(12,'3',1.5),(13,'5',1),(14,'6',4),(15,'5',1.5),
                           (16,'2',1.5),(17,'3',1),(18,'5',1.5),(19,'3',1)]:
            chord(b,slot,key,d)
    for slot,key,d in [(14,'6',1),(15,'7',4),(16,'5',1.5),(17,'3',1),
                       (18,'5',1.5),(19,'6',1),(20,'7',1.5),(21,'5',1),(22,'6',2)]:
        chord(81,slot,key,d)
    for b,seq in JACKS.items():
        for item in seq.split():
            slot,keys=item.split('/')
            t=b*M+int(slot)*S
            for c in map(int,keys):
                if c not in fixed[t]:put(t,c,9 if int(slot)%4 else 6)
            widths[t]=max(widths.get(t,0),4 if int(slot)%4==0 else 3)

    for t in range(94*M,105*M,S):widths.setdefault(t,1)
    for b in range(122,130):
        for i in (0,3,6,9,12,14):
            t=b*M+i*S
            widths[t]=min(5,widths[t]+1)
    # Short scratch, isolated tick, then a broadening crackle and hard cutoff.
    for slot,keys,d in [(3.25,'12467',1),(8.75,'35',.75),(11.75,'2',0),
                        (12.75,'46',2.5),(13.5,'17',2),(14,'35',1.5),
                        (15,'2',1),(16,'47',1),(17.5,'15',1.5),(18.5,'36',1.5),
                        (22.5,'12467',0)]:
        chord(135,slot,keys,d)
    for t,row in fixed.items():widths[t]=max(len(row),widths.get(t,0))
    return fixed,widths

def gate_rate(t,default):
    b=t//M
    if 18<=b<34:return 78 if t%24==0 else 53
    if 70<=b<78:return (98,91,96,87)[(t%M)//24] if t%6==0 else 0
    if 94<=b<105:return 60 if t%12==0 else 36
    if 122<=b<130:return max(default,84)
    return default

def compose():
    return first.compose(layout(),gate_rate)

# Emphasise the sung attacks. The intervening beat still sounds under them.
def accents():
    levels={}
    for b,seq in JACKS.items():
        for item in seq.split():
            t=b*M+int(item.split('/')[0])*S
            levels[t]=21
            if t<94*M:levels[t+S]=11
    for b in (79,83):
        for i,volume in enumerate((18,15,20,13,21,17,22,14,20,14,18,13)):
            levels[b*M+(8+i)*S]=volume
    for slot in (14,15,18,19,20,22):levels[81*M+slot*S]=20
    for slot,v in [(3.25,20),(8.75,13),(11.75,7),(12.75,14),(13.5,16),
                   (14,19),(15,15),(16,10),(17.5,8),(18.5,7),(22.5,18)]:
        levels[135*M+round(slot*S)]=v
    return levels

def render(notes):
    return first.render(notes,VERSION,accents())

def build():
    DEST.write_bytes(render(compose()))
    with ZipFile(PACKAGE,'w',ZIP_DEFLATED) as z:
        for file in (DEST,AUDIO):z.write(file,file.name)

if __name__=='__main__':build()
