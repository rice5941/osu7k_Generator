"""osu!mania 7K 譜面の .osu 行からヒットサウンドイベントを抽出する。"""
import base64
from bisect import bisect_right
from collections import defaultdict
import math
from pathlib import Path, PureWindowsPath

BANKS = {1: "normal", 2: "soft", 3: "drum"}
ADDITIONS = ((2, "hitwhistle"), (4, "hitfinish"), (8, "hitclap"))


def _num(fields, i, default=0):
    """fields[i] を数値で返す。欠落・不正値なら default。"""
    try:
        value = float(fields[i])
        return value if math.isfinite(value) else default
    except (IndexError, ValueError, OverflowError):
        return default


def _int(fields, i, default=0):
    return int(_num(fields, i, default))


def _timing_points(rows, default_bank):
    """(時刻, バンク, index, 音量) を時刻順で返す。同時刻は後の行が優先される。"""
    points = []
    for f in rows:
        time = _num(f, 0, None)
        if time is None:
            continue
        bank = BANKS.get(_int(f, 3), default_bank)
        volume = min(100, max(0, _int(f, 5, 100)))
        points.append((time, bank, max(0, _int(f, 4)), volume))
    points.sort(key=lambda p: p[0])
    return points or [(0, default_bank, 0, 100)]


def hit_events(rows, timing, default_set):
    """[ms, base_name, volume, custom_filename] のソート済みリストを返す。

    index は 0 がスキン、1 以上が譜面のサンプル。ホールドは始点のみ対象。
    custom_filename がある行の base_name は、代替に使える通常音の名前。
    """
    default_bank = (default_set or "").strip().lower()
    if default_bank not in BANKS.values():
        default_bank = "normal"

    points = _timing_points(timing, default_bank)
    times = [p[0] for p in points]
    events = {}

    for row in rows:
        f = row.split(",", 5)  # ファイル名中のカンマを保持する
        ms, kind, flags = _num(f, 2, None), _int(f, 3), _int(f, 4)
        if ms is None or not kind & (1 | 128):
            continue

        extra = f[5] if len(f) > 5 else ""
        if kind & 128:  # ホールドは先頭に endTime が付く
            extra = extra.partition(":")[2]
        sample = extra.split(":", 4)

        # 最初のタイミングポイントより前なら、先頭のものを使う
        at = max(0, bisect_right(times, ms + 5) - 1)
        _, timing_bank, timing_index, timing_volume = points[at]

        # 0 または欠落は継承: 通常音はタイミング、追加音は通常音のバンク
        bank = BANKS.get(_int(sample, 0), timing_bank)
        add_bank = BANKS.get(_int(sample, 1), bank)
        index = max(0, _int(sample, 2)) or timing_index
        volume = min(100, max(0, _int(sample, 3))) or timing_volume
        filename = sample[4].strip().strip('"') if len(sample) > 4 else ""

        # 同時押しで同じ音を重ねてクリップさせない。音量は最大のものを使う。
        sounds = []
        if filename:
            sounds.append((bank + "-hitnormal", filename))
        else:
            suffix = str(index) if index > 1 else ""
            if flags & 1 or not flags & 14:
                sounds.append((bank + "-hitnormal", ""))
            sounds.extend((add_bank + "-" + name, "") for bit, name in ADDITIONS if flags & bit)
            if index:
                sounds = [(base, base + suffix) for base, _ in sounds]
        for base, custom in sounds:
            key = (ms, base, custom)
            events[key] = max(events.get(key, 0), volume)

    return [[ms, base, volume, custom] for (ms, base, custom), volume in sorted(events.items())]


def scroll_points(rows, last):
    """Return red timing points and [time, integrated scroll distance, speed] segments."""
    changes = []
    tempo = []
    for f in rows:
        t, length = _num(f, 0, None), _num(f, 1, None)
        if t is None or not length:
            continue
        red = _int(f, 6, int(length > 0))
        if red and length > 0:
            tempo.append([t, length, max(1, _int(f, 2, 4))])
            changes.append((t, length, 1))
        elif not red and length < 0:
            changes.append((t, None, min(10, max(.1, -100 / length))))
    tempo = tempo or [[0, 500, 4]]
    # osu!mania uses the BPM occupying the longest time as the reference.
    durations = defaultdict(float)
    for i, (t, beat, _) in enumerate(tempo):
        stop = tempo[i + 1][0] if i + 1 < len(tempo) else last
        durations[beat] += max(0, min(stop, last) - (t if i else 0))
    reference = max(durations, key=durations.get)
    beat = tempo[0][1]
    segments = [[min(0, changes[0][0] if changes else 0), 0, reference / beat]]
    for t, new_beat, sv in changes:
        beat = new_beat or beat
        rate = reference / beat * sv
        previous, distance, old_rate = segments[-1]
        if t == previous:
            segments[-1][2] = rate
        elif rate != old_rate:
            segments.append([t, distance + (t - previous) * old_rate, rate])
    return tempo, segments


SKIN_SOUNDS = [bank + "-" + name for bank in BANKS.values()
               for _, name in ((1, "hitnormal"), *ADDITIONS)]


def samples(folder: Path, names):
    """Read only requested local audio, never a path supplied by the browser."""
    result = {}
    remaining = 24 * 1024 * 1024
    extensions = (".wav", ".ogg", ".mp3")
    root = folder.resolve()
    for name in dict.fromkeys(names):
        if not name or ":" in name or PureWindowsPath(name).name != name:
            continue
        suffix = Path(name).suffix.lower()
        if suffix and suffix not in extensions:
            continue
        for ext in (("",) if suffix else extensions):
            try:
                file = (root / (name + ext)).resolve()
                if file.parent != root or file.suffix.lower() not in extensions or not file.is_file():
                    continue
                if file.stat().st_size > min(remaining, 4 * 1024 * 1024):
                    continue
                data = file.read_bytes()
                remaining -= len(data)
                result[name] = base64.b64encode(data).decode("ascii")
                break
            except (OSError, ValueError, RuntimeError):
                continue
    return result
