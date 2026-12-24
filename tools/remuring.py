#!/usr/bin/env python3
"""osu!mania 7K 譜面分析ユーティリティ（stdlib のみ）。
使い方: python remuring.py a.osu [b.osu ...]  -> 1ファイルにつき1行の JSON (JSON Lines)
検出対象: 12分(3連符 1/3・2/3)、スイング、24分・32分バースト(3行以上)、ディレイLN和音。許容誤差は 4ms。"""
import sys, json, math, bisect

TOL = 4.0  # 許容誤差 (ms)


def parse(path):
    reds, notes, sec = [], [], None
    mode = keys = None
    with open(path, encoding="utf-8-sig", errors="replace") as f:
        for line in f:
            s = line.strip()
            if not s or s.startswith("//"):
                continue
            if s.startswith("["):
                sec = s
                continue
            if sec == "[General]" and s.startswith("Mode:"):
                mode = int(s.split(":")[1])
            if sec == "[Difficulty]" and s.startswith("CircleSize:"):
                keys = float(s.split(":")[1])
            p = s.split(",")
            if sec == "[TimingPoints]" and len(p) >= 2:
                t, bl = float(p[0]), float(p[1])
                red = int(p[6]) == 1 if len(p) > 6 else bl > 0  # 赤線 = uninherited
                if red and bl > 0:
                    reds.append((t, bl))
            elif sec == "[HitObjects]" and len(p) >= 5:
                k = min(6, max(0, int(float(p[0]) * 7 // 512)))
                t, typ = int(float(p[2])), int(p[3])
                end = int(float(p[5].split(":")[0])) if typ & 128 and len(p) > 5 else None
                notes.append((t, k, end))
    if (mode, keys) != (3, 7):
        raise ValueError("expected osu!mania 7K")
    reds.sort()
    notes.sort()
    return reds, notes


def ts(t):
    t = max(0, int(round(t)))
    return f"{t // 60000:02d}:{t // 1000 % 60:02d}:{t % 1000:03d}"


def keys1(ks):
    return sorted(k + 1 for k in ks)  # キー番号は 1 始まり


def analyze(path):
    reds, notes = parse(path)
    if not reds:
        raise ValueError("no red (uninherited) timing points")
    rtimes = [r[0] for r in reds]

    def red(t):
        i = max(0, bisect.bisect_right(rtimes, t + TOL) - 1)
        return i, reds[i][0], reds[i][1]

    def pos(t):  # (赤線番号, 拍番号, 拍内位置ラベル or None, beatLength)
        i, t0, bl = red(t)
        n = math.floor((t - t0 + TOL) / bl)
        off = t - t0 - n * bl
        for name, fr in (("0", 0), ("1/3", 1 / 3), ("1/2", 1 / 2), ("2/3", 2 / 3)):
            if abs(off - fr * bl) <= TOL:
                return i, n, name, bl
        return i, n, None, bl

    rows = []  # 同時押し(4ms以内)を1行にまとめる
    for t, k, e in notes:
        if rows and t - rows[-1][0] <= TOL:
            rows[-1][1].add(k)
        else:
            rows.append([t, {k}])

    trip, beats = [], {}
    for t, ks in rows:
        i, n, name, _ = pos(t)
        if name:
            beats.setdefault((i, n), {})[name] = (t, ks)
        if name in ("1/3", "2/3"):
            trip.append({"time": t, "ts": ts(t), "pos": name, "keys": keys1(ks)})

    swing = []  # 拍頭 + 2/3 があり、1/2 と 1/3 が無い拍
    for (i, n), d in sorted(beats.items()):
        if "0" in d and "2/3" in d and "1/2" not in d and "1/3" not in d:
            (th, kh), (tt, kt) = d["0"], d["2/3"]
            swing.append({"time": th, "ts": ts(th), "keys": keys1(kh),
                          "offbeat_time": tt, "offbeat_ts": ts(tt), "offbeat_keys": keys1(kt)})

    def fast_runs(divisor):
        bursts, run = [], [rows[0]] if rows else []
        for r in rows[1:] + [None]:  # 1/divisor 拍間隔で3行以上連続
            if r and abs((r[0] - run[-1][0]) - red(run[-1][0])[2] / divisor) <= TOL:
                run.append(r)
                continue
            if len(run) >= 3:
                bursts.append({"time": run[0][0], "ts": ts(run[0][0]), "end": run[-1][0],
                               "rows": len(run), "keys": [keys1(ks) for _, ks in run]})
            run = [r] if r else []
        return bursts

    holds = sorted((e, t, k) for t, k, e in notes if e is not None)
    clusters = []  # 終点が 4ms 以内の LN をまとめる
    for h in holds:
        if clusters and h[0] - clusters[-1][0][0] <= TOL:
            clusters[-1].append(h)
        else:
            clusters.append([h])
    delay = []
    for c in clusters:
        if len(c) < 2:
            continue
        steps = []  # 同時始点は1ステップとして許容
        for e, t, k in sorted(c, key=lambda h: (h[1], h[2])):
            if steps and t - steps[-1][0] <= TOL:
                steps[-1][1].append(k)
            else:
                steps.append([t, [k]])
        chain = [steps[0]]
        for s in steps[1:] + [None]:
            if s and s[0] - chain[-1][0] <= red(chain[-1][0])[2] / 2 + TOL:
                chain.append(s)
                continue
            ks = [k for _, kk in chain for k in kk]
            if len(chain) >= 2 and len(set(ks)) == len(ks):
                tails = [e for e, t, k in c if t >= chain[0][0] - TOL and t <= chain[-1][0] + TOL]
                delay.append({"time": chain[0][0], "ts": ts(chain[0][0]),
                              "tail": min(tails), "tail_ts": ts(min(tails)),
                              "starts": [st for st, _ in chain],
                              "keys": [keys1(kk) for _, kk in chain]})
            chain = [s] if s else []

    # Count complete triplets separately. A hit at 2/3 alone can just be swing.
    times = [r[0] for r in rows]
    full = []
    for d in beats.values():
        if {"0", "1/3", "2/3"} <= d.keys():
            t = d["0"][0]
            end = t + red(t)[2] - TOL
            isolated = bisect.bisect_left(times,end) - bisect.bisect_left(times,t) == 3
            full.append({"time": t, "isolated": isolated, "keys": [keys1(d[x][1]) for x in ("0", "1/3", "2/3")]})
    ex = {"full_triplets": full, "triplet_12th": trip, "swing": swing, "burst_24th": fast_runs(6), "burst_32nd": fast_runs(8), "delay_ln_chord": delay}
    return {"file": str(path), "notes": len(notes), "holds": len(holds), "rows": len(rows),
            "red_lines": len(reds), "counts": {k: len(v) for k, v in ex.items()}, "examples": ex}


def main(argv):
    if not argv:
        print("usage: remuring.py FILE.osu [FILE.osu ...]", file=sys.stderr)
        return 2
    rc = 0
    for p in argv:
        try:
            rec = analyze(p)
        except Exception as exc:  # 解析失敗はエラー行として出力して続行
            rec, rc = {"file": p, "error": f"{type(exc).__name__}: {exc}"}, 1
        print(json.dumps(rec, ensure_ascii=False))
    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
