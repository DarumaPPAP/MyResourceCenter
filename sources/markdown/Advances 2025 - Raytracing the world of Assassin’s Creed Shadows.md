# Ray Tracing the World of Assassin’s Creed Shadows

<!-- KNOWLEDGE_ENHANCED_V1 -->
<!--
tags: RayTracing, RTGI, GPUDriven, SceneDescription, PlatformScalability, Ubisoft
level: production / implementation
engine: Anvil / Assassin’s Creed Shadows
source_format: PDF
language: ja (technical identifiers preserved in English)
-->

> **Knowledge Note**: 原資料の技術内容を保持した日本語版です。API名、Shader/関数/変数名、アルゴリズム名、GPU用語は検索性を優先して英語表記を残しています。

## この資料で分かること
- 大規模オープンワールドでRay Tracing sceneを維持するためのデータ構造と更新戦略
- 複数プラットフォームでRT品質とコストをスケールさせる考え方
- RTGIを既存のraster pipelineへ統合する際の実務上の制約

## 実装・設計へ持ち帰るポイント
- BLAS/TLAS更新回数だけでなく、scene descriptionの生成・streaming・memory trafficまで一体で評価する
- RT機能は「常時最高品質」ではなく、platform tierごとにray budget・resolution・fallbackを設計する
- dynamic object比率が高い場面をworst caseとしてProfiler/PIX/RenderDoc等で検証する

## 読むときの注意点
- RT hardware性能だけで結論を出さず、CPU scene updateとVRAM使用量も同時に測る
- 資料中の固有実装はAnvil前提。Unity/URPへ移植する場合はAcceleration Structure API差分を吸収する必要がある

## 検索キーワード

`RayTracing`, `RTGI`, `GPUDriven`, `SceneDescription`, `PlatformScalability`, `Ubisoft`

---

> **図版方針**: GitHubでの可読性を優先し、主要図は原資料の技術内容・数値を保持した日本語SVGとして再構成しています。元の抽出／再構成WebPは比較・出典確認用に残しています。


- **原資料**: `Advances 2025 - Raytracing the world of Assassin's Creed Shadows.pdf`
- **イベント**: SIGGRAPH 2025 Advances in Real-Time Rendering in Games
- **Ubisoft Montréal / Anvil Rendering**
- **言語**: 日本語訳。`materialID`、TLAS、BVH、SH、Probe 等の識別子は英語を維持。

## 背景と目的

`Assassin's Creed Shadows` は大規模open worldに加え、dynamic time-of-day、14種類のweather state、4 seasonsを持つ。Lighting variationをoffline bakeだけで網羅すると、world scaleと状態数の積でデータ量・bake timeが破綻する。

Uniform probe distributionを単純外挿した例では、256 km²・44 baked key framesで約624日、約1.9 TB相当になる。実際のShadowsでは sparse / adaptive な構成により、0.5–2m probe spacing、33 key frames、約5日、約10 GBに抑えている。

最上位quality pathでは diffuse / specular の双方を ray-traced GIへ移行した。

## Platform scalability

同一ゲーム内でもplatformに応じてGIを切り替える。

- Xbox Series S: baked diffuse + SSR / cubemap 系
- Series X / PS5 Performance: mixed path
- Series X / PS5 Quality: Ray Traced Diffuse / Specular
- PS5 Pro:さらに高品質RT path

## RTGIの大枠

1. RasterizationでGBuffer + direct lighting
2. PixelごとにBRDFに応じたrandom directionを選択
3. Diffuse lobe / Specular lobeを別passで処理
4. まずScreen-Space Ray Marching
5. Screen hitが無ければworld-space BVHをtrace
6. Secondary hitでdirect lightingを評価
7. Probe volumeからsecondary-hit indirect diffuseを取得
8. Temporal / Spatial denoise
9. Upscaleしてfinal indirect lightingへ

Screen-spaceを先に使う理由は、consoleで高速な場合があることに加え、RT sceneが高速化のためcoarseで、rasterized sceneに存在するobjectがBVHに無い場合を補えるため。

![Coarse Ray Tracing Scene Description（page 28）](./images/ac_shadows__028_ja.svg)

*図: Coarse Ray Tracing Scene Description（page 28） — **原資料の技術内容を基に日本語で再構成***

## Ray Tracing Scene Description

「precisionよりspeed」を明確に優先。

### Geometry

- Low LODを積極利用
- Vertex animation / skinningなし
- Moving vegetationなし
- Small vegetation / clutterを強くcull
- Terrainはplayer周辺のみdynamic load
- Triangle単位のdataをpre-bakeし、index→vertex fetchを減らす

代表的なtriangle data:

- Face normal: 32 bit
- UV: 3 × 32 bit（各UVを16+16 bit）

### Materials

Raster側の多様なshaderではなく、RT側は統一material representation。

- PBR constantをprecompute
- Complex tri-planar等はtexture atlasへbake
- Albedo / Alphaはbindless textureを利用
- Terrainはworld-space texture atlas
- Roughness / Metalness / Translucency等はaverage値へ簡略化

```text
instanceDataID = ray.CommittedInstanceID + ray.CommittedGeometryIndex
materialID = instanceData[instanceDataID]
```

Alpha-tested materialではalpha-weighted averageとmesh opacityも作る。Vegetationはseason LUTと、leaves有無を切り替えるalpha channelを保持する。

## BVH更新

毎frame:

- Streamingに合わせinstance add/remove
- Dynamic transform更新
- Terrain patch更新
- Distance + solid angleでinstance culling
- Cullingはtime-slice
- TLASはasync queueでrebuild

## Probe Volume

Camera追従のcascaded 3D uniform grid。

- **5 cascades**
- 各cascade: `16×16×8`
- 合計: 10K強のprobes
- Probe spacing: **2m〜32m**
- 最大coverage: 約512m
- Toroidal addressing

Probe metadata:

- world-space offset
- sun / sky average luminance
- local light average luminance
- lighting scale
- indoor / disabled / half-resolution flags

![Probe data / texture atlas 構成（page 37）](./images/ac_shadows__037_ja.svg)

*図: Probe data / texture atlas 構成（page 37） — **原資料の技術内容を基に日本語で再構成***

## Probe data

Octahedral atlasへ格納。

| Buffer | 概要 |
|---|---|
| GBuffer Material | material属性、64 bit |
| Normals + Sun Shadow | 32 bit、20×20 texels |
| Depth | 16 bit |
| Visibility | avg depth + avg depth²、12×12 |
| Radiance | RGBA16、12×12 |
| Irradiance | RGBA16、7×7 |

Probe volume全体は約 **73 MB**。

GBufferをcacheすることで、rayを再traceせずにlightingだけ更新できる。PlayerがlightをON/OFFするような場面で重要。

## Probe update budget

全probeを毎frame更新せず、通常は **512 / 1024 probes per frame**。

選択優先度:

1. 新規probe: quarter-resolution full update
2. 各cascadeからround-robin: full-resolution full update
3. 残り: lighting + convolutionのみ

概ね各probeはlightingを約3回/秒、full updateを約2秒に1回。

Quarter-resolution updateでtracing costを最大約 **40%削減**。

## GBuffer / Lighting update

Probe rayはtexel centerからcastし、temporal jitterは使わない。Cached GBufferとの整合性を優先する。

Lighting passは hit / miss に分類して別dispatchし、分類cost込みでも約 **20%削減**。

Hit:

- Sun + local lights
- previous-frame irradiance probesからrecursive multi-bounce

Miss:

- Probe radiance cache
- volume外なら8×8のsky approximation

## Convolution

Depthからvariance visibilityを生成し、Radiance→Filtered Radiance / Irradianceへconvolve。

Compute Shaderではinput radianceをLDSへ読み、bilinear filteringで4 samplesを1回にまとめる。これによりconvolutionを約 **4倍高速化**し、小さなquality lossと交換している。

AC Shadowsでは:

- Radiance cache: 10×10
- Irradiance cache: 5×5
- 125 output threads → 128 threadsへ丸める

## Probe relocation

Back-face hitが多い、またはgeometryに近すぎるProbeは、GBuffer depthのmin/maxを使って空間側へ移動。脱出できない場合はdisable。

## Per-Pixel Indirect Diffuse

Diffuse rayは基本 **quarter resolutionで1 ray / pixel**。Full resolutionは4倍costに対してquality gainが小さいため通常使わない。

Screen traceの内訳例:

- 13% skipped
- 38% Screen RT only
- 49% World RT

World rayのself-intersection回避start distanceは例として `t = 0.05m`。

Hitではsimplified direct lighting + 8 nearest irradiance probes、Missではradiance probe / skyへfallback。

## Per-Pixel SH encode

Denoiserへ単純RGBではなくdirectional radianceを渡すためSHへencode。

- Y: order 1
- Co/Cg: order 0
- 6 channels × 8 bit + 16 bit magnitude
- 合計 **64 bit**
- Hit distance: 16 bit（RTAO / reprojection / filter radiusにも利用）

## Denoising / Upscaling

Snowdrop由来のModular Snowdrop Denoiser（NVIDIA NRDに近い構成）を改造。

- Spatial filtering
- Temporal accumulation
- History fix
- Disocclusion filtering
- Temporal stabilization

Quarter-res resultはbilateral upscale。SHをfull-res normalで再評価することで、単純RGB upscaleよりdirectionalityを維持する。

![RTGI shipping performance timings（page 129）](./images/ac_shadows__129_ja.svg)

*図: RTGI shipping performance timings（page 129） — **原資料の技術内容を基に日本語で再構成***

## Knowledge Library 向け要点

- 大規模open worldのdynamic GIでは「RT sceneをrasterと同じにする」のではなく、かなり粗くしてthroughputを優先する。
- Screen-space → BVHというhybrid traceは、速度だけでなくcoarse BVHの欠落geometryを補う役割も持つ。
- Probe GBuffer cacheにより「geometry再trace」と「relighting」を分離する。
- Probe updateをfull / quarter / relight-onlyの3段階に分け、budgetを安定化。
- Quarter-resolution tracing + SH denoise/upscaleでdirectional detailを戻す設計が実用的。
- Material/geometryをRT用に大胆に簡略化することがconsole RTGI成立の重要条件。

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
