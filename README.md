# osu7k_Generator

7K の LN 譜面を作り、試遊の感想を区間ごとに蓄積する。現在は5曲・21譜面の生成コードと検査結果を保存している。Transformer の学習はまだ行っていない。

**作譜方針**　段位は作り始める際の目安とし、完成時の推定値をそのまま記録する。区間の指摘にはその場所で対応し、段位を合わせるために他の箇所の密度や拘束を変えない。

**[5曲・21譜面の総括と次曲の作譜方針](analysis/Progress.md)**　｜　[区間別の試遊記録](analysis/feedback.csv)　｜　[7K Review の使い方](tools/review/README.md)

## 譜面を再生して指摘を残す

[7K Review.cmd](7K%20Review.cmd) をダブルクリック。波形のドラッグか I / O で区間を選び、コメントを保存する。試遊記録は `data/reviews/<譜面MD5>.json` に残る。[操作と設定](tools/review/README.md)

波形下のグラフでは小節ごとのPRISM LN負荷・総合負荷と、その小節から8小節のLN段位を比較できる。「小節一覧」から難易度順に並べ、気になる小節を選んでループ再生できる。

## 最新の譜面

完成版は **バッドビートベイビー [Double Down]**、**キルゼムオール [Ricochet]**、**Zi Qiang Hao [Overdrive]**。作譜の記録は[バッドビートベイビーの12分とディレイ](analysis/Double-Down.md)、[キルゼムオール全4稿](analysis/Ricochet.md)、[Zi Qiang Hao 全2稿](analysis/Limited-Express.md)にまとめた。

[「きれいな譜面」全9譜面の試聴記録・配置例・旧稿との比較](analysis/Clean-7K.md)

|曲|譜面ファイル|7K Review|全曲LN段位|
|---|---|---|---|
|バッドビートベイビー|[Double Down](songs/La%20priere%20-%20Bad%20Beat%20Baby%20%28Codex%29%20%5BDouble%20Down%5D.osu)|[冒頭から](http://127.0.0.1:17809/?map=614902fee96868495ba6b1a47391f487)|11.0|
|Zi Qiang Hao|[Overdrive](songs/itaojirou%20-%20Zi%20Qiang%20Hao%20%28Codex%29%20%5BOverdrive%5D.osu)|[冒頭から](http://127.0.0.1:17809/?map=b3a14ed39bc74ef83159661fd064e469)|10.0|
|キルゼムオール|[Ricochet](songs/lapix%20feat.%20Aitsuki%20Nakuru%20-%20Kill%20Them%20All%20%28Codex%29%20%5BRicochet%5D.osu)|[冒頭から](http://127.0.0.1:17809/?map=ca940be9ea6bac97ac9fc7cd3cd41bec)|12.0|
|Nautical Star|[Parallax](songs/La%20priere%20-%20Nautical%20Star%20%28Codex%29%20%5BParallax%5D.osu)|[冒頭のシンセ](http://127.0.0.1:17809/?map=75faf08af88e686da5afebb4a3c36567&t=9)|12.0|
|Predatory|[Pursuit](songs/Aitsuki%20Nakuru%20-%20Predatory%20%28Codex%29%20%5BPursuit%5D.osu)|[電子音の刻み](http://127.0.0.1:17809/?map=e62cb9e09d1b15689341cda79c7ef45b&t=12)|12.0|

音源とOSZはローカル限定。手元の `バッドビートベイビー.mp3`、`VHplQ2hpYW5n_tze-chiang.ogg`、`キルゼムオール.mp3`、`Nautical Star.mp3`、`Predatory.mp3` を `songs` に置く。上の再生リンクは7K Reviewの起動中に使える。再出力すると同名の譜面とOSZを上書きする。

- バッドビートベイビーの完成版 Double Down は `python charts/double_down.py` で再出力し、`python charts/check_double_down.py` で検査する。[Remuringの15譜面を聴いて反映した配置](analysis/Double-Down.md)
- Zi Qiang Hao 完成版の Overdrive は `python charts/overdrive.py` で再出力し、`python charts/check_overdrive.py` で検査する。[第2稿のドラムロール](analysis/Limited-Express.md#第2稿-overdrive)
- Limited Express は `python charts/express.py` で再出力し、`python charts/check_express.py` で検査する。[初稿の旋律と声ネタの配置](analysis/Limited-Express.md)
- キルゼムオール完成版の Ricochet は `python charts/ricochet.py` で再出力し、`python charts/check_ricochet.py` で検査する。[完成版の和音と連打の変化](analysis/Ricochet.md)
- Crossfire は `python charts/crossfire.py` で再出力し、`python charts/check_crossfire.py` で検査する。[第3稿の連打と等速表示](analysis/Crossfire.md)
- Backlash は `python charts/backlash.py` で再出力し、`python charts/check_backlash.py` で検査する。[18件の指摘と第2稿](analysis/Backlash.md)
- Venom は `python charts/venom.py` で再出力し、`python charts/check_venom.py` で検査する。[初稿の聴きどころと検査記録](analysis/Venom.md)
- Parallax と Pursuit は `python charts/clean_mix.py` で再出力し、`python charts/check_clean_mix.py` で検査する。

## 2曲目　Predatory [Recoil]

第4稿 **Recoil** を試遊後の基準版として採用。[4稿・20件のレビューの総括](analysis/Predatory-summary.md) と [区間別の試遊記録](analysis/feedback.csv) を次の作譜に使う。

[第4稿の音源入り OSZ](Predatory%207K%20-%20Recoil.osz)　｜　[1:49の修正記録](analysis/Recoil.md)　｜　[スコア](charts/recoil.py)　｜　[評価値](analysis/predatory-v4.json)

185 BPM、LN 12.0。再出力は `python charts/recoil.py`、検査は `python charts/check_recoil.py`。

### 第3稿 [Overtone]

[第3稿の音源入り OSZ](Predatory%207K%20-%20Overtone.osz)　｜　[7件の指摘と修正結果](analysis/Overtone.md)　｜　[スコア](charts/overtone.py)　｜　[評価値](analysis/predatory-v3.json)

185 BPM、LN 12.0。再出力は `python charts/overtone.py`、検査は `python charts/check_overtone.py`。

### 第2稿 [Refraction]

[第2稿の音源入り OSZ](Predatory%207K%20-%20Refraction.osz)　｜　[12件の指摘と修正結果](analysis/Refraction.md)　｜　[スコア](charts/refraction.py)　｜　[評価値](analysis/predatory-v2.json)

185 BPM、LN 12.0。再出力は `python charts/refraction.py`、比較検査は `python charts/check_refraction.py`。初稿と別の難易度として保存している。

### 初稿 [Afterimage]

[音源入り OSZ](Predatory%207K%20-%20Afterimage.osz)　｜　[試遊用初稿の作譜記録](analysis/Predatory.md)　｜　[スコア](charts/predatory.py)　｜　[評価値](analysis/predatory-v1.json)

185 BPM、LN 12.0。再出力は `python charts/predatory.py`、検査は `python charts/check_predatory.py`。

## 1曲目のまとめ

Nautical Star は第8作 [Relay](analysis/Relay.md) を試遊で好評だった基準版として採用。[330譜面の分析から8回の作譜で分かったこと](analysis/Nautical-Star.md) と [区間別の試遊記録](analysis/feedback.csv) を次の曲の比較に使う。Git には譜面と生成コード、分析結果を収録し、音源・OSZ・参考譜面の原本はローカルに置く。

## ボーカル曲の作譜方針

**主旋律とハモりをLNで追い、空いた指で伴奏のリズムを拾う。** [Trinityの試遊評価](analysis/Trinity.md)を受け、今後のボーカル曲では次の順で作譜する。

1. 主旋律のロングトーンに合わせてLNの始点と終点を決める。歌い手が交代しても前の声が残る場合は、別の指で次の声を迎える。
2. ハモりやコーラスの入りでLNを重ねる。伸び続ける声は保持し、動く声だけ押し替える。声が一緒に切れれば同時に、余韻がずれれば順に離す。
3. 残った指でドラム、ベース、ピアノなどの特徴的な音を拾う。伴奏が前に出る部分では、その音を配置の中心にする。
4. 音の少ないA・Bメロでは、歌の重なりと離し方で変化を作る。難易度を調整するときは、歌の長さを保ちながら伴奏の厚みや担当する指を変える。1・4・7列の拘束も使い、同じ形が続くときは別の運指を試す。

声部数やレーンは曲に合わせる。[Trinityの声部別LN](analysis/trinity-voices.csv)は歌い継ぎや和声を検討するための実例として使う。

## 第8作　Nautical Star [Relay]

[音源入り OSZ](Nautical%20Star%207K%20-%20Relay.osz)　｜　[伴奏の切り替えと連打の記録](analysis/Relay.md)　｜　[作譜スコア](charts/relay.py)　｜　[評価値](analysis/nautical-v8.json)

LN 12.0。歌の途中で入る裏音や語尾に重なるドラムを3連符で拾い、サビの8分を担当する指を交代する。再出力は `python charts/relay.py`、検査は `python charts/check_relay.py`。

## 第7作　Nautical Star [Crossrhythm]

[音源入り OSZ](Nautical%20Star%207K%20-%20Crossrhythm.osz)　｜　[コンフレと3連の作譜記録](analysis/Crossrhythm.md)　｜　[作譜スコア](charts/crossrhythm.py)　｜　[評価値](analysis/nautical-v7.json)

LN 12.0。各サビのピアノに16分を重ね、3連の頭を長いLNで保持する。再出力は `python charts/crossrhythm.py`、検査は `python charts/check_crossrhythm.py`。

## 第6作　Nautical Star [Counterpoint]

[音源入り OSZ](Nautical%20Star%207K%20-%20Counterpoint.osz)　｜　[伴奏の採譜と比較](analysis/Counterpoint.md)　｜　[作譜スコア](charts/counterpoint.py)　｜　[評価値](analysis/nautical-v6.json)

LN 12.0。サビの歌の合間にピアノとドラムを前に出し、1番と終盤のドラムを異なる運指にした。再出力は `python charts/counterpoint.py`、検査は `python charts/check_counterpoint.py`。

## 第5作　Nautical Star [Trinity]

[音源入り OSZ](Nautical%20Star%207K%20-%20Trinity.osz)　｜　[3声の作譜記録](analysis/Trinity.md)　｜　[声部別のLN](analysis/trinity-voices.csv)　｜　[評価値](analysis/nautical-v5.json)

LN 12.0。3回のサビと12分地帯はPolarisの配置を維持し、A・Bメロと静かな間奏で歌と伴奏を分けた。再出力は `python charts/trinity.py`、検査は `python charts/check_trinity.py`。

## 第4作　Nautical Star [Polaris]

[音源入り OSZ](Nautical%20Star%207K%20-%20Polaris.osz)　｜　[Pengdoll・rukaの分析と作譜記録](analysis/Polaris.md)　｜　[作譜スコア](charts/polaris.py)　｜　[評価値](analysis/nautical-v4.json)

LN 12.0。1サビを強化し、3:05からの12分にガチ押し、シールド、ジャックを採用。ラスサビでは歌の保持と和音の動きを分けた。再出力は `python charts/polaris.py`、検査は `python charts/check_polaris.py`。

## 第3作　Nautical Star [Undertow]

[音源入り OSZ](Nautical%20Star%207K%20-%20Undertow.osz)　｜　[歌と配置の対応・サビの比較](analysis/Undertow.md)　｜　[作譜スコア](charts/undertow.py)　｜　[評価値](analysis/nautical-v3.json)

LN 12.0。3:06 からの歌を3連主体で組み、3回のサビで押し替えと保持を増やした。再出力は `python charts/undertow.py`、検査は `python charts/check_undertow.py`。前2作は比較用に残してある。

## 第2作　Nautical Star [Crosscurrent]

[音源入り OSZ](Nautical%20Star%207K%20-%20Crosscurrent.osz)　｜　[初作との比較・試遊のポイント](analysis/Crosscurrent.md)　｜　[作譜スコア](charts/crosscurrent.py)

初作と同じ LN 12.0 で、混合和音、重なる階段、フレーズ間の拘束の変化を試す。新版を再出力するには `python charts/crosscurrent.py`、検査するには `python charts/check_nautical.py --v2` を実行する。

## 配置研究

- [7K 配置図鑑](data/patterns/index.html) で、同じ入り方からの4つの離し方と、全330譜面・初作の14分類を見比べられる。実譜面の抜粋を含むためローカル限定。
- [第2回分析と次の比較案](analysis/patterns/README.md) に実例の曲中時刻、段位別の比較、測定方法を記録した。
- 初回のコレクション集計後に `python tools/study.py` で再生成する。初作の MD5 を固定しているため、改稿は v1 とは別のファイルにする。

## 第1作　La prière / Nautical Star

[Guiding Light の譜面](songs/La%20priere%20-%20Nautical%20Star%20%28Codex%29%20%5BGuiding%20Light%5D.osu) は7K、182 BPM、OD 2.5、NakuruTool 推定 LN 12.0。osu! で遊ぶ場合は、手元で書き出した `Nautical Star 7K.osz` を開く。音源とパッケージはローカル限定で Git の追跡対象外。

- [コレクション分析、配置の意図、比較したい区間](analysis/LN_learning.md)
- [評価値](analysis/nautical-v1.json) と [試遊メモ用 CSV](analysis/feedback.csv)
- [作譜データと書き出し処理](charts/nautical.py)
- [NakuruTool を利用する解析 CLI](tools/README.md)

## ローカルで再現する

Windows x64、Python 3.11 以上。解析には NakuruTool の analyze_7k.dll を利用する。DB と曲ファイルを読み取り、集計は data/LN_learning に保存する。元の osu! と NakuruTool のフォルダには書き込まない。

```powershell
python tools/test_ln_analyze.py
python tools/ln_analyze.py collection
python tools/ln_analyze.py map (Get-ChildItem songs/*.osu).FullName
```

再出力には songs/Nautical Star.mp3 が必要。次の操作は同名の .osu、.osz と評価 JSON を更新する。エディタで直接編集した場合は上書き前に別名で保存する。

```powershell
python charts/nautical.py
python charts/check_nautical.py
```

スコアの小節番号は0始まり。phrase は1小節を4つの拍で指定し、voice で歌の入りや伸びを優先する。各拍の数字は左から1〜7列、スラッシュは32分への分割。配置を修正したら再出力し、全列の重なりと段位を再検査する。
