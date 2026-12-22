"""Kill Them All [Ricochet]. Give the vocal accents and the snare different weights."""
from collections import defaultdict
from zipfile import ZIP_DEFLATED, ZipFile

import crossfire as prev
from crossfire import ROOT, AUDIO, M, ms

DEST = prev.DEST.with_name(prev.DEST.name.replace('[Crossfire]', '[Ricochet]'))
PACKAGE = ROOT / 'Kill Them All 7K - Ricochet.osz'

# One line per bar. Each word contains the keys at a Crossfire attack.
# First assign the existing holds, longest first. Remaining keys are taps.
# Double spaces divide the beats. The two English rakes stay verbatim.
TRIPLETS = """
    62157 47 53  2317 1745 52  417 72 356  2671 345 1357
    21746 5 513  367 7145 63  31724 65 25  76 4125 51367
    742 25 3146  625 134 325  5617 71234 356  2517 14 63
    12357 467 1  7315 52 71246
"""

RAP = """
    3617 75 26 417  57136 32 461 2  6341 517 743 36  217 67 4135 357
    671 21 35 1347  51726 3 312 57  47126 51 46 613  4157 723 256 3
    51376 642 237 41  1267 36 347 7125  145 6 463 317  127 356 1627 235
    6517 43 713 2  14527 73 435 152  26 3 5 1 4 3176 456  72 1 4 6 2461 135
    45367 721 16 63  47135 65 237 67  2451 137 375 145  617 43 1257 53
    3617 2 421 67  5372 24 716 6  347 7125 461 235  5371 1 2637 135
    5127 74 623 137  6715 253 1347 5  3157 462 527 71  452 26 7136 32
    476 65 213 357  6172 24 5137 74  52 3 4 6 7 1632 742  13 6 4 2 3 2465 357
    31724 6 721 15  453 367 5127 26  6173 53 12 435  5317 416 376 12
    725 36 3615 42  5126 346 327 46  67 23 4135 27  61473 5 715 234
    251 46 763 3  5716 12 436 26  423 76 61 435  32157 1 5724 12
"""


def compose():
    rows = defaultdict(list)
    for t, c, d in prev.compose():
        rows[t].append((c, d))
    for (start, end, _, _), score in zip(prev.PARTS, (TRIPLETS, RAP), strict=True):
        ticks = sorted(t for t in rows if start <= t < end)
        for t, word in zip(ticks, score.split(), strict=True):
            keys = list(map(int, word))
            assert len(set(keys)) == len(keys) and all(1 <= c <= 7 for c in keys)
            lengths = sorted((d for _, d in rows[t] if d), reverse=True)
            assert len(lengths) <= len(keys)
            rows[t] = list(zip(keys, lengths + [0]*(len(keys)-len(lengths)), strict=True))
    return sorted((t,c,d) for t,row in rows.items() for c,d in row)


def render(notes):
    return prev.render(notes).replace(b'Version:Crossfire', b'Version:Ricochet')


def build():
    DEST.write_bytes(render(compose()))
    with ZipFile(PACKAGE,'w',ZIP_DEFLATED) as archive:
        for path in (DEST,AUDIO):
            archive.write(path,path.name)


if __name__ == '__main__':
    build()
