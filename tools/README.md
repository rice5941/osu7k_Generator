# ln_analyze.py

osu!mania 7K の LN 譜面を解析する CLI。Python 3.11 以上（Windows x64）の標準ライブラリだけで動く。
osu! と NakuruTool のフォルダは読み取りだけで、書き込み先は `data/` に限る。

```powershell
# LN_learning 全体 → data/LN_learning/maps.csv と summary.json
python tools/ln_analyze.py collection

# 別のコレクション、CSV と JSON の両方、NakuruTool の解析キャッシュとの突き合わせ
python tools/ln_analyze.py collection --collection "名前" --format both --compare-cache <results-*.jsonl>

# .osu を個別に解析（JSON を標準出力へ。複数指定可）
python tools/ln_analyze.py map "E:\path\to\map.osu"

# テスト
python tools/test_ln_analyze.py
```

`--osu-dir`（既定 `E:\osu`）、`--dll`、`--jobs`、`--out`（`data/` の中）、`--sync-ms`、`--near-ms` も指定できる。

## 段位

- `ln_dan` / `regular_dan`: `analyze_7k.dll` の `raw_dan` をそのまま出す。`*_label` は NakuruTool の表示名。
- `ln_dan_genres`: NakuruTool と同じ General / Tech / Inverse / Release の判定。
- `ln_dan_reference`: NakuruTool が参考値として薄く表示する LN 段位。
- `md5_match`: ディスク上の .osu がコレクションの MD5 と同じか。違っても NakuruTool と同じく今の中身を解析する。
- 解析できない譜面も行を残し、理由を `status` に入れる。
- `summary.json` の段位の中央値は、LN 段位のある全譜面（`ln_dan_all`）と主分類が LN の譜面（`ln_dan_primary_ln`）の2つ。

## LN 統計

`*_share` は 0〜1 の割合。長さ 0 以下のホールドは通常ノーツとして数える。

| 列 | 定義 |
|---|---|
| `ln_ratio` | LN 数 ÷ 全ノーツ数 |
| `ln_ms_*` | LN の長さ (ms) |
| `hold_concurrency_max` / `_avg` | 同時ホールド数の最大 / 時間平均（1つ以上ホールド中の時間だけ） |
| `hold_time_share_geN` | ホールド中の時間のうち、N 個以上を同時に押している割合 |
| `release_while_holding_share` | 離す瞬間に別の列をホールド中の LN の割合 |
| `release_head_sync_share` | 離す時刻の ±`sync-ms`（2ms）に別の列の head がある LN の割合 |
| `release_head_near_share` | 別の列の最も近い head との差が `sync-ms` 超 `near-ms`（80ms）以下の LN の割合 |
| `release_release_sync_share` | 離す時刻の ±`sync-ms` に別の列の release がある LN の割合 |
| `head_during_hold_share` | 別の列をホールド中に押す head の割合（全ノーツが分母） |
| `same_column_regrip_ms_median` | LN を離してから同じ列の次の head までの中央値 |
| `nps_avg`, `ln_per_s_avg` | 最初の head から最後の head までの平均密度 |
| `*_peak_1s` | 1 秒間の最大数。`actions` は head + release |
