"""7K LN の指の動き（複数イベントのモチーフ）と 4 行パターンの抽出。標準ライブラリのみ。

入力は ln_analyze.parse_notes の (開始 ms, LN 終了 ms または None, 列 0..6) の列。
ファイルは読まない。計算量は O(ノーツ数 × log ノーツ数)。

■ 時間の許容幅（境界はすべて「以下 / 以上」で含む）
  SYNC_MS = 2      同時とみなす差。ms への丸めによる ±1 のずれを吸収する。
                   行とリリース群は「先頭の時刻から SYNC_MS 以内」でまとめる。
                   直前の要素ではなく先頭と比べるので、ずれが連鎖して伸びることはない。
  MIN_STEP_MS = 20 別の段とみなす最小差。2 < 差 < 20 ms は装飾音や微小なずれとみなし、
                   同時とも別の段とも数えない。
  MAX_STEP_MS = 500 一続きの動きとみなす、隣り合う段の最大差。

■ 前処理
  行       = 同時の head の集合。時刻は先頭の head。
  リリース群 = 同時の LN 終了の集合。時刻は先頭の終了。
  同じ行・同じ列の重複は 1 つにまとめる（LN を優先し、終了は最も遅いもの）。
  同じ列で LN の途中に次の head があれば、その LN は次の head の時刻で終わったとみなす。
  時刻 t を「またぐホールド」= 開始 < t - SYNC_MS かつ 終了 > t + SYNC_MS。
  「連続する行」は隣り合う行の間隔がすべて MIN_STEP_MS 以上 MAX_STEP_MS 以下のもの。

■ モチーフ: 名前 = 分子の条件 / 分母（例示時刻）
  converge2_share   head が 2 段以上にずれた LN が同時に終わる
                    / 2 列以上のリリース群（最初の段の head）
  converge3_share   同じく 3 段以上 / 3 列以上のリリース群（最初の段の head）
  staged_release2_share  同時に押した LN が 2 段以上に分かれて終わる
                    / LN head が 2 つ以上の行（行の時刻）
  staged_release3_share  同じく 3 段以上 / LN head が 3 つ以上の行（行の時刻）
      段は時刻順に、段の先頭から MIN_STEP_MS 以上離れたら次の段とする。
      段の間隔が MAX_STEP_MS を超えたら切り、最も長い一続きの段数を使う。
  anchor_alternation_share  LN の保持中に、他の列で A,B,A,B（A と B は重ならない）の
                    連続する 4 行が少なくとも 1 回ある
                    / 保持中に 4 行以上を含む LN（最初の A の行。LN ごとに 1 件なので、
                    複数の LN が同じ時刻を出すことがある）
  exchange_under_hold_share  LN の終了と同時に別の列の LN head があり、
                    さらに別のホールドがその時刻をまたぐ / 全リリース群（リリース）
  staircase_share   LN head がちょうど 1 つの連続する 3 行で、列が同じ向きに 1〜2 列ずつ進み、
                    次の head が前の LN の終了より前にあり、終了も MIN_STEP_MS 以上ずつ遅れる
                    / LN head がちょうど 1 つの連続する 3 行の窓（先頭の行。tap の同席は可）
  cross_handoff_share  片側だけの LN が終わると同時に反対側だけで LN head があり、
                    離した側にまたぐホールドが残らない（左 = 列 0-2、右 = 列 4-6。
                    終了か LN head に中央の列 3 が入るものは数えない）
                    / 終了と同時に別の列の LN head があるリリース群（リリース）
  chord_alternation_share  A,B,A,B（A と B は重ならない）
                    / 各行が 2 head 以上かつ LN 1 つ以上の、連続する 4 行の窓（先頭の行）
  complement_swap_share  2 行が重ならず、合わせて 7 列すべてを埋める（和音の反転）
                    / 各行が 2 head 以上かつ LN 1 つ以上の、連続する 2 行の窓（先頭の行）

  窓は 1 行ずつずらして数えるため、長い並びは複数件になる。
  分母が 0 のとき比率は 0.0。「該当なし」と「対象なし」の区別や、複数譜面の合算には
  counts() の (分子, 分母) を使う。
"""
from __future__ import annotations

import math
from bisect import bisect_left, bisect_right
from typing import Iterator

KEYS = 7
FULL = (1 << KEYS) - 1
LEFT, RIGHT = 0b0000111, 0b1110000  # ビット c = 列 c

SYNC_MS = 2.0
MIN_STEP_MS = 20.0
MAX_STEP_MS = 500.0

MOTIFS = (
    "converge2_share", "converge3_share", "staged_release2_share", "staged_release3_share",
    "anchor_alternation_share", "exchange_under_hold_share", "staircase_share",
    "cross_handoff_share", "chord_alternation_share", "complement_swap_share",
)

MIRROR = tuple(sum(1 << (KEYS - 1 - c) for c in range(KEYS) if m >> c & 1) for m in range(FULL + 1))
SIZE = tuple(bin(m).count("1") for m in range(FULL + 1))

# 最小間隔に対する比の 6 倍: 1, 4/3, 3/2, 2, 3, 4, 6, 8, 12, 16, 25
RHYTHM_UNIT = 6
RHYTHM = (6, 8, 9, 12, 18, 24, 36, 48, 72, 96, 150)
_RHYTHM_EDGES = tuple(math.sqrt(a * b) / RHYTHM_UNIT for a, b in zip(RHYTHM, RHYTHM[1:]))


class _Chart:
    """行とホールドの配列。ホールドは開始順で、同じ列の中では重ならない。"""

    def __init__(self, notes):
        self.times, self.taps, self.lns = times, taps, lns = [], [], []
        self.row_holds = row_holds = []  # 行ごとのホールド番号
        self.starts, self.ends, self.cols, self.hold_row = starts, ends, cols, hold_row = [], [], [], []
        last = [-1] * KEYS  # 列ごとの最後のホールド番号
        row = -1
        for start, end, col in sorted(notes, key=lambda n: (n[0], n[2])):
            if row < 0 or start - times[row] > SYNC_MS:
                times.append(start)
                taps.append(0)
                lns.append(0)
                row_holds.append([])
                row += 1
            bit, h = 1 << col, last[col]
            if h >= 0:
                if hold_row[h] == row:  # 同じ行の重複
                    if end is not None and end > ends[h]:
                        ends[h] = end
                    continue
                if ends[h] > start:
                    ends[h] = start
            if end is None or end <= start:
                taps[row] |= bit
                continue
            taps[row] &= ~bit
            lns[row] |= bit
            last[col] = len(starts)
            row_holds[row].append(len(starts))
            starts.append(start)
            ends.append(end)
            cols.append(col)
            hold_row.append(row)

    def release_groups(self) -> tuple[list[float], list[list[int]]]:
        times, groups, ends = [], [], self.ends
        for h in sorted(range(len(ends)), key=ends.__getitem__):
            if not times or ends[h] - times[-1] > SYNC_MS:
                times.append(ends[h])
                groups.append([])
            groups[-1].append(h)
        return times, groups

    def held_masks(self, times: list[float]) -> list[int]:
        """昇順の各時刻をまたぐホールドの列マスク。"""
        starts, ends, cols = self.starts, self.ends, self.cols
        current = [-math.inf] * KEYS
        p, count, result = 0, len(starts), []
        for t in times:
            before, after = t - SYNC_MS, t + SYNC_MS
            while p < count and starts[p] < before:
                current[cols[p]] = ends[p]
                p += 1
            mask, bit = 0, 1
            for end in current:
                if end > after:
                    mask |= bit
                bit <<= 1
            result.append(mask)
        return result


def _stages(values: list[float]) -> tuple[int, float]:
    """最も長い一続きの (段数, 最初の段の時刻)。同数なら早い方。values は空でない。"""
    values = sorted(values)
    anchor = begin = values[0]
    run, best, best_begin = 1, 1, begin
    for t in values[1:]:
        gap = t - anchor
        if gap < MIN_STEP_MS:
            continue
        if gap <= MAX_STEP_MS:
            run += 1
        else:
            run, begin = 1, t
        anchor = t
        if run > best:
            best, best_begin = run, begin
    return best, best_begin


def _step_ok(times: list[float]) -> list[bool]:
    """i 番目と i+1 番目の行が一続きか。"""
    return [MIN_STEP_MS <= b - a <= MAX_STEP_MS for a, b in zip(times, times[1:])]


def _nearest_row(times: list[float], t: float) -> int:
    """t と同時の行の番号（なければ -1）。"""
    i = bisect_left(times, t)
    best, distance = -1, SYNC_MS
    for j in (i - 1, i):
        if 0 <= j < len(times):
            d = abs(times[j] - t)
            if d < distance or (d == distance and best < 0):
                best, distance = j, d
    return best


def _scan(notes) -> tuple[dict[str, int], dict[str, list[float]]]:
    """(分母, 例示時刻)。分子は例示時刻の個数に等しい。"""
    chart = _Chart(notes)
    total = dict.fromkeys(MOTIFS, 0)
    found: dict[str, list[float]] = {name: [] for name in MOTIFS}
    times, lns = chart.times, chart.lns
    starts, ends, cols = chart.starts, chart.ends, chart.cols
    heads = [a | b for a, b in zip(chart.taps, lns)]
    rows = len(times)
    ok = _step_ok(times)

    # 同時に押した LN の段階リリース
    for i, holds in enumerate(chart.row_holds):
        if len(holds) >= 2:
            stages = _stages([ends[h] for h in holds])[0]
            for n in (2, 3):
                if len(holds) >= n:
                    total[f"staged_release{n}_share"] += 1
                    if stages >= n:
                        found[f"staged_release{n}_share"].append(times[i])

    # リリース群を起点とするもの
    release_times, groups = chart.release_groups()
    row_held = chart.held_masks(times)
    release_held = chart.held_masks(release_times)
    total["exchange_under_hold_share"] = len(groups)
    for t, group, held in zip(release_times, groups, release_held):
        if len(group) >= 2:
            lanes = len({cols[h] for h in group})
            stages, begin = _stages([starts[h] for h in group])
            for n in (2, 3):
                if lanes >= n:
                    total[f"converge{n}_share"] += 1
                    if stages >= n:
                        found[f"converge{n}_share"].append(begin)
        row = _nearest_row(times, t)
        if row < 0 or not lns[row]:
            continue
        released = 0
        for h in group:
            if starts[h] < t - SYNC_MS:  # 交換先と同時に始まる極短 LN を除く
                released |= 1 << cols[h]
        pressed = lns[row]
        if not released or not pressed & ~released:
            continue
        held &= row_held[row]
        if held:
            found["exchange_under_hold_share"].append(t)
        total["cross_handoff_share"] += 1
        for source, target in ((LEFT, RIGHT), (RIGHT, LEFT)):
            if not released & ~source and not pressed & ~target and not held & source:
                found["cross_handoff_share"].append(t)

    # 行の窓。next_alt[i] = i 以降で最初に A,B,A,B が始まる行
    none = rows + KEYS
    next_alt = [none] * (rows + 1)
    for i in range(rows - 4, -1, -1):
        a, b = heads[i], heads[i + 1]
        if not a & b and a == heads[i + 2] and b == heads[i + 3] and ok[i] and ok[i + 1] and ok[i + 2]:
            next_alt[i] = i
        else:
            next_alt[i] = next_alt[i + 1]

    ln_chord = [bool(ln) and SIZE[m] >= 2 for ln, m in zip(lns, heads)]
    for i in range(rows - 1):
        if not ok[i]:
            continue
        if ln_chord[i] and ln_chord[i + 1]:
            total["complement_swap_share"] += 1
            if not heads[i] & heads[i + 1] and heads[i] | heads[i + 1] == FULL:
                found["complement_swap_share"].append(times[i])
            if i + 3 < rows and ln_chord[i + 2] and ln_chord[i + 3] and ok[i + 1] and ok[i + 2]:
                total["chord_alternation_share"] += 1
                if next_alt[i] == i:
                    found["chord_alternation_share"].append(times[i])
        if i + 2 < rows and ok[i + 1] and SIZE[lns[i]] == SIZE[lns[i + 1]] == SIZE[lns[i + 2]] == 1:
            total["staircase_share"] += 1
            x, y, z = (chart.row_holds[j][0] for j in (i, i + 1, i + 2))
            d, e = cols[y] - cols[x], cols[z] - cols[y]
            if (d * e > 0 and abs(d) <= 2 and abs(e) <= 2
                    and ends[x] > starts[y] + SYNC_MS and ends[y] > starts[z] + SYNC_MS
                    and ends[y] - ends[x] >= MIN_STEP_MS and ends[z] - ends[y] >= MIN_STEP_MS):
                found["staircase_share"].append(times[i])

    # 保持中の交互。同じ列の LN は重ならないので、保持中の行に自列は現れない
    for h, row in enumerate(chart.hold_row):
        first = row + 1
        stop = bisect_left(times, ends[h] - SYNC_MS, first)
        if stop - first >= 4:
            total["anchor_alternation_share"] += 1
            i = next_alt[first]
            if i + 4 <= stop:
                found["anchor_alternation_share"].append(times[i])

    for values in found.values():
        values.sort()
    return total, found


def counts(notes) -> dict[str, tuple[int, int]]:
    """モチーフ名 → (分子, 分母)。複数の譜面を合算するとき用。"""
    total, found = _scan(notes)
    return {name: (len(found[name]), total[name]) for name in MOTIFS}


def analyze(notes) -> tuple[dict[str, float], dict[str, list[float]]]:
    """(モチーフ名 → 比率 0..1, モチーフ名 → 全出現時刻 ms の昇順リスト)。定義はモジュール冒頭。"""
    total, found = _scan(notes)
    return {name: len(found[name]) / total[name] if total[name] else 0.0 for name in MOTIFS}, found


def patterns(notes) -> Iterator[tuple[tuple, float]]:
    """連続する 4 行ごとに (キー, 先頭の行の時刻 ms) を時刻順に返す。

    キー = (((tap マスク, LN マスク), ... 4 行), (間隔 1, 間隔 2, 間隔 3))
      マスク: ビット c が列 c。列の位置をそのまま残し、平行移動はまとめない。
      左右反転: 4 行全体を反転したものと比べ、タプルとして小さい方を使う。
      間隔: 3 つの間隔を最小の間隔で割り、RHYTHM の最も近い（対数距離）値にした整数。
            6 が 1 倍、9 が 1.5 倍、12 が 2 倍。絶対的な速さ（BPM）は含まない。
    対象は 3 つの間隔がすべて MIN_STEP_MS 以上 MAX_STEP_MS 以下の窓。窓は 1 行ずつずらす。
    tap だけの窓も返す。LN の長さと終了時刻はキーに含まない。
    """
    chart = _Chart(notes)
    times, ok = chart.times, _step_ok(chart.times)
    cells = list(zip(chart.taps, chart.lns))
    mirrored = [(MIRROR[a], MIRROR[b]) for a, b in cells]
    for i in range(len(times) - 3):
        if not (ok[i] and ok[i + 1] and ok[i + 2]):
            continue
        t0, t1, t2, t3 = times[i:i + 4]
        gaps = t1 - t0, t2 - t1, t3 - t2
        base = min(gaps)
        rhythm = tuple([RHYTHM[bisect_right(_RHYTHM_EDGES, g / base)] for g in gaps])
        yield (min(tuple(cells[i:i + 4]), tuple(mirrored[i:i + 4])), rhythm), t0
