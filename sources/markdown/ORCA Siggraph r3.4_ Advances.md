<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
tags: PathTracing, ORCA, RadianceCache, GPUHashMap, VoxelHierarchy, EASeed
level: research-to-production / implementation
engine: Halcyon / F1 / EA internal
source_format: PPTX
source_scope: full
coverage_status: complete
knowledge_pipeline: progressive-rebuild-v2
language: ja
-->

# ORCA — 少数PathをMulti-scale Radiance Cacheで再利用する

## この資料で分かること

- Real-time Path Tracingを1 SPP未満へ下げるため、Full Pathを一部Pixelだけへ発行し残りをReconstructionする考え方。
- Texture-space cacheのOvershading/PressureからWorld-space GPU HashMapへPivotした理由。
- 1 hitを複数Voxel scaleへ入れ、Fine miss時にCoarseへFallbackするMulti-scale hierarchy。
- Cacheを毎Frame作り直し、Temporal history latencyなしでDynamic Sceneへ追従する設計。
- Specular importanceでSparse probabilityを変えながら、Total path budgetへRenormalizeしてFrame costを安定化する必要性。
- Series X等のSource実測で、Baseline indirect PT約14.2msを約5ms級へ削るCaseと、その後のQuality/Budget trade-off。

## Problem — 1 SPPでも高い

Primary visibility/direct lightingをRaster/GBufferへ任せても、Indirect path tracingを全Pixelへ1 path出すのは高い。ORCAのGoalは**高価なPath Tailを一部Pixelだけで生成し、他Pixelへ再利用する**こと。

Texture-space Shading Cacheでは1 texel hitのため8×8 patchをAllocateするCaseがあり、Incoherent indirect rayでWorst約64× overshading。ここからWorld-space cacheへ移る。

## GPU HashMap — World SpaceへDataを置く

Quantized position / direction / LODをHash keyにし、Address + Checksumの2 hash、Linear probingでCollisionを扱う。Random accessによるCache coherence悪化とOver-allocationがCost。

HashMapを単体で使うだけではVoxel size問題が残る。FineすぎればEntry数が爆発し、CoarseすぎればDetailがLeakする。

## Multi-scale Voxel Hierarchy

![ORCA hierarchy](./images/orca__hierarchy_reconstructed_ja.svg)

*原資料の技術内容を基に日本語で再構成。*

1つのFirst-hit radianceをFine→Medium→Coarseの複数ScaleへAggregateする。QueryはSmallestから開始しMissならCoarseへ移る。Fine sampleが密な場所はDetailを保ち、Sparse領域はCoarse aggregateへFallbackする。

Cache buildはAllocate → Inject → Aggregate。Smallest voxelへRadianceを入れ、Child/Parent linkを使ってCoarse levelへAtomic addする。Scaleが上がるほどVoxel数は減る。

## Sparse Path / Reconstruction Path

![Sparse / reconstruction budget](./images/orca__sparse_reconstruction_reconstructed_ja.svg)

*原資料の技術内容を基に日本語で再構成。*

Sparse pixelだけFull indirect pathをTraceし、そのFirst indirect hit以降のRadianceをCacheへInject。Reconstruction pixelはFirst indirect rayだけTraceし、Hit位置からCacheをLookupしてPath tailを借りる。

Basic構成ではCacheを毎Frame作り直すため、Persistent history、Aging、Lighting latencyを持たない。Multi-scale hierarchyによりSource上のCache missは通常1〜2%未満。

## Why First Hit Only

全Path vertexをCacheへ入れるとCoverageは増えるが、Coarse voxelでThin wall / Adjacent room等のUnrelated SurfaceがMixしLight leakしやすい。そのためFirst hitを中心にし、Position + Incoming DirectionをHashへ含める。DirectionはOctahedral quantizationで256 slotsの例。

## Path Budget — Quality heuristicを無制限にしない

Basicは1/16 path rate、約6.25%。Diffuseは比較的安定するがSharp SpecularではTrue pathが不足するため、Roughness/Fresnel/Throughput等からSparse probabilityを上げる。

ただしViewによってPath数が増えるとFrame costがUnboundedになる。したがってPer-pixel Importanceを計算した後、**Global path budgetへRenormalizeする**ことがProductionでは重要。

## Performance

![ORCA performance](./images/orca__performance_reconstructed_ja.svg)

*原資料の技術内容を基に日本語で再構成。*

Series X / 1536×864のSource example:

- Baseline indirect PT: 14.2ms / 1,327,104 paths
- Basic sparse: 約82,944 paths
- ORCA total: 約5.035ms

Specular heuristicでPath数を増やすと約6.488ms、Shiny viewでは約10.639msまで増える例があり、Quality heuristicをそのまま使うだけではBudgetが不安定になる。

## Failure / Trade-off

- Random Hash accessはCache coherenceを悪化させる。
- Coarse voxelはThin wall/Light leak Riskを持つ。
- Reconstruction ray自体がLow-endでは大きなCostになる。
- FireflyをCacheへInjectすると広い領域を汚染するためWeight/Clampが必要。
- Temporal historyを持たない代わりに、毎Frame cache build costを払う。

## 情報境界

- Google Drive原本PPTXのSlide text / Speaker Notesを直接再取得して再構成した。
- F1/EA internal integration statusはSource時点の内容で、Shipping保証として扱わない。
- 既存3図はHierarchy / Sparse-Reconstruction / PerformanceというCritical Clusterとして継続採用した。
