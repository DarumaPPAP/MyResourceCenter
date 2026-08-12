<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
tags: SSS, ReSTIR, PathTracing, Diffusion, SkinRendering
level: algorithm / implementation
engine: General
source_format: PPTX
source_scope: full
coverage_status: complete
knowledge_pipeline: progressive-rebuild-v2
language: ja
-->

# Real-Time Subsurface Scattering — ReSTIR Path TracingとDiffusionのHybrid

## この資料で分かること

- Diffusion ProfileだけではThin/Curved/Large-scale GeometryでRandom-walk Ground Truthから外れる理由。
- Zero/Single scatteringをRay-basedに扱い、Multiple scatteringをDiffusionへ任せるHybrid分解。
- ReSTIRで高価なPath sampleを時空間再利用し、Real-time budgetへ寄せる構造。
- Artist-facing Color / Mean Free PathをPhysical coefficientへ変換するParameter boundary。
- Full Path TracingとDiffusionのどちらか一方ではなく、**各領域の得意なError modelを組み合わせる**Decision。

## Problem — DiffusionはGeometryを単純化する

Diffusion Profileは高速でSkin Renderingに広く使えるが、Infinite/Flat/ThickなMedium近似が強い。薄い耳、曲面、厚み変化、大きなScattering radius等ではBoundary/Geometryが効き、Random Walkとの差がVisibleになる。

![Hybrid SSS pipeline](./images/sss__hybrid_pipeline_reconstructed_ja.svg)

*原資料の技術内容を基に日本語で再構成。*

## Hybrid Decomposition

Scattering Orderを分ける。

- Zero scattering / direct transmissionに近い成分: Ray/PathでGeometry-awareに扱う。
- Single scattering: Exact visibility/path情報のBenefitが大きい。
- Multiple scattering: SmoothになりDiffusion approximationが効きやすい。

すべてをPath Traceするのでなく、**Geometry sensitivityが高い低OrderだけExact側へ残す**。

## Material Parameter

Artistが扱うColor / Mean Free Path等をAbsorption/Scattering coefficientへMappingし、DiffusionとPath側が同じMaterial semanticsを使う。Hybridでも見た目調整Parameterが別Systemへ分裂しないことが重要。

## ReSTIR — Expensive Path Sampleを再利用する

![ReSTIR SSS](./images/sss__restir_reconstructed_ja.svg)

*原資料の技術内容を基に日本語で再構成。*

Candidate path/sampleをReservoirへ入れ、Temporal/Spatial reuseで有効Sampleを増やす。Full SPPを増やす代わりに、少数Sampleの選択品質を上げる。

ただしReuseはVisibility/Geometry/Material changeへ敏感で、Reservoir WeightやReuse validityを誤るとBias/Artifactを持つ。

## Performance / Quality Trade-off

![SSS performance](./images/sss__performance_reconstructed_ja.svg)

*原資料の技術内容を基に日本語で再構成。*

HybridはDiffusion-onlyよりGeometry-dependentなDetailへ強く、Full Random WalkよりRuntimeを抑える。SourceのPerformance/Quality comparisonは特定Scene/Hardware条件を前提とし、Techniqueの一般倍率としては扱わない。

重要なのは、**Random-walk Ground Truthとの差が大きい成分だけ高価なMethodへ戻す**というError-budgetingの考え方。

## Failure / Boundary

- Thin GeometryではDiffusion assumptionが崩れる。
- ReSTIR reuseはTemporal/Spatial validityが必要。
- Material coefficient mappingが2 pathでズレるとHybrid境界が見える。
- Multiple scatteringをApproximationへ任せるためGround Truth完全一致をGoalにはしない。

## 情報境界

- Google Drive原本PPTXのSlide text / Speaker Notesを直接再取得して再構成した。
- 既存3図はHybrid Pipeline / ReSTIR Reuse / PerformanceというCritical Clusterとして継続採用した。
- Source外の最新SSS researchは追加していない。
