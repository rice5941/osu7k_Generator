"""Predatory [Recoil]. Move only the repeated fingers in the vocal break."""
from zipfile import ZipFile, ZIP_DEFLATED

import overtone
import predatory
from predatory import ROOT, AUDIO, M, ms

VERSION='Recoil'
DEST=AUDIO.with_name(f'Aitsuki Nakuru - Predatory (Codex) [{VERSION}].osu')
PACKAGE=ROOT/f'Predatory 7K - {VERSION}.osz'

# Ticks from the first syllable. Each replacement preserves the note's
# duration, including taps, and all the sustained voices keep their lanes.
START=84*M
END=86*M
MOVES={
    # Keep one short accent on key 2, then release the right hand.
    16:{5:6}, 24:{6:5},
    # Pass the repeated pair from fingers 1+3 to 4+7. Key 7 then stays down.
    80:{7:5}, 88:{5:3,6:4}, 96:{1:2,6:5},
    # Single doubles under the sustained 7, with room before the resolution.
    104:{4:6}, 112:{1:2}, 120:{2:1,5:4}, 128:{4:3,5:6}, 136:{2:1,6:5},
}

def compose():
    return sorted((t,MOVES.get(t-START,{}).get(c,c),d) for t,c,d in overtone.compose())

def render(notes):
    return predatory.render(notes,VERSION,overtone.second.accents()|overtone.score()[2])

def build():
    DEST.write_bytes(render(compose()))
    with ZipFile(PACKAGE,'w',ZIP_DEFLATED) as z:
        for file in (DEST,AUDIO):z.write(file,file.name)

if __name__=='__main__':build()
