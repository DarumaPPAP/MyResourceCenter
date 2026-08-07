# Shipping Dynamic GI — Frostbite GIBS（Global Illumination Based on Surfels）

<!-- KNOWLEDGE_ENHANCED_V1 -->
<!--
tags: GI, Surfels, GIBS, Frostbite, DynamicGI, Production
level: production / implementation
engine: Frostbite
source_format: PDF
language: ja (technical identifiers preserved in English)
-->

> **Knowledge Note**: 原資料の技術内容を保持した日本語版です。API名、Shader/関数/変数名、アルゴリズム名、GPU用語は検索性を優先して英語表記を残しています。

## この資料で分かること
- Frostbite GIBSのsurfelベースdynamic GI構成
- 研究段階のGIを複数タイトルへshipするまでのproduction要件
- update budget、cache、visibility、denoiseを分離して設計する考え方

## 実装・設計へ持ち帰るポイント
- GIは1アルゴリズムではなく、sample生成・cache・reprojection・filteringのsystemとして設計する
- dynamic GIではworst-case lighting changeとcamera cutを基準に安定性を確認する
- titleごとの差異を吸収できるparameterizationとdebug visualizationを用意する

## 読むときの注意点
- temporal reuse依存が強い場合、camera cut/disocclusion/高速light changeで品質が落ちる
- surfel densityと更新頻度はmemory・noise・latencyのtrade-off

## 検索キーワード

`GI`, `Surfels`, `GIBS`, `Frostbite`, `DynamicGI`, `Production`

---

> **図版方針**: GitHubでの可読性を優先し、主要図は原資料の技術内容・数値を保持した日本語SVGとして再構成しています。元の抽出／再構成WebPは比較・出典確認用に残しています。


- **原資料**: `Apers_Advances-s2024_Shipping-Dynamic-GI.pdf`
- **イベント**: SIGGRAPH 2024 Advances in Real-Time Rendering in Games
- **発表**: Diede Apers / Frostbite
- **言語**: 日本語訳。GIBS、Surfel、Probe、BLAS/TLAS、DXR 等は英語表記を維持。

## 概要

Frostbite の **GIBS (Global Illumination Based on Surfels)** を研究段階から実ゲームへ shipping するまでに行った改善と最適化を解説する。

Frostbite には用途別に複数の GI system がある。

- **Flux**: high quality / fully precomputed diffuse GI
- **Enlighten**: partially dynamic
- **GiGrid**: irradiance volume / probe streaming
- **GIBS**: fully dynamic input を前提とする Surfel + Probe + Ray Tracing GI

GIBS は Mesh移動、Material変更、Light追加を runtime で処理でき、初期状態では authoring 不要。

## 採用例

### College Football 25

- Current-gen console 専用
- 130以上の stadium
- 各 stadium に異なる time-of-day
- indirect diffuse lighting を GIBS に依存

### Skate

- Mobile ～ Console / PC まで広い device range を想定
- low-end: Enlighten + GiGrid
- high-end: GIBS
- UGC に対して lighting consistency を保ちやすい

![GIBS system overview（page 7）](./images/gibs__007_ja.svg)

*図: GIBS system overview（page 7） — **原資料の技術内容を基に日本語で再構成***

## GIBS の基本フロー

毎frame:

1. GBuffer から Surfel を spawn
2. Ray Tracing 用 TLAS を build
3. Persistent Surfel と new Surfel の irradiance を RT で更新
4. Probe も RT で更新
5. Surfel / Probe lighting から indirect light buffer を生成
6. Deferred Tiled Lighting へ入力

Deferred pipeline を通らない transparent 等は Probe clipmap を sample する。

Surfel の目的は **ray tracing rate と shading rate を decouple** すること。Probe は arbitrary location から irradiance を取得する fallback / cache として機能する。

## Probe System の刷新

以前の SH coefficient hardware trilinear interpolation から、DDGI に近い **octahedral representation + software interpolation** へ変更。

### Memory budget

- 最大 target: 約 **100K probes**
- Probe storage budget: **100 MB**
- 1 probe あたり約 **1 KB**
- Variance depth: **14×14**（2×2 border込み）
- Irradiance: **6×6**、実質4×4 = 16 directions
- 残り約96 bytes: filtering / misc data

### Ray budget

Probe 全体に使える ray budget は約 **100K rays**。1 probe/frame なら1 rayしか使えないが、octahedral irradiance の inline convolution には最低16 rays 程度必要。

そのため frame ごとに約 **6K probes** だけ更新する。

Priority:

- camera/player 移動で location が更新された probe → 高priority
- 近傍 geometry が無い probe → 低priority

Lighting change の response latency は Surfel と同じ **Multi-Scale Mean Estimator** を用いて hysteresis を調整する。

## Surfel 改善

### Normal basis の不整合

Depth と shading normal の variation が大きい vegetation 等では、coverage heuristic が過剰に Surfel を spawn し、acceleration grid density が上がっていた。

Depth から geometric normal を復元する方法は不安定だったため、GBuffer laydown 時に **vertex interpolated normal** を出力するよう変更。

結果:

- Surfel spawn 数を削減
- coverage は維持
- high-density acceleration-grid entry を削減

### Ray origin offset

Surfel origin から ray を発射するとき self intersection 防止 bias が必要。ただし depth buffer は world-space に対して nonlinear なので、reconstruction error は Surfel ごとに異なる。

対策として **position reconstruction error bound を Surfel 単位で保持**し、必要以上に大きな offset を使わない。これにより ceiling 等をrayが突き抜ける light leak を抑制。

### Coverage fallback

Camera 移動直後など new surface に Surfel がまだ十分 spawn されていない場合、従来の grid-cell average fallback では空cellを埋められなかった。

現在は **Probe を初期 irradiance estimate として利用**。Probe はほぼ全空間をcoverageするため追加storage/GPU cycle無しで fallback できる。

## Compute 最適化

GIBS は GPU-driven で、1 frame に **50+ Compute Shader dispatch**、そのうち ray intersection を発行するのは約6 dispatch。

RDNA での重要な最適化:

- Surfel iteration loop の **scalarization**
- Structured data load を可能な限り scalar memory path へ
- Persistent Surfel と newly spawned Surfel を acceleration structure へ binning
- Screen tile を classify し、Surfel lighting / Probe lighting の必要な path だけ実行

![Ray Tracing / Acceleration Structure quality strategy（page 29）](./images/gibs__029_ja.svg)

*図: Ray Tracing / Acceleration Structure quality strategy（page 29） — **原資料の技術内容を基に日本語で再構成***

## Ray Tracing Acceleration Structure の最適化

Debug visualization を追加し、ray traversal cost を pixel / triangle / mesh 単位で可視化。

Offline mesh pipeline で:

- large geometry を split
- small geometry を merge
- local axis への alignment が良くなるよう mesh rotation
- static geometry の BLAS precompute
- selective **rebraiding**

効果:

- Offline BLAS: ray traversal 約 **15% 改善**
- Selective rebraiding: さらに約 **5% 改善**

Irradiance estimate 用 RT scene は大胆に簡略化する。

- Opaque / non-alpha-tested geometry のみ
- Vegetation 等を省く場合あり
- full material graph を評価せず simplified diffuse albedo
- mesh-material subset ごとにほぼ1色の albedo へ簡略化

## Inline Ray Tracing / Async

RT call を compute に移し、DXR 1.1 のような **inline tracing** を利用。

- Indirect arguments で workload compact
- Async queue が使える場面では geometry stage と overlap
- BLAS/TLAS build を GBuffer laydown と overlap

## Primary Ray の上限化

従来 primary ray は最大1000m。長い ray は traversal 回数が予測できず、wave 内で1 laneだけ長時間動くなど utilization を悪化させる。

そこで例として **20m** に短縮し、iteration に上限を設ける。

Missした場合は最寄り Probe の irradiance を direction に沿って sample して fallback。

これは bias を導入するが:

- traversal 上限を作れる
- convergence が改善するケースがある
- long-running wave のばらつきを抑えられる

という利点が大きい。

## Secondary / Shadow Ray の削減

Primary hit 後、direct light candidate を reservoir sampling で選択。

選択Lightが Shadow Map を持つ場合は shadow ray を発射せず **Shadow Map sample** で代替する。Ray数そのものを減らすことで高速化。

![Skate におけるGIBS performance overview（page 53）](./images/gibs__053_ja.svg)

*図: Skate におけるGIBS performance overview（page 53） — **原資料の技術内容を基に日本語で再構成***

## Skate での Performance

条件:

- Xbox Series X
- 1440p、upscalingなし
- 60 FPS target
- 最大 200K rays/frame
- 約100K active Surfels
- Probe: 3 clipmaps / 約25K probes

Baseline の概算:

| 処理 | GPU time |
|---|---:|
| Misc compute | ~0.5 ms |
| Surfel apply（quarter rate + upscale） | ~0.5 ms |
| Probe update（RT込み） | ~0.7 ms |
| Surfel spawn + RT | ~1.64 ms |
| **合計** | **~3.2 ms avg / peak ~4 ms** |

2021 時点では平均約6msだったため大幅改善。

追加最適化:

- Offline BLAS + selective rebraiding: **-0.35 ms**
- Ray limiting + Shadow Map sampling: さらに **-0.33 ms**

最終的に:

- **~2.5 ms average**
- run 全体で **3 ms 未満**
- Probe tracing: 約 **34%削減**
- Surfel tracing: 約 **60%削減**

## College Football 25 の60Hz戦略

CFB25 は instance overlap が多く、low-detail RT mesh へ落としにくいため ray cost が高い。

- 30Hz mode: GIBS fully active / dynamic
- 60Hz gameplay: budget 約 **2ms**

Stadium geometry と lighting は level load 時に確定するため、30Hz preload 中に多くの Surfel/Ray budget を使って収束させ、60Hz gameplay では **irradiance update を freeze**。

Gameplay 中は Surfel / Probe lighting の apply のみ行い 2ms budget を満たす。

## 試したが採用しなかったもの

### Ray binning

2021年には有効だったが、ray数減少・traversal最適化後は効果が薄くなった。ただし ray property による **compaction** は hardware utilization のため依然重要。

### 1 ray/probe + backbuffer atlas

中間 radiance を別 atlas に accumulate して後から convolve する方式を試したが、depth atlas の double buffering と copy overhead のため不採用。Inline convolution に戻した。

### ReSTIRでのSurfel Apply

Texelごとに固定数の Surfel だけ stochastic evaluation する方法を試したが、最終的には **half-res / quarter-rate のnaive apply + cheap spatial upscale** の方が高速だった。

## 最終Budget

- Surfel + Probe system: **100 MB 未満**
- 通常 target: **100K rays/frame** クラス
- XBSS では RT resources を含む GIBS 全体を **500 MB 以内**

## Knowledge Library 向け要点

- Fully dynamic GI でも「全部を高精度RT」はしていない。**Surfel・Probe・Shadow Map・簡略RT sceneを相互fallbackにする**のが核心。
- Ray を20m程度へ短くして Probe cache へ逃がす設計は、biasを許容して throughput / convergence を得る好例。
- RT acceleration structure は shader側だけでなく **offline mesh split/merge/rotation/rebraiding** が効く。
- Compute loop の scalarization と RDNA scalar memory path は構造体大量readで重要。
- Dynamic GI を60Hzへ持っていくには、ゲーム固有制約を利用した「update freeze」も有効。
- ReSTIR 等の新しい手法が常に勝つわけではなく、quarter-rate naive path が勝つケースもある。

---

## Knowledge Notes — 検証チェック

- [ ] 原資料の数値を採用する前に、対象GPU / 解像度 / quality preset / frame conditionを確認したか
- [ ] 自分のengineへ移植する際、API・rendering architecture・memory modelの差を洗い出したか
- [ ] 平均ケースだけでなくworst case、camera cut、dynamic object増加、overdraw増加などを計測したか
- [ ] GPU timeだけでなくVRAM、bandwidth、CPU setup、shader occupancy / register pressureも確認したか
- [ ] 画質改善とperformance改善を同時に変更せず、A/B比較できる状態にしたか

### Knowledge化するときに残すべき情報

- **採用理由**: なぜ他方式ではなくこの方式を選んだか
- **捨てた案**: 何が遅かった／壊れた／運用しづらかったか
- **性能値**: GPU・resolution・quality・scene条件をセットで記録
- **制約**: 対応surface、platform、temporal dependency、memory上限
- **再現方法**: debug view、capture point、test scene、比較基準
