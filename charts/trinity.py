"""Nautical Star [Trinity]. The three voices are musical parts, not singer IDs."""
from collections import defaultdict
from zipfile import ZipFile, ZIP_DEFLATED
import polaris as p
from polaris import B, M, ms, ROOT, grid

DEST = ROOT/'songs'/'La priere - Nautical Star (Codex) [Trinity].osu'
PACKAGE = ROOT/'Nautical Star 7K - Trinity.osz'
# Vocal score. Three columns for three parts. Each token is
# onset within bar : lane : held sixteenths. Durations may cross barlines.
# The part that carries the lyrics moves from hand to hand.
score = {
 15: ('12:2:2 14:3:2','',''),
 16: ('0:2:6 6:5:5 10:3:2 12:2:9','',''),
 17: ('','10:5:2 12:6:2 14:4:2',''),
 18: ('','0:5:6 6:6:3 10:4:2 12:5:9',''),
 19: ('','','10:4:2 12:3:2 14:5:2'),
 20: ('','','0:4:4 4:3:2 6:5:6 12:6:2 14:4:6'),
 21: ('10:2:10','10:6:8','10:4:7'),
 22: ('6:1:6 14:2:5','4:5:4 8:6:5 14:7:4','2:3:4 6:4:3 10:3:3 14:5:4'),
 23: ('10:2:4 14:3:2','',''),
 24: ('0:2:4 4:3:4 8:5:4 12:2:14','',''),
 25: ('','6:5:4 10:6:4 14:4:2',''),
 26: ('','0:5:4 4:6:4 8:4:3 12:6:14',''),
 27: ('','','2:3:3 6:4:4 10:2:4 14:3:3'),
 28: ('','','2:5:4 6:4:4 10:3:4 14:6:7'),
 29: ('','','6:4:8 14:5:4'),
 30: ('','','2:4:4 6:6:4 10:3:3 14:5:4'),
 31: ('0:2:4 4:3:3 8:2:13','14:6:6','14:4:5'),
 32: ('10:3:6','6:5:4 10:7:5','4:3:4 8:4:6'),
 33: ('0:2:10 12:2:6','0:6:9 8:5:4 12:7:5','0:4:10 12:6:6'),
 34: ('4:3:8','4:5:7','4:2:8 14:4:4'),
 35: ('','','2:5:4 6:3:4 10:4:4 14:5:11'),
 36: ('12:2:4','',''),
 37: ('0:3:5 6:2:4 10:5:4 14:3:4','',''),
 38: ('2:6:7','12:5:4',''),
 39: ('','0:6:4 4:3:5 10:5:4 14:6:4',''),
 40: ('','2:4:4 6:5:4 10:6:5',''),
 41: ('8:1:9 14:3:4','0:5:5 8:6:10','8:4:9 14:5:4'),
 42: ('4:2:6 12:3:23','0:7:6 8:6:3 12:6:22','4:4:6 12:4:20'),
 44: ('4:1:14','2:7:19','4:3:12'),
 45: ('4:2:10','8:6:6','2:5:6 10:4:4'),
 # Second verse. The opening harmony is wide in the stereo difference.
 84: ('2:2:4 6:3:4 10:2:8','2:6:10 10:5:7','4:4:12'),
 85: ('2:3:3 6:2:5','2:7:8','2:5:9'),
 86: ('2:1:10 10:2:7','2:5:4 6:6:4 10:5:8','4:3:11'),
 87: ('2:2:8','2:6:3 6:5:5','2:4:9'),
 88: ('2:2:6 10:3:7','4:6:10 10:7:6','2:4:4 6:5:4 10:4:8'),
 89: ('2:1:9','2:6:4 6:5:5','2:3:3 6:4:6'),
 90: ('0:2:9 8:1:7','0:5:8 8:6:6','0:4:6 8:3:4 12:4:5'),
 91: ('0:2:6 8:3:8','0:6:10 8:5:7','2:4:4 8:7:6'),
 92: ('4:2:5 10:3:4 14:4:6','',''),
 93: ('4:2:6 10:3:4 14:6:5','',''),
 94: ('','4:5:4 8:6:4 12:4:5',''),
 95: ('','2:5:4 6:7:5','12:3:4'),
 96: ('8:1:10','8:6:9','0:4:4 4:2:4 8:3:8'),
 97: ('0:2:9 8:3:6','0:5:8 8:6:6','0:4:6 8:4:7'),
 98: ('0:1:8 8:2:7','0:6:6 8:7:8','0:4:5 8:5:6'),
 # Exposed bridge: three solo phrases, then the harmony resolves together.
 156: ('3:2:5 8:3:6 14:5:6','',''),
 157: ('4:3:7 12:2:6','',''),
 158: ('2:4:5 8:6:4 12:5:14','',''),
 159: ('','12:6:5',''),
 160: ('','2:5:4 6:6:5 12:3:5',''),
 161: ('','2:5:4 6:7:5 12:6:4',''),
 162: ('','0:4:4 4:5:4 8:6:16',''),
 164: ('','','2:3:4 6:4:7 14:2:4'),
 165: ('','','6:5:6 12:4:8'),
 166: ('','','4:3:4 8:5:5 14:4:4'),
 167: ('','','2:6:4 6:3:4 10:5:5'),
 168: ('0:2:5 6:3:4 12:2:26','0:6:5 6:7:4 12:6:27','0:4:5 6:5:5 12:4:25'),
}

def voices():
    result={}
    for b,parts in score.items():
        for i,part in enumerate(parts):
            for token in part.split():
                k,c,d=map(int,token.split(':'))
                t=b*M+k*6
                assert t%B%(B//grid(t//B))==0,(b,token)
                assert (t,c) not in result
                result[t,c]=(6*d,i)
    return result

# Backing in exposed passages. Arpeggio, piano and bass are separate from
# the vocal lanes. Offbeat kicks in bar 18 and the bridge bass are retained.
piano={
 15:'0:147:2 4:6:4 8:2:3 14:5:2',
 16:'0:16:6 4:7:3 8:4:4 14:1:4',
 17:'0:57:6 6:1:3 8:3:2 12:2:3',
 18:'0:17:2 3:3:2 6:1:2 8:3:2 9:7:2 12:1:2 14:7:2',
 19:'0:13:6 4:2:3 6:4:2 8:7:4',
 20:'0:16:5 4:7:3 8:2:5 12:1:3',
 21:'0:27:5 4:4:3 8:3:2 14:7:4',
 22:'0:1:4 6:7:3 10:5:2 14:1:2',
 43:'0:17:8 8:3:6 12:5:6 14:7:2',
 44:'0:4:4 4:5:4 8:2:5 12:6:4',
 45:'0:4:4 4:3:4 8:1:5 14:37:0',
 156:'8:56:6 14:1:2',
 157:'0:17:4 4:6:2 6:4:2 8:5:4 12:7:4 14:3:2',
 158:'0:16:6 8:3:4 10:2:2 12:7:4 14:4:2',
 159:'0:13:6 4:6:2 6:4:2 8:2:6 12:5:4',
 160:'0:14:6 4:3:4 8:2:6 12:7:4 14:4:2',
 161:'0:13:5 4:4:3 6:2:3 8:5:6 12:3:4 14:1:2',
 162:'0:27:6 2:3:3 4:1:5 8:4:8 12:2:5 14:5:3',
 163:'0:13:6 2:5:2 4:4:3 8:7:4 10:3:2 12:6:2 14:2:2',
 164:'0:17:6 4:6:3 8:25:8 12:7:4 14:5:2',
 165:'0:36:6 4:4:2 6:1:3 8:37:4 10:2:2 12:6:3',
 166:'0:27:6 4:6:4 8:14:8 12:7:4 14:2:2',
 167:'0:25:4 4:4:2 6:7:3 8:26:4 10:1:2 12:4:3 14:3:2',
 168:'0:17:4 2:5:2 4:4:2 8:16:4 12:7:6',
 169:'0:1:5 4:5:3 6:7:3 8:3:5 10:1:2 12:5:4',
 170:'0:3:4 4:7:3 6:1:3 8:5:0',
 171:'0:25:4 4:6:2 6:4:2',
}

# At the recurring vocal peaks change hand shape on selected returns.
# Remap the whole chord stream including releases, not just the chord head.
returns={51:(7,6),99:(4,6),124:(1,3),193:(7,6)}

def compose():
    lead=voices()
    rows=defaultdict(dict)
    for t,c,d in p.compose():
        b=t//M
        if b in piano or 84<=b<=90:continue
        if b in score:
            if t//B not in p.SIX:
                # Preserve bass attacks and guitar syncopation under the lead.
                if b==91 and t%M<48:continue
                if d>=30:d=12
                if b in (31,32,33,34) and t%12==6 and c==4:continue
        for bar,(a,z) in returns.items():
            if bar*M<=t<(bar+2)*M:
                c={a:z,z:a}.get(c,c)
        rows[t][c]=d
    for b,tokens in piano.items():
        p.u.tune(rows,b,tokens)
    # Keeptime in the first verse and second verse. Sharp hi-hat strokes
    # are short, with a separate syncopated bass figure underneath.
    for b in [*range(15,23),*range(84,92)]:
        for k,c in enumerate(([7,3,6,4,1,5,3,6] if b%2 else [1,5,2,4,7,3,6,4])):
            if b==15 and k<2 or b==91 and k>=4:continue
            t=b*M+12*k
            rows[t].setdefault(c,0)
            if 84<=b<=91 and not k%2:
                rows[t].setdefault((1,4,7,3)[k//2],6 if b>=90 else 0)
    # Only the last eighth of each verse phrase carries a bass pickup here.
    p.u.tune(rows,84,'0:17:3')
    p.u.tune(rows,90,'0:17:4 8:57:3')
    p.u.tune(rows,91,'0:15:4 8:1:4 12:6:4')
    # Allocate explicit melody and harmony before drums. No accompaniment
    # is allowed to cut the end of a sung note.
    reserved=set()
    for (t,c),(d,i) in lead.items():
        for pos in range(t-8,t+d+6):
            reserved.add((pos,c))
    displaced=[]
    for t,row in sorted(rows.items()):
        for c in list(row):
            if (t,c) in reserved:
                d=row.pop(c)
                if (t,c) not in lead or t%12==0:
                    displaced.append((t,c,d))
    for (t,c),(d,i) in lead.items():
        rows[t][c]=d
    # Preserve accents at their actual time. Prefer a free finger on the
    # same hand. Avoid adding a fourth voice to every sung consonant.
    for t,c,d in displaced:
        b=t//M
        cap=(3 if t%B==0 else 2) if b in piano or 84<=b<=91 else (4 if t%B==0 else 3)
        if len(rows[t])>=cap:continue
        for lane in sorted(range(1,8), key=lambda l:abs(l-c)):
            if (t,lane) in reserved:continue
            if any(lane in rows.get(t+j,{}) for j in range(-8,9)):continue
            if any(lane in rows.get(t-j,{}) and rows[t-j][lane]+4>j for j in range(9,49)):continue
            rows[t][lane]=d
            break
    # Give the six-note turns a clear path between the vocal attacks.
    for b,offset,keys in [(30,72,'1 2 4 35 7 6'),(42,48,'16 3 5 7 1 5'),
                          (98,72,'1 3 4 6 1 3')]:
        for i,lanes in enumerate(keys.split()):
            t=b*M+offset+4*i
            rows[t]={int(c):lead.get((t,int(c)),(0,None))[0] for c in lanes}
            for c in rows[t]:
                for j in range(t-8,t+9):
                    if j!=t and (j,c) not in lead:rows.get(j,{}).pop(c,None)
    result=[]
    after=[10**6]*8
    for t in sorted(rows,reverse=True):
        if any(a<=t<b for a,b in p.u.CUTS):continue
        cap=min(a-t for a,b in p.u.CUTS if a>t)
        for c,d in rows[t].items():
            gap=after[c]-t
            if gap<9 and not (p.START<=t<p.STOP or t//B in p.u.drums):
                assert (t,c) not in lead
                continue
            if d>gap-3:d=max(0,gap-6)
            length=min(cap,d)
            if (t,c) in lead:assert length==lead[t,c][0],(t//M,t%M,c,length,lead[t,c])
            result.append((t,c,length))
            after[c]=t
    # As the backing joins the singers, take short percussion off the
    # 1-4-7 hold. Leave the actual sung durations and attack times intact.
    held={}
    final=[]
    for t,c,d in sorted(result):
        b=t//M
        if c in (1,4,7) and d:
            held={k:j for k,j in held.items() if final[j][0]+final[j][2]>t}
            held[c]=len(final)
        final.append((t,c,d))
        if len(held)==3 and (b in score or b in piano or 84<=b<=91 or
                             any(a<=b<a+2 for a in returns)):
            choices=[(final[j][2],k,j) for k,j in held.items()
                     if final[j][:2] not in lead and final[j][2]<=18]
            if choices:
                _,k,j=min(choices)
                final[j]=(*final[j][:2],0)
                del held[k]
    return final

def render(notes):
    raw=p.render(notes).replace(b'Version:Polaris',b'Version:Trinity')
    line=next(l for l in raw.splitlines() if l.startswith(b'Bookmarks:'))
    cues={int(x) for x in line.split(b':')[1].split(b',')}
    cues.update(ms(t) for t in [15*M+72,21*M+60,24*M+72,31*M+48,41*M+48,
                                 84*M+12,88*M+12,96*M+48,156*M+18,168*M])
    return raw.replace(line,b'Bookmarks: '+b','.join(str(x).encode() for x in sorted(cues)))

def build():
    DEST.write_bytes(render(compose()))
    with ZipFile(PACKAGE,'w',ZIP_DEFLATED) as z:
        for path in (DEST,DEST.with_name('Nautical Star.mp3')):
            z.write(path,path.name)

if __name__=='__main__':
    build()
