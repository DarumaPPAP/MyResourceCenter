<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
tags: Lighting, MobileGPU, TileBasedRendering, StochasticSampling, SRS, HypeHype
level: production / algorithm
engine: HypeHype
source_format: PPTX
source_scope: full
coverage_status: complete
knowledge_pipeline: progressive-rebuild-v2
language: ja
-->

# Stochastic Tile-Based Lighting — UGCのLight数をMobile Budgetへ収める

## この資料で分かること

- $99級PhoneからPCまで動くUGC Platformで、Creatorが予測不能な数のLightを置ける問題。
- Tiled Deferredの「Tile内Lightを全部評価」がLight数に比例し、ReSTIRもMobileではCache/Bandwidth/Divergenceが重い理由。
- Big TileでLight PDFを作り、Small Tileで少数LightをStochasticに選ぶ2段階構造。
- 128×128 Big Tile、16 unique samples、32-bit compact storage等のSource実装例。
- Mobile GPUのTile Rendering / fp16 / Pixel Shader preferenceへAlgorithmを合わせる考え方。

## Constraint — Content Complexityを制御できない

HypeHypeはUser Generated Contentのため、Engine側が「Lightは最大N個」とScene authoringを厳密管理しにくい。低価格PhoneはMemory bandwidth約15GB/s、Compute約250GFLOP/s級の例があり、Passive coolingも含めDesktop式の大量Buffer/Computeを前提にできない。

![STB overview](./images/stb__overview_reconstructed_ja.svg)

*原資料の技術内容を基に日本語で再構成。*

## Why not Tiled Deferred / ReSTIR

Tiled DeferredはTileに重なるLightをCullingしても、Shading costはLocal Light countへほぼLinear。CreatorがLightをClumpするとWorst-caseがそのまま出る。

ReSTIR系Per-pixel reservoirはSample数を抑えられるが、MobileではPer-pixel cache、Storage traffic、Neighbor reuse、Control divergence等が大きい。

必要なのは**Light countとShading costを直接比例させない**こと。

## Big Tile — Light Distributionを低解像度で作る

128×128 pixel級Big TileごとにMin/Max depth等からLight importance PDFを作る。Omni LightではLine segment上のScalar Illuminance等を近似し、Tile全Pixelを毎Light評価せず代表分布へ畳む。

Source例では16 unique light samplesをCompactな32-bit形式へ格納し、1080pで60×36程度のBig Tile storageになる。

## Small Tile — 少数SampleだけShadingする

![Tile sampling](./images/stb__tile_sampling_reconstructed_ja.svg)

*原資料の技術内容を基に日本語で再構成。*

Small Tileは約256 pixels。Big Tile PDFから1〜4 lights程度をSampleし、2×2 Quadを意識したInterleaving / Gaussian-Poisson patternでSpatialに散らす。

Big Tile sampleもStochastic bilinearにし、Tile境界をHard switchしない。**Distributionを粗いGridで共有し、実際のLight evaluationは少数Sampleへ限定**する。

## Mobile向けの実装選択

Tile-based GPUではPixel ShaderがComputeより有利なCase、fp16 throughput、On-chip tile memory等を活用する。AlgorithmをDesktop GPUの理想形へ合わせるのでなく、Target GPUのExecution/Memory modelへ合わせる。

![STB performance](./images/stb__performance_reconstructed_ja.svg)

*原資料の技術内容を基に日本語で再構成。*

## Failure / Trade-off

- Light samplingなのでNoise/Varianceを持つ。
- Big Tile PDFがActual pixel importanceを近似しすぎるとBias/Varianceが増える。
- Light distributionが急変する境界ではSampling continuityが必要。
- Sample数を増やすほどQualityは上がるがLight-count independentというBenefitが薄れる。

## 情報境界

- Google Drive原本PPTXのSlide text / Speaker Notesを直接再取得して再構成した。
- Hardware性能値/Tile sizeはSourceのDesign conditionで、全Mobile GPUへの固定推奨ではない。
- 既存3図はOverview / Sampling Structure / PerformanceというCritical Clusterとして継続採用した。
