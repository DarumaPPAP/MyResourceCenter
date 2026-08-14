# Stochastic Tile-Based Lighting — HypeHypeでLight数を固定Costへ近づけるMobile Lighting設計

<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
source_format: PPTX
source_scope: Drive source-derived full note + original PPTX metadata / text-review provenance
coverage_status: complete
language: ja
source_id: 1rpyyQc8HvaX5lStFa-YefposJjGO4xU0
document_id: DOC-4E3F45D3C46F
-->

## この資料で分かること

- UGC環境でUserが大量のDynamic Lightを置いても、Low-end MobileでLighting costを破綻させないための設計思想。
- Tiled DeferredとReSTIRをそのまま採用せず、**sampling unitをpixelからtileへ粗粒度化**した理由。
- 128×128 Big Tileで16 unique light candidatesを作り、Small Tileで1〜4 lightsへ再sampleする2-stage Stratified Reservoir Sampling（SRS）。
- Small-Tile PDFへShadow / BRDF / Materialを取り込みつつ、評価点を絞ってALU / VGPR / Bandwidthを抑える方法。
- Shadow evaluationをFinal Lightingから分離し、1 evaluation / 2×2 quadへ落とすことでDivergenceとShadow costを制御する構成。
- Stochastic sampleに伴うNoise / BiasをTAAへ統合し、別DenoiserのBandwidthを増やさないProduction判断。
- Adreno 610〜Adreno 830 / RTX 4070 laptopまでのSource例から、Mobile-first AlgorithmをHigh-endへScaleさせる見方。

## 情報境界

本資料の数値はHypeHypeのPrototype / Test scene / Device条件に依存する。`128×128 Big Tile`、`16 candidates`、`1〜4 samples`、Performance値等を一般的な最適値へ昇格しない。また、Original PPTXは100 MBを超えるため、このKnowledge NoteではDrive上に保持されたSource-derived全文Noteと原PPTXの登録情報を突合している。Source外のRendering一般論はFactとして混ぜない。

## 1. Constraint — UGCではLight ComplexityをAuthoringで縛れない

HypeHypeはCasual creator向けUGC platformで、Gameを作るUserがLighting budgetやGPU architectureを理解していることを前提にできない。大量のDynamic Lightが1か所へ集中するSceneも起こり得るため、"ArtistにLight数を守らせる"という運用ではWorst caseを制御できない。

Low-end Mobile例ではPeak bandwidth約`15 GB/s`、ALU約`250 GFLOP/s`、Passive coolingという条件が示される。ここでは単純なALU削減だけでなく、DRAM traffic・Render Pass・VGPR pressure・Wave divergenceをまとめて抑える必要がある。

Mobile GPUのTile-Based Rendering / Framebuffer compressionを活かすため、Pixel Shader中心・少ないPass・fp16活用というExecution modelもAlgorithm選択の前提になる。

## 2. Why not Tiled Deferred / ReSTIR

![Stochastic Tile-Based Lightingの全体像](./images/stb__overview_reconstructed_ja.svg)

*図: Unbounded Light listをBig Tile / Small Tileで固定Sampleへ変換する全体フロー。*

### Tiled Deferred

Tiled DeferredはCoherent memory accessを作りやすく、同じTile内でLighting pathも揃えやすい。一方でCostはTileに入るLight数へほぼ比例し、Light silhouetteやUGCのclumpingでWorst-caseが膨らむ。Hard capを入れればPerformanceはBoundできるが、Visible lightが突然消えるFlickerを作り得る。

### ReSTIR

ReSTIRはScene light countからShading costを切り離す方向として魅力的だが、MobileではPer-pixel random light access、History / Spatial resampling、Pixelごとの異なるLight typeによるDivergenceがBandwidthとCacheに重い。

HypeHypeの判断はReservoir Samplingを捨てることではなく、**ReservoirをPixel単位からTile単位へ上げる**ことだった。

## 3. Big Tile — Light Distributionを安価に作る

Big Tileは`128×128 px`。各Big Tileに`16 unique light samples`を持つ。

Light importanceはHierarchical MinMax Depthから得たnear / far bounds間のline segment上でroughに評価する。ここでは全Light typeを厳密にShadingするのではなく、CheapでPositiveなPDFを作ることが目的になる。

このStageではA-Chao Weighted Reservoir Samplingを使い、16 reservoir slotに対応してLight listをstreamへ分割する。Without replacementにすることで同じLightの重複を避け、Iterationごとにstream mappingをshuffleして偏りを抑える。

Big Tileの役割は"正しいFinal lightを決める"ことではなく、**Scene全Lightを16 candidatesへ圧縮する粗いDistribution作成**である。

## 4. Small Tile — Candidateを1〜4 lightsへ再sample

![Big Tile / Small TileのSampling hierarchy](./images/stb__tile_sampling_reconstructed_ja.svg)

*図: 128×128 Big Tileの16候補から、Small Tileごとに1〜4 lightsへ再sampleする2-stage構造。*

Small Tileは256 pixels相当の領域を扱い、Big Tileの16 candidatesから`1〜4 light`を選ぶ。ここではBig Tileより高品質なPDFを使える。

Regular 16×16 Gridへ単純にSampleを配置するとTile相関がSquare artifactとして見えるため、4 Neighbor tileを32×32 footprintへInterleaveし、Gaussian-Poisson distributionでsame-tile samplesが近接し過ぎないようにする。

さらにBig Tileの選択もPoint sampleではなく、Small Tile centerへRandom offsetを入れるStochastic bilinear filteringにし、Big Tile境界がそのままLighting boundaryへ見えるのを抑える。

## 5. Small-Tile PDF — Shadow / BRDF / Materialを安く近似する

Small-Tile PDFでは64 quad sampleからRandomに4点を選び、Shadowed illuminance・BRDF・Material parameterからReflected luminanceを近似する。

Final LightingがLambert + GGXでも、PDF側まで同じCostを払う必要はない。SourceではLambert-onlyはSpecular noiseが増え、Lambert + Blinn-PhongがCost / Qualityの妥協点として使われている。

Material parameterもLuminous-efficiency weightedで事前平均し、Per-sampleのALUとVGPRを減らす。

ただし4点全てがShadowで、Tile内の別PixelはLitというCaseではPDFが0になりBiasを作る。このためShadowed cosineへSmall positive offsetを加え、Darkeningを緩和する。ここは"Noiseを完全に消す"のではなく、Stochastic estimatorのBias / Variance trade-offとして扱う。

## 6. Deferred Shadow — Lighting ShaderからShadow pathを切り離す

![Deferred ShadowからLighting Evaluationまで](./images/stb__shadow_lighting_pipeline_ja.svg)

*図: Small-Tile Light SampleをShadow / Lighting / TAAへ分離するProduction Pipeline。*

ShadowをFinal Lighting Shaderから分離する理由は複数ある。

- Light typeごとのShadow codeをLighting pathから外し、Wave divergenceを減らす。
- Shadow evaluationのResolutionをLightingとは独立に下げられる。
- VGPR pressureを抑え、Shadow techniqueの差し替えをしやすくする。

Source構成では`1 shadow evaluation / 2×2 pixel quad`。Full-resolutionの1/4回数で評価し、64 quad samplesを8×8 blockとして保存する。Shadow termは8-bitで、Banding対策にTemporal noiseも使う。

Shadow Map AtlasはPersistent dynamic `16 bpp atlas`。SpotはProjected Shadow Map、OmniはOctahedral Shadow Mapを使い、更新はPriority Queueで複数Frameへ分散してSpikeを避ける。

Static / Dynamicの更新責務も分離され、Static側はLight transform / resolution変更時などに限定し、Dynamic側は必要なGeometryを継続更新する。

## 7. Lighting Evaluation — Final costをScene Light countから切り離す

Final LightingではSmall Tileで選ばれた1〜4 samplesだけを評価する。

Pixel Shader版ではInterleaved layoutを戻すためのInverse LUTを使い、次の順でLighting BufferへAccumulationする。

1. Light sample取得
2. Deferred Shadow term取得
3. Lambert + GGX評価
4. Sample weight × ShadowでWeight
5. Lighting BufferへAccumulate

重要なのは、Final passがScene全体のLight countをLoopしないこと。UGC SceneでLight数が増えても、Final Lightingの直接評価数は1〜4に保たれる。

Compute版ではLUTを省き、Tile pixelをWaveへCoherentに詰め、Small-Tile Resampling / Shadow / LightingのPass mergeもFuture Workとして挙げられている。

## 8. TAAをDenoiserとして使う

Separate Denoiserを追加すると追加Buffer read/writeが発生し、Mobileで避けたいBandwidthを増やす。そのためSourceでは既存TAAをStochastic LightingのDenoiserとして利用する。

一方でStandard 3×3 History color clampは、Frameごとに重要Light sampleが変わるStochastic Lightingと相性が悪い。Neighbor内に今回のLight contributionが存在しないとClamp rangeが不安定になり、Flashing splotchを作る。

したがってTAAは"入れれば完成"ではなく、Sampling patternとHistory rejection / clampを一緒に設計する必要がある。SourceでもNoise-compatible ghosting suppressionは継続R&Dとして残る。

## 9. Memory / Bandwidthを小さく保つData Layout

SamplingをTileへ上げる利点はShading回数だけではない。Reservoir storageそのものを低解像度にできる。

- Big Tile: `128×128 px`, 16 samples, 32 bit/sample
- Small Tile: `1〜4 channels`, 32 bit/channel
- 1080p Small-Tile storage: 約`32 KB〜128 KB`
- Deferred Shadow: 2×2 quad単位、8-bit shadow term

Mobileではこのような「小さいSampling stateを共有し、Frame Buffer圧縮とTile Memoryを活かす」設計が、Per-pixel Random stateより重要になる。

## 10. Performance — 固定Sample数がBudgetを作る

![Stochastic Tile-Based LightingのPerformance findings](./images/stb__performance_reconstructed_ja.svg)

*図: Sourceで示された複数DeviceのPerformance傾向を再構成。*

Sourceでは弱いAdreno 610、高性能Adreno 830、RTX 4070 laptopなどで評価している。

Sun-only baselineへ1 spp Stochastic LightingでLocal Lightを追加した例では、Direct Lighting cost増分がAdreno 610で約`+0.66 ms`、Adreno 830 / RTX 4070では約`+0.35 ms`前後とされる。

別の50 Local Lights sceneでは、Budget phoneで1 spp約`+1.5 ms`、High-end phone / laptopで約`+0.5 ms`。500 lights testでもBig-Tile Samplingは各Platformで約`0.02 ms`程度というSource例が示される。

これらの数値をUniversal budgetとして使うべきではない。重要なのは、**Scene light countが増えてもFinal Lighting sample countを固定しやすい**ため、UGCのUnbounded authoringをRuntime budgetへ変換できる点である。

4 sppはLow-endで重いがHigh-endではFine Specular detailを改善する余地がある。つまりSample countが明確なQuality / Performance knobになる。

## 11. Decision Trail

この資料を設計判断として読むと、流れは次のようになる。

`UGCでLight数を制御不能`
→ `Tiled Deferredのlinear cost / hard cap artifact`
→ `ReSTIRのper-pixel stateはMobileでBandwidth-heavy`
→ `Reservoir Sampling自体は維持`
→ `Sampling unitをTileへ粗粒度化`
→ `Big Tileで粗いPDF、Small Tileで高品質PDF`
→ `Shadowを分離して低解像度化`
→ `1〜4 sampleだけFinal Lighting`
→ `TAAでNoiseを吸収`

このDecision Trailを保持すると、STB Lightingが単なる"Random Light Sampling"ではなく、Mobile GPUのExecution modelへ合わせてSampling granularityを再設計した方式だと分かる。

## 12. Failure / Constraint

- PDFが粗いとDarkening biasやFirefly抑制のWeight capへ依存する。
- Regular tile patternはSquare artifactを作るためInterleavingが必要。
- 2×2 shared Shadow termはSilhouetteでBiasを作る。
- TAA History clampはStochastic Lightingの時間変動と衝突する。
- Pixel Shader / Compute Shaderの優劣はGPU Architecture依存で測定が必要。
- Semi-transparent surface / Volumetric lighting等はFuture Work側に残る。

## まとめ

Stochastic Tile-Based Lightingの本質は、Light countを単純にCullingすることではなく、**Scene-wide Light DistributionをBig Tileで圧縮し、Small Tileで少数Sampleへ再選択し、その少数だけをShadow / Lightingする**ことにある。

この粗粒度化により、UGCの予測不能なLight complexityを1〜4 samples/tileというRuntime knobへ変換できる。さらにShadowを分離し、低解像度Shared dataとTAAを使うことで、MobileのBandwidth / Thermal / Divergence制約へAlgorithm全体を合わせている。
