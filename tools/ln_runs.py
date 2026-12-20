"""osu!mania譜面で、同一レーンに等間隔で続く打鍵(既定は8分)を検出する。1拍 = 24 tick。"""


def _integer(name, value, low=None):
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"{name}は整数で指定してください: {value!r}")
    if low is not None and value < low:
        raise ValueError(f"{name}は{low}以上で指定してください: {value!r}")


def runs(notes, step=12, minimum=6):
    """極大な連打を(start_tick, last_tick, lane, count)の昇順リストで返す。

    間に挟まる他のノーツ(同一レーンを含む)と離しは無視し、重複した始点は1つに数える。
    """
    _integer("step", step, 1)
    _integer("minimum", minimum, 1)
    heads = set()
    for note in notes:
        if not isinstance(note, (tuple, list)) or len(note) != 3:
            raise ValueError(f"ノーツは(tick, lane, length)で指定してください: {note!r}")
        tick, lane, length = note
        _integer("tick", tick)
        _integer("lane", lane, 0)
        _integer("length", length, 0)
        heads.add((tick, lane))
    found = []
    for tick, lane in heads:
        if (tick - step, lane) in heads:
            continue  # 連打の途中なので始点ではない
        count = 1
        while (tick + count * step, lane) in heads:
            count += 1
        if count >= minimum:
            found.append((tick, tick + (count - 1) * step, lane, count))
    return sorted(found)
