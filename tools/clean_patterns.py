"""osu!mania 7K 譜面から、等間隔の階段と交互押しを検出するモジュール。

入力は開始時刻でソート済みの (start_ms, end_ms_or_None, lane0based) のリストです。
同時押しの行（row）はノートの開始時刻だけで作ります。ロングノートの終端は使いません。
外部ライブラリは使わず、計算量はノート数に対して線形です（入力のソートはしません）。
"""

JITTER = 3
MIN_GAP = 30
MAX_GAP = 280
MIN_ROWS = 4
LEFT = frozenset((1, 2, 3))
RIGHT = frozenset((5, 6, 7))
CENTER = 4


def _gap_ok(g):
    """行間隔 g (ms) が有効範囲 [MIN_GAP, MAX_GAP] に入っていれば True を返す。"""
    return MIN_GAP <= g <= MAX_GAP


def _build_rows(notes):
    """ノートを行にまとめる。

    行の最初のノートの開始時刻から JITTER ms 以内に始まるノートは、同じ行に入る。
    行の時刻は、その行の最初のノートの開始時刻とする。lane が 0〜6 の範囲外の
    ノートは無視する。戻り値は (ms, 重複なしで昇順に並べたレーン番号 1〜7 の tuple) の list。
    """
    rows = []
    t0 = None
    cur = set()
    for start, _end, lane in notes:
        if not 0 <= lane < 7:
            continue
        if t0 is None or start - t0 > JITTER:
            if cur:
                rows.append((t0, tuple(sorted(cur))))
            t0 = start
            cur = set()
        cur.add(lane + 1)
    if cur:
        rows.append((t0, tuple(sorted(cur))))
    return rows


def _event(kind, rows, i, j, path):
    """kind・開始行と終了行（どちらも含む）・平均間隔 step (ms)・path からイベント dict を作る。"""
    step = (rows[j][0] - rows[i][0]) / float(j - i)
    return dict(kind=kind, start=i, end=j, step=step, path=tuple(path))


def _stairs(rows, sets):
    """階段を検出する。

    階段とは、等間隔に続く MIN_ROWS 行以上の連続した行で、各行がレーン l, l+d, l+2d, …
    （d は +1 または -1）を含むもの。各行は同時押しでもよく、選んだレーンがその行に
    含まれていれば足りる。間隔の基準は最初の行間隔で、以降の各行間隔はそれとの差が
    JITTER ms 以内でなければならない。また、どの行間隔も MIN_GAP〜MAX_GAP の範囲に
    入っていなければならない。各階段は前方へ貪欲に伸ばす。すでに出力した階段の内部状態
    (行, レーン, 方向) から始まる階段は、その部分列にしかならないので出力しない。
    """
    out = []
    used = set()
    n = len(rows)
    for i in range(n - MIN_ROWS + 1):
        g0 = rows[i + 1][0] - rows[i][0]
        if not _gap_ok(g0):
            continue
        for lane in rows[i][1]:
            for d in (1, -1):
                if (i, lane, d) in used:
                    continue
                if not 1 <= lane + d * (MIN_ROWS - 1) <= 7:
                    continue
                path = [lane]
                j = i
                while j + 1 < n:
                    nl = lane + d * (j + 1 - i)
                    if not 1 <= nl <= 7 or nl not in sets[j + 1]:
                        break
                    g = rows[j + 1][0] - rows[j][0]
                    if not _gap_ok(g) or abs(g - g0) > JITTER:
                        break
                    path.append(nl)
                    j += 1
                if j - i + 1 >= MIN_ROWS:
                    for k in range(i + 1, j):
                        used.add((k, path[k - i], d))
                    out.append(_event("stair", rows, i, j, path))
    return out


def _side(lanes):
    """中央レーン 4 を除いた残りのレーンがすべて左手側 (123) なら 'L'、
    すべて右手側 (567) なら 'R'、どちらでもない（または中央だけの）行なら None を返す。
    """
    s = frozenset(lanes) - {CENTER}
    if not s:
        return None
    if s <= LEFT:
        return "L"
    if s <= RIGHT:
        return "R"
    return None


def _scan(rows, start_ok, step_ok):
    """交互パターンを先頭から一度だけ走査し、最大長の区間を集める共通処理。

    start_ok(i) は、行 i から始まるパターンの状態を返す（始められなければ None）。
    step_ok(state, i, k) は、行 k がその状態の続きになれるかを返す。等間隔と行間隔の
    範囲はここで確認する。区間が途切れたら、その区間の最後の行から次の走査を始めるので、
    同じ種類の区間どうしが重なるのは境界の 1 行までになる。
    戻り値は (i, j, state) の list。
    """
    out = []
    n = len(rows)
    i = 0
    while i < n - 1:
        g0 = rows[i + 1][0] - rows[i][0]
        state = start_ok(i) if _gap_ok(g0) else None
        j = i
        if state is not None:
            while j + 1 < n:
                g = rows[j + 1][0] - rows[j][0]
                if not _gap_ok(g) or abs(g - g0) > JITTER:
                    break
                if not step_ok(state, i, j + 1):
                    break
                j += 1
            if j - i + 1 >= MIN_ROWS:
                out.append((i, j, state))
        i = max(j, i + 1)
    return out


def _hands(rows, sides):
    """左右交互を検出する。

    左右交互とは、MIN_ROWS 行以上の等間隔の行が、中央レーン 4 を除いて左手 (123) だけの行と
    右手 (567) だけの行を交互に繰り返すもの。中央レーンは、どの行にも添えて置いてよい。
    path は、区間内で使われた中央以外のレーンを重複なしで昇順に並べたもの。
    """
    def start_ok(i):
        a, b = sides[i], sides[i + 1]
        return (a, b) if a and b and a != b else None

    def step_ok(state, i, k):
        return sides[k] == state[(k - i) % 2]

    out = []
    for i, j, _ in _scan(rows, start_ok, step_ok):
        lanes = set()
        for k in range(i, j + 1):
            lanes.update(rows[k][1])
        lanes.discard(CENTER)
        out.append(_event("hands", rows, i, j, sorted(lanes)))
    return out


def _pairs(rows, sets):
    """2 形状の交互を検出する。

    2 形状の交互とは、MIN_ROWS 行以上の等間隔の行が、互いに共通レーンを持たない 2 つの
    行形状 A と B を ABAB… と正確に繰り返すもの（A も B も単ノートでよい）。各行のレーン
    集合は A か B と完全に一致しなければならない。path は A のレーンの後に B のレーンを
    並べたもの（A は区間の最初の行の形状）。
    """
    def start_ok(i):
        a, b = sets[i], sets[i + 1]
        return (a, b) if a.isdisjoint(b) else None

    def step_ok(state, i, k):
        return sets[k] == state[(k - i) % 2]

    out = []
    for i, j, _ in _scan(rows, start_ok, step_ok):
        out.append(_event("pair", rows, i, j, rows[i][1] + rows[i + 1][1]))
    return out


def detect(notes):
    """ノート列から行を作り、階段・左右交互・2 形状の交互のイベントを検出する。

    引数:
        notes: 開始時刻でソート済みの (start_ms, end_ms_or_None, lane0based) の list。
            lane は 0〜6。範囲外のノートは無視する。
    戻り値:
        (rows, events)
        rows: (ms, 重複なしで昇順に並べたレーン番号 1〜7 の tuple) の list。
            開始時刻の差が JITTER ms 以内のノートを 1 行にまとめる。
        events: dict(kind, start, end, step, path) の list。
            kind は "stair"・"hands"・"pair" のいずれか。start と end は rows の
            インデックスで、どちらも区間に含む。step は区間内の平均行間隔 (ms, float)。
            path は選ばれたレーン番号 1〜7 の tuple。
            stair では各行で選んだレーンの並び、hands では中央以外の使用レーンを昇順に
            並べたもの、pair では A のレーンの後に B のレーン。
            階段は同じ行に複数の経路を含み得る。行の割合を出す際は重複を除く。
            行間隔が MIN_GAP ms 未満か MAX_GAP ms を超える箇所では、パターンが途切れる。
            並び順は (start, end, kind)。
    """
    rows = _build_rows(notes)
    sets = [frozenset(r[1]) for r in rows]
    sides = [_side(r[1]) for r in rows]
    events = _stairs(rows, sets) + _hands(rows, sides) + _pairs(rows, sets)
    events.sort(key=lambda e: (e["start"], e["end"], e["kind"]))
    return rows, events
