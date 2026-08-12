<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
tags: GI, idTech8, RadianceCache, IrradianceVolume, RayTracing, AsyncCompute, DOOM
level: production / implementation
engine: idTech 8
source_format: PPTX
source_scope: full
coverage_status: complete
knowledge_pipeline: progressive-rebuild-v2
language: ja
-->

# FAST AS HELL — idTech 8 Global Illumination

## この資料で分かること

- idTech 7のPrecomputed LightmapがLevel scaleとIteration speedに対して破綻した理由。
- idTech 8でRTを「Final Lighting」よりVisibility toolとして使い、Light Grid / World Radiance Cache / Irradiance Volumeへ集約する構造。
- DOOM: The Dark Ages級の巨大Levelで、Bake Data/Network/Bake timeを消しつつ60Hzを守るProduction要件。
- Cascaded Light Grid、Spatial Hash World Radiance Cache、Cascaded/Local Irradiance Volumeを別Rateで更新する設計。
- Async ComputeへGI workを寄せ、Resolution/HardwareごとにRay/Update Budgetを制御する方法。

## Precomputed LightmapがScaleしない

idTech 7のPath-traced Lightmapは高品質だが、Final Bakeが4〜10時間、全Mapで約4日、Compressed約500MB/level、Uncompressed約5GB/level、Network work data約1.4TBというProduction Costを持っていた。

DOOM: The Dark AgesではLevel規模が4〜10倍、全Level area合計約5000km²級。単純Scaling試算ではBake/Storage/Networkが桁違いになり、Precomputeを改善するだけでは成立しない。

![idTech8 GI overview](./images/idtech8_gi__011_ja.svg)

*原資料の技術内容を基に日本語で再構成。*

## RTはVisibility Tool

idTech 8のGIはRayを全Pixel最終Lightingへ直接使うのではなく、WorldのVisibility/Radiance SampleをCache/Volumeへ集約する。

概念Flow:

1. Light Grid update
2. World Visibility sampling
3. World Radiance Cache
4. Irradiance Volumes
5. Final gather / denoise / upscale
6. Transparent向けFroxel Volume

この構造によりRay rateとFinal shading rateを分ける。

## Cascaded Light Grid

![Cascaded light grid](./images/idtech8_gi__019_ja.svg)

*原資料の技術内容を基に日本語で再構成。*

16³ cells × 8 cascadesの例で、First cascade約32m、Cellごと最大64 light IDs。Light / Reflection Probe / Decal等をSpatialに分類し、ConsoleでCulling約0.2ms級の例。

GI側が毎Sample全Scene Lightを探索せず、まずLocal candidatesをCompactに取れるようにする。

## World Radiance Cache

![World radiance cache](./images/idtech8_gi__020_ja.svg)

*原資料の技術内容を基に日本語で再構成。*

World-space Spatial HashへRadiance sampleを保持し、Ray Hitから得たLightingを再利用する。SourceのMemory例は約14MB。Fine Geometry/Lightingを毎回再Traceせず、Dynamic inputをCacheへ畳み込む。

## Irradiance Volumes — 更新頻度を空間Scaleへ合わせる

Cascaded IVは16³ × 6、Local volumeは10³等の構成例。Frameごとに全Volumeを更新せず、1 cascade + 1 local volume等をInterleaveし、64/32/16 raysなどQuality/Scaleに応じてRay数を変える。

![Irradiance volume / final GI](./images/idtech8_gi__031_ja.svg)

*原資料の技術内容を基に日本語で再構成。*

Near/Changed regionほど細かく、Far/Stable regionほど粗くする。Spatial hierarchyとTemporal schedulingを同時に使い、**World sizeをRay countへ直結させない**。

## Async Compute / 60Hz

Requirementは「最良GI」よりStable >=60Hz all platforms。GIのCompute/RT workをGraphics QueueとOverlapし、Cache update / Probe update / Denoise等をFrame Pipelineへ散らす。

この資料の“Fast as hell”は1つの高速Algorithmではなく、**Bakeを捨てた代わりにDynamic GI workを階層Cache・Update cadence・Async schedulingへ分解したSystem design**。

## 情報境界

- Google Drive原本PPTXのSlide text / Speaker Notesを直接再取得して再構成した。
- Bake/Memory/Timing数値はSourceのProduction条件を保持し、他Engineの一般値として扱わない。
- 既存4図はOverview / Light Grid / Radiance Cache / Irradiance Volumeという別Critical Clusterとして継続採用した。
