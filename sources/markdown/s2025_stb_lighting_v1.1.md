# HypeHypeにおけるStochastic Tile-Based Lighting

<!-- KNOWLEDGE_ENHANCED_V1 -->
<!--
tags: Lighting, MobileGPU, TileBasedRendering, StochasticSampling, SRS, HypeHype
level: production / algorithm
engine: HypeHype
source_format: PPTX
language: ja (technical identifiers preserved in English)
-->

> **Knowledge Note**: 原資料の技術内容を保持した日本語版です。API名、Shader/関数/変数名、アルゴリズム名、GPU用語は検索性を優先して英語表記を残しています。

## この資料で分かること
- per-pixelではなくper-tileでlight sampleを共有するStochastic Tile-Based Lighting
- Big-Tile / Small-Tileの2段階SRSとPDF設計
- mobile tile-based GPUでbandwidthとwave divergenceを抑える方法

## 実装・設計へ持ち帰るポイント
- mobileではALU削減よりDRAM traffic削減が効く場面が多い
- light/shadow evaluationを分離してwave divergenceとVGPR pressureを下げる
- 固定sample countにするとscene light countに依存しにくいperformance budgetを作れる

## 読むときの注意点
- stochastic samplingはnoise/biasが付き物で、TAA/denoiser設計まで含めて完成
- PDFが粗いと暗化やfirefly対策のweight capでbiasが出る
- pixel shader有利かcompute有利かはGPU architectureごとに測る

## 検索キーワード

`Lighting`, `MobileGPU`, `TileBasedRendering`, `StochasticSampling`, `SRS`, `HypeHype`

---

> **図版方針**: GitHubでの可読性を優先し、主要図は原資料の技術内容・数値を保持した日本語SVGとして再構成しています。元の抽出／再構成WebPは比較・出典確認用に残しています。

> **図版補足**: 元PPTXがGoogle Driveのraw-download上限（100 MB）を超えるため、本文・speaker notes・数値を保持して抽出した情報から、重要構造を図として再構成しています。図中の技術内容は原資料に基づきます。


- **原資料**: `s2025_stb_lighting_v1.1.pptx`
- **講演者**: Jarkko Lempiäinen / Principal Graphics Engineer, HypeHype
- **対象**: $99級low-end mobile〜high-end PCまで動くUGC platform
- **変換方針**: 説明を日本語化。`SRS`、`A-Chao WRS`、`PDF`、`BRDF`、`TAA`、shader/API識別子は英語を維持。

## 1. 背景

HypeHypeはcasual creator向けUGC platformで、userがperformance tuningを理解しなくても、大量dynamic lightを置いたsceneがbudget Android端末で破綻せず動く必要がある。

Low-end mobileの例:

- peak bandwidth: 約15 GB/s
- ALU: 約250 GFLOP/s
- passive cooling
- bandwidthがheat/throttlingへ直結
- Mobile GPUはTile-Based Rendering + framebuffer compressionが重要
- Pixel Shader中心にし、render passを減らす
- fp16を前提にALU/VGPRを最適化

1 byteのDRAM transferはsimple ALU operationより桁違いにenergy costが高い、というmobile特性をarchitectureの前提にする。

## 2. 既存方式の課題

### Tiled Deferred

長所:

- coherent memory access
- wave内でlighting pathを揃えやすい

短所:

- costがtile内light countに線形
- silhouette付近でlight countが膨らむ
- UGCではlight clumpingを制御できない
- tile culling自体が高価
- hard capするとflickering artifact

### ReSTIR

長所:

- scene light countに対してfixed cost化しやすい

Mobileでの問題:

- per-pixel random light accessがcache-unfriendly
- history/spatial resamplingもbandwidth-heavy
- pixelごとにlight type/dataが変わりwave divergence

そこで**sampling unitをpixelではなくtileへ移す**。

![Stochastic Tile-Based Lighting algorithm overview](./images/stb__overview_reconstructed_ja.svg)

*図: Stochastic Tile-Based Lighting algorithm overview — **原資料の技術内容を基に日本語で再構成***

## 3. Algorithm Overview

Pipeline:

1. CPU: camera FoV light culling
2. **Big-Tile Sampling**
3. **Small-Tile Resampling**
4. **Deferred Shadow Pass**
5. **Lighting Evaluation**
6. TAAベースdenoising

2段階samplingには**Stratified Reservoir Sampling（SRS）**を使う。

狙い:

- scene complexityに依存しない固定sample数
- tile内pixelでlight samplesを共有
- bandwidth削減
- data/code divergence削減
- Pixel Shaderだけでも実装可能

## 4. Big-Tile Sampling

### Layout

- Big Tile: **128×128 px**
- Reservoir: **16 unique light samples / tile**
- 32 bit / sample
- 1080pではreservoir storage RTは約60×36 px程度

### Big-Tile PDF

Hierarchical MinMax DepthのLOD6からtile depth boundsを取得し、near/farの間にcentral line segmentを作る。

各lightについてline segment上のnearest pointでomni-light scalar illuminanceを評価し、rough importanceとする。

特徴:

- cheap
- all light type共通
- PDFをpositiveに保ちsampling biasを避ける
- depth distributionを一様と仮定するため、精度には改善余地あり

## 5. Big-Tile SRS

16 reservoir slotsに対応してlight listを16 streamへ分割し、各streamで1-sample `A-Chao Weighted Reservoir Sampling`を実行。

- without replacement
- duplicate light無し
- slot indexと初期light indexを対応
- iterationごとに`%16` random offsetでstream mappingをshuffle
- PRNG seedはbig-tile index

結果として各Big Tileは16個のunique importance-sampled lightを持つ。

Uniform samplingよりnoiseを大きく低減できる。

![Big-Tile / Small-Tile sampling hierarchy](./images/stb__tile_sampling_reconstructed_ja.svg)

*図: Big-Tile / Small-Tile sampling hierarchy — **原資料の技術内容を基に日本語で再構成***

## 6. Small-Tile Resampling

Big Tileの16 candidatesからSmall Tileごとに**1〜4 light**を再sampleする。

- Small Tileは256 pixels相当
- resampling costはscene light countから独立
- SRSでduplicate無し

### Regular 16×16 gridの問題

固定tile gridではsample correlationによりsquare artifactが出る。

### Interleaved Layout

4 neighbor tileを32×32 px footprintへinterleave。

- 1 tileあたり64個の2×2 quad samples
- Gaussian-Poisson distribution
- same-tile sampleが隣接しすぎないよう配置

さらにBig Tile選択をpoint sampleせず、Small Tile centerへrandom offsetを入れて**stochastic bilinear filtering**し、Big Tile境界artifactも減らす。

## 7. Small-Tile PDF

Big Tileより高品質なimportance estimateを使う。

64 quad sample中からrandomに4点を選び、

- shadowed illuminance
- BRDF
- material parameter

からreflected luminanceを近似。

### BRDF Approximation

Final lightingはLambert + GGXだがPDF側はcost削減のため:

- Lambertのみ → specular noiseが多い
- **Lambert + Blinn-Phong** → 良いcost/quality compromise

material parameterはluminous-efficiency weightedで先に平均し、ALU/VGPRを削減。

### Bias

4点すべてがshadowになったがtile内の別pixelはlit、というcaseではPDF=0になりbiasが生じる。

対策としてshadowed cosineへsmall positive offsetを足し、TAA後のdarkeningを緩和する。

## 8. Small-Tile SRS Storage

16 Big-Tile candidatesをN streamへ分割してN lightsをresample。

- N=1〜4
- Nを増やしてもresampling loopの総candidate数は固定
- 1〜4 channel RT
- 32 bits/channel
- 1080p: 約120×68 px
- memory: 約32 KB〜128 KB

## 9. Deferred Shadow Pass

Shadowをfinal lighting shaderから分離する。

### 理由

- light typeごとのshadow codeをlightingから除外
- wave divergence削減
- VGPR pressure低減
- different shadow techniqueを差し替え可能

### Resolution

- **1 shadow evaluation / 2×2 pixel quad**
- full-resの1/4回数
- 64 quad samplesを8×8 blockとして保存
- shadow term: 8 bit
- banding対策に1 bit temporal noise
- 1080p: 約0.5〜2 MB

Silhouetteではshared shadow termによるbiasが出るが、random tile sampling + TAAで大部分を隠せる。必要ならfull-resへfallback可能。

## 10. Shadow Map Atlas

- persistent dynamic **16 bpp atlas**
- Spot: standard projected shadow map
- Omni: octahedral shadow map
- pow-of-two square map
- camera distanceに応じてresolution変更

更新時:

1. temp depth bufferへrender
2. atlasへcopy
3. depth linearize + bias
4. 2 px border追加
5. Omniではcubemap faces → octahedral変換

### Static / Dynamic

- Static: light transform / resolution変更時のみ。static geometryだけ。
- Dynamic: static + dynamic geometry、継続更新。

Priority queueで複数frameへload balancingしspikeを防ぐ。

### Filtering

- 4-tap hardware PCF
- stochastic PCF
- 1 gather / shadow evaluation
- IES profile + spot angular falloffもここで適用

将来候補: PCSS、screen-space detail shadow、RT shadow。

## 11. Lighting Evaluation

Pixel Shader版では16×16 8bpp inverse LUTでscreen-space quad coordinateからinterleaved Small Tile/sample indexへ逆mappingする。

その後:

1. light sample取得
2. shadow term取得
3. Lambert + GGX評価
4. sample weight × shadowでweight
5. lighting bufferへaccumulate

1〜4 light固定なのでfinal pass costはscene light complexityに依存しない。

Compute版ならLUT不要でtile pixelsをwaveへcoherentに詰められ、さらにpass mergeも可能。

## 12. TAA Denoising

Separate denoiserを追加するとbandwidthが増えるため、TAAをdenoiserとして使う方針。

問題はstandard 3×3 history color clamp。

Stochastic light sampleではframeごとに重要lightがneighbor内に存在しないことがあり、clamp rangeが不安定になってflashing splotchが発生する。

Noise-compatible ghosting suppressionは継続R&D。

## 13. Sample Countと品質

- 1 sppでもTAA後は実用品質
- 4 sppはfine specular detailが改善
- Big-Tile reservoirを増やすとnoise/detail改善
- reservoirを減らしすぎるとweight cap由来のdarkening biasが増える

![Stochastic Tile-Based Lighting performance findings](./images/stb__performance_reconstructed_ja.svg)

*図: Stochastic Tile-Based Lighting performance findings — **原資料の技術内容を基に日本語で再構成***

## 14. Performance Findings

弱いAdreno 610、high-end Adreno 830、RTX 4070 laptop等で評価。

### Sun-only比較

1 spp Stochastic Lightingでlocal lightsを追加しても、direct-lighting cost増分は:

- Adreno 610: 約**+0.66 ms**
- Adreno 830 / RTX 4070: 約**+0.35 ms**前後

別の50-local-lights sceneでは:

- budget phone: 1 sppで約**+1.5 ms**
- high-end phone/laptop: 約**+0.5 ms**

500 lights testでもBig-Tile Samplingは各platform約**0.02 ms**程度だった。

4 sppはbudget phoneでは重いが、high-end mobile/PCではより現実的。

## 15. Future Work

- Compute Shader版 + pass merging
- Small-Tile Resampling + Shadow + Lightingを1 pass化
- TAA denoising改善
- Big-Tile PDFで実depth distributionを考慮
- Spotlight cone vs tile frustum rejection
- Small-Tile PDFを4 sampleからよりconservativeな1 sampleへ
- Low-res GBufferを使ったBRDF bound
- Tone Mapping込みPDF
- Reservoir size / tile size / pattern tuning
- Semi-transparent surface対応
- Volumetric lightingへ拡張

## 16. 主要ポイント

- MobileではALUより**bandwidthとthermal**が設計の主制約になりやすい。
- ReSTIRのper-pixel reservoirをそのまま持ち込まず、tile単位へ粗粒度化することでmobile向けに適応した。
- 2-stage SRSにより「全lightを正確にcull」せず、low-cost粗選別 → high-quality再選別を行う。
- Shadowをlightingから分離するとresolutionを下げやすく、shader divergenceも減らせる。
- 固定1〜4 samples/tileのため、UGCでlight数が暴れてもlighting costをboundedにできる。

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
