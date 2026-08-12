<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
tags: MachineLearning, NeuralLighting, LightGrid, PrecomputedLighting, Inference
level: research-to-production
engine: Production rendering
source_format: PPTX
source_scope: partial
coverage_status: partial
knowledge_pipeline: progressive-rebuild-v2
language: ja
-->

# Neural Light Grid — MLをProduction Lightingへ成立させるまで

## この資料で分かること

- 「RadianceをNNで直接生成する」発想がQualityだけでは成立せず、Bake time / Runtime inference / Memoryを同時に満たす必要があること。
- VoxelごとのMLPとLatent-space decoderが失敗した具体理由。
- 最終的にMLの役割を**Lightingそのものの生成からProbe Weighting Functionの近似へ縮小**したDecision。
- Visibility-awareなIrradiance Volume weighting、Probe lighting sampling、Production bakeへ落とす考え方。
- 失敗実験を捨てず、次のArchitectureを選ぶEvidenceとして残す価値。

## 最初のGoal — Precomputed LightingをMLで近代化する

Call of Duty系Productionでは60Hzと幅広いHardwareを前提に、Runtime GIへ全面移行せずPrecomputed Lightingの安さを活かす必要がある。一方で高密度Lighting DataはMemoryとBake timeが増える。

そこで最初は、MLでRadiance fieldをCompactに表現し、RuntimeへDecodeする方向を試した。

## Failure 1 — VoxelごとのMLP

約4×4×4m VoxelごとにMLPを持ち、Position + DirectionからRadianceを出す。品質は良かったがPer-pixel evaluationはPS4級で重すぎるため、Network出力をVirtualized VolumeへDecodeし、Pixel ShaderはTexture + SH evaluationへ寄せた。

128 bricks/frame生成でPS4約1ms程度までRuntimeは成立した一方、Production Bakeが破綻した。小規模Testでも高解像度Lighting bake 1〜2時間、約500 voxel × 約2分/networkで約16時間Training。通常Bake約20秒級のSceneに対し桁が違い、採用できない。

## Failure 2 — Latent Spaceへ圧縮する

VoxelごとのNetworkを止め、Radiance distributionをLatent vectorへEncodeしShared decoderで復元する案も試した。Encoderは期待通りでも、Decoderを小さくするとQuality不足、大きくするとCostが破綻する。

Source-derived prior extractionでは6 layer × width512でも4×4×4 brick decode約3ms/PS4、128 brick/frameなら300ms超。幅768〜1024でも1 brick約10ms級でなおQuality不足と記録されている。

![Failed approaches to pivot](./images/neural_lightgrid__pivot_reconstructed_ja.svg)

*以前の原本抽出内容を基に日本語で再構成。*

## Pivot — MLにやらせる仕事を小さくする

既存LightingのうちLight GridはDynamic Object / Volumetric向けで、Lookup数は数万/frame、SignalのSpatial Frequencyも比較的低い。そこで「高周波Radianceを生成する」のではなく、**Irradiance VolumeのProbe Blending WeightだけをGeometry-awareにする**方向へPivotした。

通常のTrilinear interpolationはGeometryを無視するためWall越しLight leakingが起こる。これをProbe radianceとSpatial weighting functionを選び、Domain全体のReconstruction errorを最小化する問題として扱う。

## Weighting Function — VisibilityをDiffusionする

Probe周辺へ8192 random support pointsを置き、各Pointは近傍32 pointへのVisibilityを持つ。Probe centerから見えるPointへ初期Weightを与え、未寄与PointはVisible neighborからGatherし、Gaussian falloffで数回Diffusionする。

![Visibility-aware weighting](./images/neural_lightgrid__weighting_reconstructed_ja.svg)

*以前の原本抽出内容を基に日本語で再構成。*

Free spaceではSmooth、Wallで止まり、小Obstacleはある程度回り込み、大Obstacleには遮られるWeightingを作る。Visibility計算はBVHで階層化し、約200k probes規模でも1分未満級まで短縮したと既存Source-derived extractionに残る。

## Probe Lighting — 全Support Pointを高品質Bakeしない

8192 support point全てを高品質でBakeするのではなく、代表256 point程度を選びLightingを計算し、Visibility relationを使って周辺へPropagateする。ここでも「ML/高品質計算を全部へ使う」のではなく、**高価な評価を代表Sampleへ集中し、Structureで広げる**。

## Performance / Productionの読み方

![Neural Light Grid performance](./images/neural_lightgrid__performance_reconstructed_ja.svg)

*以前の原本抽出内容を基に日本語で再構成。*

この講演の価値は「Neural NetworkでLightingが速くなる」ことより、MLの適用範囲をProduction Budgetに合わせて削り込み、**失敗案→Budget constraint→Signal特性→最小の学習対象**というDecisionを残した点にある。

## 情報境界

- 今回のMigrationではGoogle Drive原本PPTXの直接Fetchがtimeoutし、Rawも再取得できていない。
- 本文は、以前MyResourceCenter登録時に原本Speaker Notes/Slideから抽出済みのSource-derived NoteとSource-backed Figureを再構成したもの。
- したがって`source_scope: partial` / `coverage_status: partial`とし、今ターンで原本全Slideを再読したとは扱わない。
- 数値は既存Source-derived extractionに存在する範囲だけを残し、外部一般知識で補完していない。
