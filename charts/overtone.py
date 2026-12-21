"""Predatory [Overtone]. Handwritten replacements for Refraction review 8.

96 ticks per bar. In a row, 16:9 means keys 1+6 held for nine ticks,
and 247 means a chord of taps. No automatic filling around vocal pauses.
"""
from zipfile import ZipFile, ZIP_DEFLATED
import predatory as first
import refraction as second
from predatory import ROOT, AUDIO, M, S, ms

VERSION='Overtone'
DEST=AUDIO.with_name(f'Aitsuki Nakuru - Predatory (Codex) [{VERSION}].osu')
PACKAGE=ROOT/f'Predatory 7K - {VERSION}.osz'

# (bar, first tick, tick step, chords, hit volumes). Replace up to the
# next group or bar line, keeping the previous score everywhere else.
PARTS=[
    # High pedal, then the bass enters at the foot of the 1..7 staircase.
    (57,30,6,[
        '4 7:48','2:12 5','4',
        '1:39 5:9','26:6','35:9','4 6:6',
        '25:9','36:6','27','146',
    ],[18,20,15,21,17,19,17,19,17,20,18]),
    # The second answer has two interlocking holds under the soprano.
    (65,36,6,[
        '2:54','15','4:42','15:9','6','57:9',
        '16:9','37:9','156:9','3:9',
    ],[20,15,21,15,17,16,20,15,18,14]),

    # Eight quarter-note brass hits. Every intervening sixteenth remains.
    (66,0,6,[
        '146:9 2:42 7','35:9','14:9','5',
        '1367:9','45:9','37:9','4',
        '1267:9 5:36','34:9','27:9','3',
        '1246:9','7','34:9','25',
    ],[24,12,16,12]*4),
    (67,0,6,[
        '1347:9 6:42','25','37:9','4',
        '127:9 5','3','45:9','2',
        '1467:9 3:36','25:9','16:9','5',
        '12467:9','5','24','35:9',
    ],[24,12,16,12]*4),
    # Four eighth-note punches, then two beats of 32nds. Alternating
    # chord accents give the hands room to travel through the roll.
    (68,0,12,[
        '1267:9 4:18','1357:9 6','2356:9 7:18','12456:9',
    ],[23,23,23,24]),
    (68,48,3,[
        '137:6','5','2','6', '147:6','3','5','2',
        '167:6','3','4','5', '127:6','6','3','5',
    ],[22,11,14,11,21,11,14,11,22,11,14,11,23,13,16,14]),

    # The ornament blooms into the held upper partial around
    # 104.15s. Keep the ornament moving below it, past the bar line.
    (79,48,6,[
        '12:9 4:30 7:45','3:12 5','12:6','6:42',
        '23:9','5:6','1','5:9',
    ],[20,13,18,21,20,14,19,14]),
    # The pitch under the high answer moves before the sustained crest.
    (81,48,6,[
        '1:36 2 3:30 4:9','5:9','4 7:57','2',
        '45:9','6:15','5:6','3',
    ],[20,14,20,14,18,21,16,15]),

    # Seven syllabic chords: three, three, resolution. The overlapping
    # shields move from the left to the right as the shared keys change.
    (84,0,8,[
        '1:45 2:5 4','23:5 5','25:5 7:13',
        '46:5 3','36:5 7','246:5',
    ],[22,19,20,22,19,20]),
    (84,48,24,['1257:18 3:21'],[24]),
    # Eleven more syllables, in groups of three, three, three, two.
    (84,72,8,['2:21 46:5 7','136:5 7','15:5 67'],[22,19,20]),
    (85,0,8,[
        '14:5 6 7:42','134:5','135:5',
        '25:5 6','245:5','246:5',
    ],[22,19,20,22,19,20]),
    (85,48,24,['1:18 235:15 6:21','2:18 4:21 157:15'],[23,24]),

    # The next vocal phrase uses six notes per beat. Read every second
    # onset as the syllabic pulse. Leave air over the two held vowels.
    (92,0,4,[
        '1:57 45:9','6','37:6','5','46:6','2',
        '57:6','3','46:6','2','5','7',
    ],[22,11,19,11,19,11,22,11,19,11,19,11]),
    (92,48,12,['3:18 46:9','127:9'],[23,16]),
    (92,72,4,['45:9 6','2','37:6','1','56:6','2'],[22,11,19,11,19,11]),
    (93,0,4,[
        '34:9 7:42','1','25:6','6','34:6','1',
        '25:6','6','13:6','4','25:6','6',
    ],[22,11,19,11,19,11,22,11,19,11,19,11]),
    (93,48,8,['13:12 7','246:9','15:5'],[23,15,17]),
    (93,72,24,['2:24 36:18 7:12'],[23]),
]

def score():
    replacements={}
    levels={}
    starts={}
    for bar,offset,step,rows,volumes in PARTS:
        starts[bar]=min(starts.get(bar,M),offset)
        for i,(row,level) in enumerate(zip(rows,volumes,strict=True)):
            t=bar*M+offset+i*step
            assert t//M==bar and t not in replacements
            keys={}
            for group in row.split():
                shape,_,duration=group.partition(':')
                for c in map(int,shape):
                    assert c not in keys
                    keys[c]=int(duration or 0)
            replacements[t]=keys
            levels[t]=level
    return starts,replacements,levels

def compose():
    starts,rows,_=score()
    notes=[n for n in second.compose() if n[0]%M<starts.get(n[0]//M,M)]
    notes.extend((t,c,d) for t,row in rows.items() for c,d in row.items())
    return sorted(notes)

def render(notes):
    return first.render(notes,VERSION,second.accents()|score()[2])

def build():
    DEST.write_bytes(render(compose()))
    with ZipFile(PACKAGE,'w',ZIP_DEFLATED) as z:
        for file in (DEST,AUDIO):z.write(file,file.name)

if __name__=='__main__':build()
