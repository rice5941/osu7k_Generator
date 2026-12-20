"""7K譜面の「LN + ChordStream」解析。

ノートは (start_ms, end_ms, lane) で、start_ms 昇順、lane は 0..6、タップの end_ms は 0。

定義:
  row    : start_ms が完全に一致するノート頭の集まり。頭が2つ以上なら chord
  anchor : 長さ ANCHOR_MS 以上の LN
  run    : anchor の内側 (両端を含まない) にある連続した row の列。隣接間隔が
           すべて GAP_MIN..GAP_MAX ms、row 数が MIN_ROWS 以上、chord が 3/4 以上
"""
from bisect import bisect_left, bisect_right
from itertools import accumulate, groupby
from statistics import median

ANCHOR_MS = 500
GAP_MIN, GAP_MAX = 50, 135
MIN_ROWS = 4
OUTER_LANES = (0, 6)


def _ratio(a, b):
    return a / b if b else 0.0


def _segment_ends(times):
    """各 row について、間隔条件を満たす列が途切れる位置 (排他的) を返す。"""
    n = len(times)
    ends = [n] * n
    for i in range(n - 2, -1, -1):
        linked = GAP_MIN <= times[i + 1] - times[i] <= GAP_MAX
        ends[i] = ends[i + 1] if linked else i + 1
    return ends


def _longest(score, a, b):
    """score[j] >= score[i] (a <= i <= j <= b) を満たす最大の j - i を線形時間で返す。"""
    stack = []
    for i in range(a, b + 1):
        if not stack or score[i] < score[stack[-1]]:
            stack.append(i)
    best = 0
    for j in range(b, a - 1, -1):
        while stack and score[stack[-1]] <= score[j]:
            best = max(best, j - stack.pop())
    return best


def _best_run(times, score, heads, seg_end, lo, hi):
    """row [lo, hi) 内の最良 run を (先頭, 末尾の次) で返す。なければ None。

    優先順: row 数が多い、ノート数が多い、所要時間が短い、開始が早い。
    """
    best_key, best = None, None
    a = lo
    while a < hi:
        b = min(seg_end[a], hi)
        size = _longest(score, a, b) if b - a >= MIN_ROWS else 0
        if size >= MIN_ROWS and (best_key is None or size >= best_key[0]):
            for i in range(a, b - size + 1):
                j = i + size
                if score[j] < score[i]:
                    continue
                key = (size, heads[j] - heads[i], times[i] - times[j - 1])
                if best_key is None or key > best_key:
                    best_key, best = key, (i, j)
        a = b
    return best


def analyze(ns):
    """(統計 dict, 例のリスト) を返す。

    例は (anchor_start_ms, anchor_end_ms, lane, run_start_ms, run_end_ms)。
    run_end_ms は run の最後の row の時刻。

    - 譜面時間は、最初のノート頭から最後のノート頭または LN 終端まで
    - run_* は、条件を満たす各 anchor の最良 run に含まれる row の和集合が対象
    - outer_anchor_share、median_anchor_ms、other_ln_held_share の母数は
      条件を満たす anchor
    - other_ln_held_share は、anchor より前に始まり、anchor の開始時刻を越えて
      続く別レーンの LN がある割合 (同時に始まる LN は含まない)
    - 母数が 0 の値は 0.0
    """
    ns = [(s,e or 0,c) for s,e,c in ns]
    rows = [(t, list(group)) for t, group in groupby(ns, key=lambda n: n[0])]
    times = [t for t, _ in rows]
    sizes = [len(notes) for _, notes in rows]

    # chord を +1、単ノートを -3 とすると、区間和 >= 0 が chord 率 3/4 以上と同値
    score = list(accumulate((1 if s >= 2 else -3 for s in sizes), initial=0))
    heads = list(accumulate(sizes, initial=0))
    seg_end = _segment_ends(times)

    total_anchors = 0
    examples, held_flags = [], []
    cover = [0] * (len(rows) + 1)  # run の被覆を表す差分配列
    ln_end = {}                    # lane -> これまでの LN 終端の最大値

    for t, notes in rows:
        lns = [(end, lane) for _, end, lane in notes if end > t]
        for end, lane in lns:
            if end - t < ANCHOR_MS:
                continue
            total_anchors += 1
            lo, hi = bisect_right(times, t), bisect_left(times, end)
            run = _best_run(times, score, heads, seg_end, lo, hi)
            if run is None:
                continue
            i, j = run
            cover[i] += 1
            cover[j] -= 1
            examples.append((t, end, lane, times[i], times[j - 1]))
            held_flags.append(
                any(e > t for other, e in ln_end.items() if other != lane))
        # 同じ row の LN を「既に保持中」と数えないよう、判定後に更新する
        for end, lane in lns:
            ln_end[lane] = max(end, ln_end.get(lane, end))

    run_rows = [notes for (_, notes), depth in zip(rows, accumulate(cover)) if depth]
    run_notes = [n for notes in run_rows for n in notes]
    duration_ms = max(max(s, e) for s, e, _ in ns) - times[0] if rows else 0
    count = len(examples)

    stats = {
        "qualifying_anchors": count,
        "total_anchors": total_anchors,
        "qualifying_per_min": _ratio(count * 60000, duration_ms),
        "run_row_share": _ratio(len(run_rows), len(rows)),
        "run_mean_chord_size": _ratio(len(run_notes), len(run_rows)),
        "run_tap_share": _ratio(sum(e <= s for s, e, _ in run_notes), len(run_notes)),
        "outer_anchor_share": _ratio(sum(x[2] in OUTER_LANES for x in examples), count),
        "median_anchor_ms": float(median(x[1] - x[0] for x in examples)) if count else 0.0,
        "other_ln_held_share": _ratio(sum(held_flags), count),
    }
    return stats, examples


if __name__ == "__main__":
    import random

    def chart(lns, row_specs):
        """LN と (時刻, 頭数) の列から譜面を作る。タップは lane 1 から順に置く。"""
        taps = [(t, 0, 1 + k) for t, size in row_specs for k in range(size)]
        return sorted(lns + taps)

    # 空の譜面
    stats, examples = analyze([])
    assert examples == [] and not any(stats.values())

    # 基本形
    stats, examples = analyze(
        chart([(0, 1000, 0)], [(t, 2) for t in range(100, 700, 100)]))
    assert examples == [(0, 1000, 0, 100, 600)]
    assert stats["qualifying_anchors"] == stats["total_anchors"] == 1
    assert stats["qualifying_per_min"] == 60
    assert stats["run_row_share"] == 6 / 7
    assert stats["run_mean_chord_size"] == 2
    assert stats["run_tap_share"] == stats["outer_anchor_share"] == 1
    assert stats["median_anchor_ms"] == 1000
    assert stats["other_ln_held_share"] == 0

    # anchor の両端と同時刻の row は含めない
    edge = chart([(100, 600, 0)], [(t, 2) for t in (100, 225, 350, 475, 600)])
    assert analyze(edge)[1] == []

    # 間隔の境界値: 50 と 135 は可、49 と 136 は不可
    for gap, ok in ((49, False), (50, True), (135, True), (136, False)):
        spaced = chart([(0, 1000, 0)], [(100 + gap * k, 2) for k in range(4)])
        assert bool(analyze(spaced)[1]) == ok

    # anchor の長さの境界値
    for end, total in ((499, 0), (500, 1)):
        assert analyze([(0, end, 0)])[0]["total_anchors"] == total

    # 重なる run は和集合で数え、先に始まった LN だけを保持中とみなす
    stats, examples = analyze(chart([(0, 1000, 0), (50, 1050, 6)],
                                    [(t, 2) for t in range(200, 600, 100)]))
    assert len(examples) == 2
    assert stats["run_row_share"] == 4 / 6
    assert stats["other_ln_held_share"] == 0.5

    # ランダムな譜面で総当たりの結果と照合
    rng = random.Random(0)
    for _ in range(500):
        t, spec = 1000, []
        for _ in range(rng.randint(1, 25)):
            spec.append((t, rng.choice((1, 2, 2, 3))))
            t += rng.choice((40, 50, 90, 100, 120, 135, 150))
        candidates = []
        for i in range(len(spec)):
            for j in range(i + MIN_ROWS, len(spec) + 1):
                part = spec[i:j]
                gaps_ok = all(GAP_MIN <= y[0] - x[0] <= GAP_MAX
                              for x, y in zip(part, part[1:]))
                if gaps_ok and 4 * sum(s >= 2 for _, s in part) >= 3 * len(part):
                    candidates.append((len(part), sum(s for _, s in part),
                                       part[0][0] - part[-1][0], -i))
        expected = []
        if candidates:
            size, _, _, neg_i = max(candidates)
            expected = [(0, t, 0, spec[-neg_i][0], spec[-neg_i + size - 1][0])]
        assert analyze(chart([(0, t, 0)], spec))[1] == expected

    print("OK")


