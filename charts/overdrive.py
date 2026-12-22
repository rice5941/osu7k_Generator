"""Zi Qiang Hao [Overdrive]. Two drum fills over the Limited Express leads."""
from zipfile import ZipFile, ZIP_DEFLATED

import express as base
from express import AUDIO, ROOT, M, pos, ms

DEST = base.DEST.with_name(base.DEST.name.replace('[Limited Express]', '[Overdrive]'))
PACKAGE = ROOT / 'Zi Qiang Hao 7K - Overdrive.osz'

# 24 ticks per quarter. On every beat the kick opens a gap, followed by
# four 32nds. Preserve the long notes already sounding at the bar line.
BURST = (0,12,15,18,21)
FILLS = {
    63: (
        '145 24 5 3 7',
        '24 7 2 5 3',
        '47 3 7 2 5',
        '34 17 3 4 5',
    ),
    94: (
        '1357 25 6 1 4',
        '25 6 2 5 3',
        '1467 27 3 5 4',
        '27 2 4 6 3',
    ),
    95: (
        '1257 46 137 256',
        '134 26 137 25',
        '1467 3 5 2 67 1 5 3',
        '46 2 7 1 46 3 5 1',
    ),
}
# Short tails let the accent decay while the roll travels to the other hand.
TAILS = {
    63: {(0,5):8, (12,2):6, (15,5):9, (24,2):8, (24,4):14,
         (36,7):6, (42,5):9, (48,4):12, (48,7):8, (60,3):6,
         (66,2):9, (72,4):8, (72,3):6},
    94: {(0,1):9, (12,5):8, (15,6):9, (24,2):8, (24,5):12,
         (36,6):6, (48,4):12, (48,7):6, (60,2):6, (63,3):12,
         (72,7):12, (72,2):6, (90,6):8},
}


def compose():
    notes = [n for n in base.compose() if n[0]//M not in FILLS]
    lead = base.voices()
    for bar, beats in FILLS.items():
        for beat, line in enumerate(beats):
            if bar == 95:
                offsets = range(0,24,6 if beat<2 else 3)
            else:
                offsets = BURST
            for offset, chord in zip(offsets,line.split(),strict=True):
                i = 24*beat+offset
                t = pos(bar)+i
                for c in map(int,chord):
                    d = TAILS.get(bar,{}).get((i,c),0)
                    notes.append((t,c,lead.get(t,{}).get(c,d)))
    return sorted(notes)


def render(notes):
    return base.render(notes).replace(b'Version:Limited Express',b'Version:Overdrive')


def build():
    DEST.write_bytes(render(compose()))
    with ZipFile(PACKAGE,'w',ZIP_DEFLATED) as z:
        for path in (DEST,AUDIO):
            z.write(path,path.name)


if __name__ == '__main__':
    build()
