<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
tags: GI, Surfels, GIBS, Frostbite, DynamicGI, Production, RayTracing
level: production / implementation
engine: Frostbite
source_format: PDF
source_scope: full
coverage_status: complete
knowledge_pipeline: progressive-rebuild-v2
language: ja
-->

# Shipping Dynamic GI — Frostbite GIBS

## この資料で分かること

- Fully Dynamic GIをSurfel / Probe / Ray Tracingの相互FallbackとしてProductionへ成立させた設計。
- 2021年Prototype約6–7ms級から、複数年のIncremental OptimizationでSeries X約2.5ms average級へ削った過程。
- Probeを100K規模で持ちながら、Ray budget約100K/frameに合わせて更新対象をPriority schedulingする方法。
- RT SceneをRendering Sceneより粗くし、Offline BLAS / Mesh split-merge / selective rebraidingまでTraversal costへ効かせる考え方。
- Long Rayを20m級へ制限し、MissをProbeへFallbackしてWorst-case traversalをBudget化するDecision。

## GIBSは1つのGI Algorithmではない

SurfelはRay tracing rateとShading rateをdecoupleし、Probeは空間CoverageとFallbackを担当する。

![GIBS system overview](./images/gibs__007_ja.svg)

*原資料の技術内容を基に日本語で再構成。*

毎FrameはGBufferからSurfelをspawnし、Persistent/New SurfelとProbeを更新し、そのLightingをIndirect Lightへ適用する。

## Probe — 全Probeを毎Frame更新しない

最大約100K probes、Storage budget約100MB。Ray budgetも約100K rays/frameのため、毎Frame約6K probesをPriority updateする。Camera/Player movementで位置が変わったProbeを優先し、Geometryが近くないProbeは低Priorityにする。

## Surfel CoverageとFallback

Vegetation等でNormal variationが大きいとSurfelを過剰spawnしていたため、GBufferへvertex interpolated normalを出してCoverage判定を安定化。Ray originもSurfelごとのposition reconstruction error boundで調整する。Camera移動直後にSurfelが不足する領域はProbe Irradianceで初期値を埋める。

## RT Scene / Acceleration StructureもGIの一部

![RT / acceleration strategy](./images/gibs__029_ja.svg)

*原資料の技術内容を基に日本語で再構成。*

RT SceneはOpaque中心にSimplifyし、Full Material Graphを評価せずSimplified diffuse albedoを使う。OfflineではLarge geometry split、Small geometry merge、Static BLAS precompute、selective rebraiding等を行う。SourceではOffline BLASでTraversal約15%改善、selective rebraidingでさらに約5%改善例。

## Ray数よりWorst-caseを制御する

Primary Rayを最大1000mから例として20mへ短縮し、Iteration数を上限化する。Missは近傍ProbeへFallbackする。Biasを許容してLong traversalのWorst-caseを抑えるDecision。

## Shipping Performance

![GIBS performance](./images/gibs__053_ja.svg)

*原資料のSkate Performanceを基に日本語で再構成。*

Series X / 1440p / 60fps targetのSource例ではBaseline約3.2ms averageから、Offline BLAS、Ray limiting、Shadow Map sampling等で最終約2.5ms averageへ改善。

College Football 25では60Hz budget約2msに対し、Load時に収束させて60Hz gameplayではIrradiance updateをFreezeしApply中心にする。Game constraintをOptimizationへ利用した例。

## Rejected / Changed Decisions

Ray binningはRay数/Traversal改善後に効果が薄くなり、ReSTIR Surfel ApplyよりHalf/Quarter-rate naive apply + cheap spatial upscaleが速いCaseもあった。新Techniqueを足すより、Bottleneckが変わったら古いOptimizationを捨てる。

## 情報境界

- 原本67ページPDFをRaw取得し、Text Layerと全ページRenderで再確認した。
- Performance値はHardware / Resolution / Title条件とセットで保持し、一般性能へ外挿しない。
- 既存3図はSystem / RT strategy / Shipping performanceの独立Clusterとして継続採用した。
