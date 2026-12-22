"""Kill Them All [Crossfire] — move fingers only, retaining every Backlash attack and tail."""
from collections import defaultdict
from zipfile import ZipFile, ZIP_DEFLATED

import backlash
from venom import M, ROOT, AUDIO, ms, render as render_constant

DEST = backlash.DEST.with_name(backlash.DEST.name.replace('[Backlash]', '[Crossfire]'))
PACKAGE = ROOT / 'Kill Them All 7K - Crossfire.osz'

# Each word is one existing chord. Read its digits in order of increasing
# Backlash lane. Move each note including its full LN duration to that lane.
# The first 12th chord (38.364) and the return at 113.041 remain unchanged.
# One line per bar, including staggered vocal attacks in bars 78 and 82.
PARTS = (
    (32*M, 35*M+48, 8, """
        13467 125 35 4317 175 35 1347 275 26 1567 143 265
        2457 137 35 1564 137 72 14562 375 36 4167 215 357
        1347 516 253 2146 356 37 12467 315 52 7362 174 16
        23467 153 25 7426 361 157
    """),
    (75*M, 86*M, 6, """
        1357 146 726 52 135 634 162 27 7314 356 461 71 723 643 165 17
        367 315 157 27 6245 36 734 17 164 526 274 71 2415 53 376 157
        12354 376 261 71 726 245 315 71 2476 125 345 37 2617 153 625 427
        167 154 532 73 12475 23 154 17 26 3 5 1 4 1367 456 27 1 4 6 1246 135
        37546 127 236 16 147 367 235 15 1267 357 634 16 3517 254 267 16
        137 527 264 16 1753 27 246 16 172 736 534 51 2617 63 723 157
        1563 743 127 16 362 257 315 17 7352 264 165 17 427 251 356 137
        427 652 163 17 34267 53 215 17 25 3 4 6 7 1326 247 31 6 4 2 3 2546 357
        1237 156 452 27 174 126 367 53 1256 274 137 15 257 236 164 71
        4357 63 216 51 6253 37 427 62 136 37 247 52 36415 17 374 135
        1275 73 463 16 157 27 264 16 1542 53 376 71 351 25 267 17
    """),
)


def compose():
    rows = defaultdict(list)
    for t, c, d in backlash.compose():
        rows[t].append((c, d))
    for a, z, _, part in PARTS:
        ticks = sorted(t for t in rows if a <= t < z)
        for t, word in zip(ticks, part.split(), strict=True):
            keys = list(map(int, word))
            assert len(set(keys)) == len(keys) and all(1 <= c <= 7 for c in keys)
            rows[t] = [(key, d) for key, (_, d) in zip(keys, rows[t], strict=True)]
    return sorted((t, c, d) for t, row in rows.items() for c, d in row)


def render(notes):
    # Reuse the constant-speed BPM compensation. Retain Backlash's bookmarks.
    data = render_constant(notes).replace(b'Version:Venom', b'Version:Crossfire')
    def bookmarks(raw):
        return next(line for line in raw.splitlines() if line.startswith(b'Bookmarks:'))
    return data.replace(bookmarks(data), bookmarks(backlash.render(notes)))


def build():
    DEST.write_bytes(render(compose()))
    with ZipFile(PACKAGE, 'w', ZIP_DEFLATED) as z:
        for path in (DEST, AUDIO):
            z.write(path, path.name)


if __name__ == '__main__':
    build()
