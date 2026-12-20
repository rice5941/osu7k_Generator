"""osu!mania 7K LN 譜面の解析 CLI（標準ライブラリのみ）。

  python tools/ln_analyze.py collection [--collection LN_Learning]
  python tools/ln_analyze.py map <file.osu> [...]

段位推定は NakuruTool の analyze_7k.dll をそのまま呼ぶ。DB パーサー、.osu の事前確認、
段位の表示名、LN ジャンルの判定は NakuruTool (C#) のロジックの移植（対応元は各関数に記載）。
外部ディレクトリは読み取りだけで、書き込み先はこのリポジトリの data/ に限る。
"""
from __future__ import annotations

import argparse
import bisect
import csv
import ctypes
import getpass
import hashlib
import json
import math
import os
import re
import statistics
import struct
import sys
import threading
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
DATA = REPO / "data"
DEFAULT_OSU = Path(r"E:\osu")
DEFAULT_DLL = Path(
    r"D:\work\test\NakuruTool_Avalonia_AOT\native\nakuru_7k_analyze\target\release\analyze_7k.dll"
)
KEYS = 7
MAX_OSU_BYTES = 16 * 1024 * 1024
WORKER_STACK = 16 * 1024 * 1024  # Analyze7kService.WorkerStackSize と同じ（段位エンジンの再帰用）
LINE_BREAK = re.compile("\r\n|[\r\n\f\u0085\u2028\u2029]")  # .NET EnumerateLines と同じ区切り


class AnalyzeError(Exception):
    """解析できなかった理由（NakuruTool の Analyze7kFailure と同じ名前）。"""

    def __init__(self, reason: str, detail: str = ""):
        super().__init__(detail or reason)
        self.reason = reason


# ── DB（CollectionDbParser / OsuDbParser / BinaryReaderHelper の移植） ──


class Reader:
    def __init__(self, data: bytes):
        self.data = data
        self.pos = 0

    def skip(self, n: int) -> None:
        self.pos += n
        if n < 0 or self.pos > len(self.data):
            raise ValueError(f"DB が途中で終わっています (offset {self.pos})")

    def unpack(self, fmt: str):
        value = struct.unpack_from(fmt, self.data, self.pos)[0]
        self.pos += struct.calcsize(fmt)
        return value

    def i32(self) -> int:
        return self.unpack("<i")

    def raw_string(self) -> bytes:
        prefix = self.unpack("<B")
        if prefix != 0x0B:
            return b""
        length = shift = 0
        while True:
            b = self.unpack("<B")
            length |= (b & 0x7F) << shift
            if not b & 0x80:
                break
            shift += 7
        start = self.pos
        self.skip(length)
        return self.data[start : self.pos]

    def string(self) -> str:
        return self.raw_string().decode("utf-8", "replace")


def read_collections(path: Path) -> dict[str, list[str]]:
    r = Reader(path.read_bytes())
    r.i32()  # version
    result: dict[str, list[str]] = {}
    for _ in range(r.i32()):
        name = r.string()
        hashes = [r.string() for _ in range(r.i32())]
        result.setdefault(name, []).extend(h for h in hashes if h)
    return result


def read_osu_db(path: Path, wanted: set[str]) -> dict[str, dict]:
    """osu!.db から wanted の MD5 の譜面だけを取り出す（全エントリを読み進める）。"""
    r = Reader(path.read_bytes())
    version = r.i32()
    r.skip(4 + 1 + 8)  # FolderCount, AccountUnlocked, UnlockDate
    r.raw_string()  # PlayerName
    modern = version >= 20140609
    found: dict[str, dict] = {}
    for _ in range(r.i32()):
        if version < 20191106:
            r.skip(4)
        s = [r.raw_string() for _ in range(9)]
        r.skip(15)  # status, counts, modified time
        r.skip(16 if modern else 4)  # AR, CS, HP, OD
        r.skip(8)  # slider velocity
        stars = None
        if modern:
            for ruleset in range(4):
                for _ in range(r.i32()):
                    mods = r.i32() if r.unpack("<B") == 0x08 else 0
                    kind = r.unpack("<B")
                    star = r.unpack("<d") if kind == 0x0D else r.unpack("<f") if kind == 0x0C else 0.0
                    if ruleset == 3 and mods == 0:
                        stars = star
        r.skip(12)  # drain, total, preview
        r.skip(17 * r.i32())  # timing points
        beatmap_id, set_id = r.i32(), r.i32()
        r.skip(4 + 4 + 7)  # thread, grades, offset + stack + ruleset
        r.raw_string()  # source
        r.raw_string()  # tags
        r.skip(2)
        r.raw_string()  # title font
        r.skip(10)
        folder = r.raw_string()
        r.skip(13 + (0 if modern else 2) + 5)

        md5 = s[7].decode("ascii", "replace").lower()
        if md5 in wanted and md5 not in found:
            text = [x.decode("utf-8", "replace") for x in s]
            found[md5] = {
                "artist": text[0], "title": text[2], "creator": text[4], "version": text[5],
                "beatmap_id": beatmap_id, "beatmapset_id": set_id, "star_rating": stars,
                "folder": folder.decode("utf-8", "replace"), "file": text[8],
            }
    return found


def resolve_songs(osu: Path) -> Path:
    """OsuSongsFolder.ResolveCore の移植。cfg からは BeatmapDirectory だけを読む。"""
    try:
        preferred = f"osu!.{getpass.getuser()}.cfg".lower()
    except (OSError, ImportError, KeyError):
        preferred = ""  # No user variables in some non-interactive shells.
    configs = [p for p in osu.glob("osu!.*.cfg") if len(p.name) > len("osu!..cfg")]
    configs.sort(key=lambda p: (p.name.lower() != preferred, -p.stat().st_mtime))
    for config in configs:
        with config.open(encoding="utf-8-sig", errors="replace") as f:
            for line in f:
                key, sep, value = line.strip().partition("=")
                if sep and key.strip().lower() == "beatmapdirectory":
                    value = value.strip().strip('"').strip()
                    if value and (osu / value).is_dir():  # 絶対パスなら osu は無視される
                        return osu / value
                    break
    return osu / "Songs"


def chart_path(songs: Path, folder: str, file: str) -> Path | None:
    """Analyze7kRules.AlternateChartPath と同じく、フォルダ名末尾の空白・ピリオドを除いても探す。"""
    for name in dict.fromkeys((folder, folder.rstrip(" ."))):
        if name and (songs / name / file).is_file():
            return songs / name / file
    return None


# ── .osu ──


def parse_header(raw: bytes) -> tuple[float, dict[str, str], list[str]]:
    """Analyze7kRules.TryReadChartHeader の移植。(OD, メタデータ, 全行) を返す。"""
    if len(raw) > MAX_OSU_BYTES or not raw.lstrip(b"\xef\xbb\xbf").lstrip(b" \t\r\n").startswith(b"osu file format v"):
        raise AnalyzeError("invalid_file")
    try:
        text = raw.removeprefix(b"\xef\xbb\xbf").decode("utf-8")
    except UnicodeDecodeError as e:
        raise AnalyzeError("invalid_file", str(e)) from e
    lines = LINE_BREAK.split(text)
    section, values = "", {}
    for line in lines:
        line = line.strip()
        if line.startswith("["):
            section = line
            if section == "[HitObjects]":
                break
        elif section in ("[General]", "[Difficulty]", "[Metadata]"):
            key, sep, value = line.partition(":")
            if sep:
                values[section + key.strip()] = value.strip()

    def setting(key: str) -> str | None:
        # 元の実装と同じく [General] と [Difficulty] を区別しない
        return values.get("[Difficulty]" + key, values.get("[General]" + key))

    try:
        cs = float(setting("CircleSize") or 0)
    except ValueError:
        cs = math.nan
    if setting("Mode") != "3" or not math.isfinite(cs) or round(cs) != KEYS:
        raise AnalyzeError("not_7k")
    od = 5.0
    if (od_text := setting("OverallDifficulty")) is not None:
        try:
            od = float(od_text)
        except ValueError as e:
            raise AnalyzeError("invalid_file", str(e)) from e
        if not 0 <= od <= 10:
            raise AnalyzeError("invalid_file", f"OD {od}")
    meta = {k.lower(): values.get("[Metadata]" + k, "") for k in ("Artist", "Title", "Creator", "Version")}
    return od, meta, lines


def parse_notes(lines: list[str]) -> list[tuple[float, float | None, int]]:
    """(開始 ms, LN の終了 ms または None, 列) を時刻順に返す。"""
    notes, section = [], ""
    for line in lines:
        line = line.strip()
        if line.startswith("["):
            section = line
            continue
        if section != "[HitObjects]" or not line or line.startswith("//"):
            continue
        parts = line.split(",")
        try:
            x, start, kind = float(parts[0]), float(parts[2]), int(parts[3])
            end = float(parts[5].split(":")[0]) if kind & 128 else None
            if not all(map(math.isfinite, (x, start, end or 0))):
                continue
        except (ValueError, IndexError):
            continue
        # 長さ 0 以下のホールドは通常ノーツとして数える
        notes.append((start, end if end is not None and end > start else None,
                      min(KEYS - 1, max(0, int(x * KEYS // 512)))))
    notes.sort(key=lambda n: (n[0], n[2]))
    return notes


# ── LN 統計 ──


def quantile(values: list[float], q: float) -> float:
    """線形補間の分位点（values はソート済み・空でない）。"""
    i = (len(values) - 1) * q
    lo = math.floor(i)
    hi = min(lo + 1, len(values) - 1)
    return values[lo] + (values[hi] - values[lo]) * (i - lo)


def peak_count(times: list[float], window: float) -> int:
    """半開区間 [t, t+window) に入る個数の最大（times はソート済み）。"""
    best = left = 0
    for right, t in enumerate(times):
        while t - times[left] >= window:
            left += 1
        best = max(best, right - left + 1)
    return best


def ln_stats(notes, sync_ms: float = 2.0, near_ms: float = 80.0) -> dict:
    """LN の統計。定義は tools/README.md を参照。"""
    heads = [n[0] for n in notes]
    holds = [n for n in notes if n[1] is not None]
    stats = {
        "note_count": len(notes),
        "ln_count": len(holds),
        "ln_ratio": len(holds) / len(notes) if notes else None,
    }
    releases = sorted(n[1] for n in holds)
    seconds = (heads[-1] - heads[0]) / 1000 if notes else 0
    stats["length_s"] = seconds
    stats["nps_avg"] = len(notes) / seconds if seconds > 0 else None
    stats["nps_peak_1s"] = peak_count(heads, 1000)
    stats["ln_per_s_avg"] = len(holds) / seconds if seconds > 0 else None
    stats["ln_per_s_peak_1s"] = peak_count([n[0] for n in holds], 1000)
    stats["releases_peak_1s"] = peak_count(releases, 1000)
    stats["actions_peak_1s"] = peak_count(sorted(heads + releases), 1000)

    durations = sorted(n[1] - n[0] for n in holds)
    for name, q in (("min", 0), ("p10", 0.1), ("median", 0.5), ("p90", 0.9), ("max", 1)):
        stats[f"ln_ms_{name}"] = quantile(durations, q) if durations else None
    stats["ln_ms_mean"] = statistics.fmean(durations) if durations else None

    # 同時ホールド数: 半開区間 [head, release) の掃引
    at_level: Counter[int] = Counter()
    level = peak = 0
    previous = None
    for t, delta in sorted([(n[0], 1) for n in holds] + [(n[1], -1) for n in holds]):
        if previous is not None:
            at_level[level] += t - previous
        level += delta
        peak = max(peak, level)
        previous = t
    active = sum(v for k, v in at_level.items() if k > 0)
    stats["hold_concurrency_max"] = peak
    stats["hold_concurrency_avg"] = sum(k * v for k, v in at_level.items()) / active if active else None
    for n in (2, 3, 4):
        stats[f"hold_time_share_ge{n}"] = sum(v for k, v in at_level.items() if k >= n) / active if active else None

    # 列ごとの索引
    col_heads = [[n[0] for n in notes if n[2] == c] for c in range(KEYS)]
    col_releases = [sorted(n[1] for n in holds if n[2] == c) for c in range(KEYS)]
    col_starts, col_max_end = [], []
    for c in range(KEYS):
        starts, ends, longest = [], [], -math.inf
        for s, e, col in holds:
            if col == c:
                longest = max(longest, e)
                starts.append(s)
                ends.append(longest)
        col_starts.append(starts)
        col_max_end.append(ends)

    def other_held(t: float, col: int) -> bool:
        """別の列に head < t < release のホールドがあるか。"""
        for c in range(KEYS):
            if c != col:
                i = bisect.bisect_left(col_starts[c], t)
                if i and col_max_end[c][i - 1] > t:
                    return True
        return False

    def nearest_other(index: list[list[float]], t: float, col: int) -> float:
        best = math.inf
        for c in range(KEYS):
            if c != col:
                i = bisect.bisect_left(index[c], t)
                best = min([best] + [abs(v - t) for v in index[c][max(0, i - 1) : i + 1]])
        return best

    count = len(holds)
    to_head = [nearest_other(col_heads, e, c) for _, e, c in holds]
    shares = {
        "release_while_holding_share": sum(other_held(e, c) for _, e, c in holds),
        "release_head_sync_share": sum(d <= sync_ms for d in to_head),
        "release_head_near_share": sum(sync_ms < d <= near_ms for d in to_head),
        "release_release_sync_share": sum(nearest_other(col_releases, e, c) <= sync_ms for _, e, c in holds),
    }
    for key, value in shares.items():
        stats[key] = value / count if count else None
    stats["head_during_hold_share"] = sum(other_held(s, c) for s, _, c in notes) / len(notes) if notes else None

    gaps = []  # LN を離してから同じ列の次の head まで
    for s, e, c in holds:
        i = bisect.bisect_right(col_heads[c], s)
        if i < len(col_heads[c]) and col_heads[c][i] >= e:
            gaps.append(col_heads[c][i] - e)
    stats["same_column_regrip_ms_median"] = statistics.median(gaps) if gaps else None
    return {k: round(v, 4) if isinstance(v, float) else v for k, v in stats.items()}


# ── 段位（DanLabels / DanBuckets / ManiaChartAnalysis の移植） ──

LEVELS = [str(i) for i in range(11)] + ["Gamma", "Azimuth", "Zenith", "Stellium"]


def dan_label(raw: float) -> str:
    """DanLabels.DisplayLabelOf と同じ表示名（例: 9th Dan Mid/High）。"""
    level = min(14, max(0, math.floor(raw + 0.5)))
    offset = math.floor((raw - level) * 1e6 + 0.5) / 1e6
    tier = ("Low" if offset < -0.3 else "Mid/Low" if offset < -0.1 else "Mid" if offset < 0.1
            else "Mid/High" if offset < 0.3 else "High")
    suffix = {1: "st", 2: "nd", 3: "rd"}.get(level, "th") if level <= 10 else ""
    return f"{LEVELS[level]}{suffix} Dan {tier}"


def ln_genres(dan: dict) -> list[str]:
    """DanBuckets.BucketIds(LN 側) と同じ判定。"""
    features = dan.get("bucketFeatures") or {}
    if features.get("version") != 1 or (features.get("lnRatio") or 0) < 0.375:
        return []
    scores: dict[str, float] = {}
    for p in features.get("patterns") or []:
        scores[p["id"]] = max(scores.get(p["id"], 0), p["score"])
    tags = (("General", ("lngeneral", "ln")), ("Tech", ("lntech",)),
            ("Inverse", ("lninverse",)), ("Release", ("lnrelease",)))
    return [name for name, ids in tags if any(scores.get(i, 0) >= 0.5 for i in ids)]


class Buffer(ctypes.Structure):
    _fields_ = [("ptr", ctypes.c_void_p), ("len", ctypes.c_size_t), ("capacity", ctypes.c_size_t)]


class Engine:
    """analyze_7k.dll（Analyze7kNative と同じ呼び方。複数スレッド可）。"""

    def __init__(self, path: Path):
        self.path = path.resolve()
        self.sha256 = hashlib.sha256(self.path.read_bytes()).hexdigest()
        dll = ctypes.CDLL(str(self.path))
        out = ctypes.POINTER(Buffer)
        self._analyze, self._version, self._free = dll.a7k_analyze, dll.a7k_engine_version, dll.a7k_free
        self._analyze.argtypes = [ctypes.c_char_p, ctypes.c_size_t, ctypes.c_char_p, ctypes.c_size_t, out]
        self._analyze.restype = ctypes.c_int
        self._version.argtypes, self._version.restype = [out], ctypes.c_int
        self._free.argtypes, self._free.restype = [Buffer], None
        buffer = Buffer()
        status = self._version(ctypes.byref(buffer))
        self.version = self._take(buffer).decode()
        if status != 0:
            raise RuntimeError(f"a7k_engine_version: status {status}")

    def _take(self, buffer: Buffer) -> bytes:
        try:
            return ctypes.string_at(buffer.ptr, buffer.len) if buffer.ptr else b""
        finally:
            self._free(buffer)

    def analyze(self, raw: bytes, od: float) -> dict:
        request = json.dumps({"od": od}).encode()
        buffer = Buffer()
        status = self._analyze(raw, len(raw), request, len(request), ctypes.byref(buffer))
        response = json.loads(self._take(buffer) or b"{}")
        if status != 0:
            message = response.get("error") or f"status {status}"
            low = message.lower()
            reason = ("no_dan_estimate" if "no dan estimate" in low
                      else "not_7k" if "only 7k" in low or "unsupported" in low else "engine_error")
            raise AnalyzeError(reason, message)
        return response


def evaluate(engine: Engine, path: Path, args) -> dict:
    """1譜面を解析する。失敗は status と error に入れて返す。"""
    row: dict = {"path": str(path), "status": "ok"}
    try:
        raw = path.read_bytes()
        row["file_md5"] = hashlib.md5(raw).hexdigest()
        od, meta, lines = parse_header(raw)
        row.update(meta, od=od)
        row.update(ln_stats(parse_notes(lines), args.sync_ms, args.near_ms))
        response = engine.analyze(raw, od)
        dan, prism = response["dan"], response["prism"]
        ln = (dan.get("ln") or {}).get("raw_dan")
        regular = (dan.get("regular") or {}).get("raw_dan")
        genres = ln_genres(dan)
        row.update({
            "ln_dan": ln,
            "ln_dan_label": dan_label(ln) if ln is not None else None,
            "ln_dan_genres": genres,
            # IsLnDanReference: NakuruTool が参考値として薄く表示する段位
            "ln_dan_reference": ln is not None and not genres and dan.get("primary_family") != "ln",
            "regular_dan": regular,
            "regular_dan_label": dan_label(regular) if regular is not None else None,
            "primary_family": dan.get("primary_family"),
            "eligible": dan.get("eligible", False),
            "vibro": dan.get("vibro", True),
            "prism_overall": prism["overall"],
            "prism_ln_overall": prism["ln"] if prism.get("ln", 0) > 0 else None,
        })
    except AnalyzeError as e:
        row.update(status=e.reason, error=str(e))
    except OSError as e:
        row.update(status="file_missing", error=str(e))
    return row


# ── 出力 ──

COLUMNS = """md5 status error md5_match artist title version creator beatmap_id beatmapset_id star_rating od
ln_dan ln_dan_label ln_dan_genres ln_dan_reference regular_dan regular_dan_label primary_family eligible vibro
prism_overall prism_ln_overall note_count ln_count ln_ratio length_s
ln_ms_min ln_ms_p10 ln_ms_median ln_ms_mean ln_ms_p90 ln_ms_max
hold_concurrency_max hold_concurrency_avg hold_time_share_ge2 hold_time_share_ge3 hold_time_share_ge4
release_while_holding_share release_head_sync_share release_head_near_share release_release_sync_share
head_during_hold_share same_column_regrip_ms_median
nps_avg nps_peak_1s ln_per_s_avg ln_per_s_peak_1s releases_peak_1s actions_peak_1s path file_md5""".split()
MEDIAN_COLUMNS = COLUMNS[COLUMNS.index("prism_overall") : COLUMNS.index("path")]


def median_of(rows: list[dict], key: str):
    values = [r[key] for r in rows if r.get(key) is not None]
    return round(statistics.median(values), 4) if values else None


def dan_summary(rows: list[dict]) -> dict:
    values = sorted(r["ln_dan"] for r in rows if r.get("ln_dan") is not None)
    if not values:
        return {"count": 0}
    median = round(statistics.median(values), 4)
    return {
        "count": len(values), "median": median, "median_label": dan_label(median),
        "min": values[0], "p25": round(quantile(values, 0.25), 4),
        "p75": round(quantile(values, 0.75), 4), "max": values[-1],
        "by_label": {dan_label(v): n for v, n in sorted(Counter(values).items())},
    }


def compare_cache(rows: list[dict], path: Path) -> dict:
    """NakuruTool の解析キャッシュ（Analyze7kCacheRecord）と突き合わせる。"""
    wanted = {r["md5"]: r for r in rows if r["status"] == "ok"}
    cached = {}
    with path.open(encoding="utf-8") as f:
        for line in f:
            try:
                record = json.loads(line)
            except ValueError:
                continue
            if record.get("md5") in wanted and "reason" not in record:
                cached[record["md5"]] = record
    bits = {"General": 1, "Tech": 2, "Inverse": 4, "Release": 8}
    differences = []
    for md5, record in cached.items():
        row = wanted[md5]
        ours = (row["ln_dan"], row["regular_dan"], row["primary_family"], sum(bits[g] for g in row["ln_dan_genres"]))
        theirs = (record.get("ld"), record.get("rd"), record.get("pf"), record.get("lg") or 0)
        if ours != theirs:
            differences.append({"md5": md5, "ours": ours, "cache": theirs})
    return {"file": str(path), "compared": len(cached), "not_in_cache": len(wanted) - len(cached),
            "different": len(differences), "differences": differences[:20]}


def run_collection(args) -> int:
    name = args.collection
    collections = read_collections(args.osu_dir / "collection.db")
    matches = [c for c in collections if c.casefold() == name.casefold()]
    if name not in collections and len(matches) == 1:
        name = matches[0]
    out = (args.out or DATA / re.sub(r'[<>:"/\\|?*]', "_", name)).resolve()
    if not out.is_relative_to(DATA.resolve()):
        raise SystemExit(f"出力先は {DATA} の中だけです: {out}")
    if name not in collections:
        near = [c for c in collections if "ln" in c.lower()]
        raise SystemExit(f"コレクション {name!r} がありません。LN を含む名前: {near}")
    entries = [h.lower() for h in collections[name]]
    hashes = list(dict.fromkeys(entries))
    beatmaps = read_osu_db(args.osu_dir / "osu!.db", set(hashes))
    songs = resolve_songs(args.osu_dir)
    engine = Engine(args.dll)

    def work(md5: str) -> dict:
        info = beatmaps.get(md5)
        if info is None:
            return {"md5": md5, "status": "not_in_osu_db"}
        info = dict(info)
        folder, file = info.pop("folder"), info.pop("file")
        path = chart_path(songs, folder, file)
        if path is None:
            return {"md5": md5, **info, "status": "file_missing", "path": str(songs / folder / file)}
        result = evaluate(engine, path, args)
        row = {**result, **info, "md5": md5}
        if "file_md5" in result:
            row["md5_match"] = result["file_md5"] == md5
        return row

    threading.stack_size(WORKER_STACK)
    rows = []
    with ThreadPoolExecutor(args.jobs) as pool:
        for i, row in enumerate(pool.map(work, hashes), 1):
            rows.append(row)
            if i % 100 == 0 or i == len(hashes):
                print(f"{i}/{len(hashes)}", file=sys.stderr)
    rows.sort(key=lambda r: (r.get("ln_dan") is None, r.get("ln_dan") or 0, r["md5"]))

    ok = [r for r in rows if r["status"] == "ok"]
    ln_primary = [r for r in ok if r["primary_family"] == "ln"]
    summary = {
        "collection": name,
        "counts": {
            "collection_entries": len(entries), "unique_maps": len(hashes),
            "found_in_osu_db": len(beatmaps), "analyzed": len(ok),
            "by_status": dict(Counter(r["status"] for r in rows)),
            "md5_changed_on_disk": sum(r.get("md5_match") is False for r in rows),
            "primary_family": dict(Counter(str(r["primary_family"]) for r in ok)),
            "ln_dan_reference": sum(r["ln_dan_reference"] for r in ok),
            "ln_dan_genres": dict(Counter(g for r in ok for g in r["ln_dan_genres"])),
            "vibro": sum(r["vibro"] for r in ok), "ineligible": sum(not r["eligible"] for r in ok),
        },
        "ln_dan_all": dan_summary(ok),
        "ln_dan_primary_ln": dan_summary(ln_primary),
        "medians": {c: median_of(ok, c) for c in MEDIAN_COLUMNS},
        "parameters": {"sync_ms": args.sync_ms, "near_ms": args.near_ms},
        "engine": {"version": engine.version, "dll": str(engine.path), "sha256": engine.sha256},
        "songs_folder": str(songs),
    }
    if args.compare_cache:
        summary["cache_comparison"] = compare_cache(rows, args.compare_cache)

    out.mkdir(parents=True, exist_ok=True)
    if args.format in ("csv", "both"):
        with (out / "maps.csv").open("w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, COLUMNS)
            writer.writeheader()
            for row in rows:
                writer.writerow({**row, "ln_dan_genres": "|".join(row.get("ln_dan_genres", []))})
    if args.format in ("json", "both"):
        (out / "maps.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    text = json.dumps(summary, ensure_ascii=False, indent=2)
    (out / "summary.json").write_text(text, encoding="utf-8")
    print(text)
    print(f"出力: {out}", file=sys.stderr)
    return 0 if ok else 1


def run_map(args) -> int:
    engine = Engine(args.dll)
    threading.stack_size(WORKER_STACK)
    with ThreadPoolExecutor(min(args.jobs, len(args.files))) as pool:
        rows = list(pool.map(lambda p: evaluate(engine, p.resolve(), args), args.files))
    print(json.dumps(rows, ensure_ascii=False, indent=2))
    return 0 if all(r["status"] == "ok" for r in rows) else 1


def main(argv=None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--dll", type=Path, default=DEFAULT_DLL, help="analyze_7k.dll のパス")
    common.add_argument("--jobs", type=int, default=max(1, (os.cpu_count() or 2) // 2), help="並列数（既定: 論理コアの半分）")
    common.add_argument("--sync-ms", type=float, default=2.0, help="同時とみなす差 (ms)")
    common.add_argument("--near-ms", type=float, default=80.0, help="近接とみなす差 (ms)")
    parser = argparse.ArgumentParser(description="osu!mania 7K LN 譜面の解析")
    commands = parser.add_subparsers(dest="command", required=True)
    c = commands.add_parser("collection", parents=[common], help="コレクション全体を解析して data/ に出力")
    c.add_argument("--collection", default="LN_Learning")
    c.add_argument("--osu-dir", type=Path, default=DEFAULT_OSU)
    c.add_argument("--out", type=Path, help="出力フォルダ（data/ の中。既定: data/<コレクション名>）")
    c.add_argument("--format", choices=("csv", "json", "both"), default="csv")
    c.add_argument("--compare-cache", type=Path, help="NakuruTool の results-*.jsonl と段位を突き合わせる")
    c.set_defaults(run=run_collection)
    m = commands.add_parser("map", parents=[common], help=".osu を個別に解析して JSON を標準出力へ")
    m.add_argument("files", type=Path, nargs="+")
    m.set_defaults(run=run_map)
    args = parser.parse_args(argv)
    if args.jobs < 1:
        parser.error("--jobs は 1 以上")
    return args.run(args)


if __name__ == "__main__":
    sys.exit(main())
