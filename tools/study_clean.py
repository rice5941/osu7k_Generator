"""Measure which geometric phrases survive when the full chord is considered."""
import csv
import json
from hashlib import md5
from pathlib import Path

from clean_patterns import detect, JITTER, MAX_GAP, MIN_GAP
from ln_analyze import parse_header, parse_notes

ROOT = Path(__file__).resolve().parents[1]
FAN = ((1, 7), (2, 6), (3, 5), (4,))


def classify(shapes):
    """Only the two outside rows of a 4-row window may have extra accents."""
    a, b, c, d = shapes
    for delta in (1, -1):
        if tuple(k + delta for k in b) != c:
            continue
        if all(k - delta in a for k in b) and all(k + delta in d for k in c):
            yield 'single' if len(b) == 1 else 'parallel'
    for path in (FAN, FAN[::-1]):
        if b == path[1] and c == path[2] and set(path[0]) <= set(a) and set(path[3]) <= set(d):
            yield 'fan'


def measure(notes):
    rows, events = detect(notes)
    ids = {k: set() for k in ('stair', 'single', 'parallel', 'fan', 'hands', 'pair')}
    for e in events:
        ids[e['kind']].update(range(e['start'], e['end'] + 1))
    for i in range(len(rows) - 3):
        times, shapes = zip(*rows[i:i+4])
        gaps = [y-x for x, y in zip(times, times[1:])]
        if all(MIN_GAP <= g <= MAX_GAP and abs(g-gaps[0]) <= JITTER for g in gaps):
            for kind in classify(shapes):
                ids[kind].update(range(i, i+4))
    visible = ids['single'] | ids['parallel'] | ids['fan']
    alternations = [rows[e['start']:e['end']+1] for e in events if e['kind'] == 'hands']
    # Count rows under a previously started hold. A release on the row is excluded.
    tails = [0] * 7
    held = set()
    j = 0
    for i, (t, _) in enumerate(rows):
        if max(tails) > t:
            held.add(i)
        while j < len(notes) and notes[j][0] <= t + JITTER:
            _, end, c = notes[j]
            if end:
                tails[c] = end
            j += 1
    return dict(rows=len(rows), **{k: len(v) for k,v in ids.items()},
                clear=len(visible), clear_held=len(visible & held),
                hands_held=len(ids['hands'] & held),
                mixed=len(ids['hands'] | visible),
                alternating_phrases=len(alternations),
                four_or_five=sum(len(a) <= 5 for a in alternations),
                varied=sum(len({keys for _, keys in a}) > 2 for a in alternations))


def main():
    records = json.loads((ROOT/'data/clean7/maps.json').read_text(encoding='utf-8-sig'))
    paths = [Path(rec['path']) for rec in records]
    for name in ('Relay', 'Parallax', 'Recoil', 'Pursuit'):
        path, = (ROOT/'songs').glob(f'*(Codex) [[]{name}].osu')
        paths.append(path)
    results = []
    for i, path in enumerate(paths):
        raw = path.read_bytes()
        digest = md5(raw).hexdigest()
        if i < len(records) and digest != records[i]['file_md5']:
            raise ValueError(f'Collection entry changed: {path.name}')
        notes = parse_notes(parse_header(raw)[2])
        results.append(dict(file=path.name, md5=digest, **measure(notes)))
    with (ROOT/'analysis/clean-patterns.csv').open('w', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, fieldnames=results[0], lineterminator='\n')
        w.writeheader()
        w.writerows(results)


if __name__ == '__main__':
    main()
