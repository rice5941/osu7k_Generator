from collections import defaultdict


def summarize(notes, start, stop):
    """Summarize 7K mania rows in [start, stop).

    notes: iterable of (tick, lane 1..7, length); taps have length 0, 24 ticks/beat.
    LNs that start before `start` still count as held (carry-in).
    Returns a dict of ints: rows, held_rows, active_peak, locked147_rows,
    min_free, longest_eighth.
    """
    by_tick = defaultdict(list)
    for tick, lane, length in notes:
        if tick < stop:
            by_tick[tick].append((lane, length))

    hold_end = [float("-inf")] * 8           # latest LN release per lane (index 1..7)
    heads = defaultdict(set)                 # lane -> head ticks in section
    rows = held_rows = locked = peak = 0

    for t in sorted(by_tick):
        group = by_tick[t]
        if t >= start:
            held = {l for l in range(1, 8) if hold_end[l] > t}
            rows += 1
            held_rows += bool(held)
            locked += {1, 4, 7} <= held
            peak = max(peak, len(held | {l for l, _ in group}))
            for l, _ in group:
                heads[l].add(t)
        for l, n in group:                   # update holds only after evaluating row t
            if n > 0:
                hold_end[l] = max(hold_end[l], t + n)

    longest = 0
    for ticks in heads.values():
        for t in ticks:
            if t - 12 not in ticks:          # start of a chain
                k = 1
                while t + 12 * k in ticks:
                    k += 1
                longest = max(longest, k)

    return {
        "rows": rows,
        "held_rows": held_rows,
        "active_peak": peak,
        "locked147_rows": locked,
        "min_free": 7 - peak,
        "longest_eighth": longest,
    }
