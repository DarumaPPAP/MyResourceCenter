<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
tags: Hair, Fur, SoftwareRasterization, VisibilityBuffer, Marschner, LOD, IndianaJones
level: production / implementation
engine: MOTOR / idTech-derived
source_format: PPTX
source_scope: full
coverage_status: complete
knowledge_pipeline: progressive-rebuild-v2
language: ja
-->

# Strand-based Hair and Fur in Indiana Jones and the Great Circle

## この資料で分かること

- Strand HairをCard fallbackなしで60fps全Platformへ出すため、Simulation + Renderingを約2ms worst-case級へ収める設計。
- 初期実装が2 Hair ModelだけでCull+Raster 8.4ms級になったところから、Software Raster / Visibility Buffer / Asyncへ移った理由。
- Strand数・Segment数・64×64 TileあたりSegment数をBudgetとしてLOD/Cullingする方法。
- SkinningをTriangleへ直接結び、Prebuilt Head SDFでCollisionし、Runtime DataをCompactに保つ設計。
- Raster/Shading/CompositionをAsync Compute/Graphicsへ分解し、約0.5ms級をOverlapで隠す例。

## Requirement — StrandをFallback扱いしない

High-endだけStrand、Low-endはHair Cardという二重Authoringを避け、Strand representationそのものをScaleさせる。Worst-caseでもSimulation + Renderingを約2msに収め、60fpsを全Platformで守る。

![Hair pipeline](./images/hair__pipeline_reconstructed_ja.svg)

*原資料の技術内容を基に日本語で再構成。*

## Initial Failure — Rasterが支配する

初期の2 Hair Model testではSeries XでCull + Raster約8.4ms、Shade + Compose約2.6ms級。Hair Shadingだけではなく、Fine strand geometryをHardware Rasterへそのまま流す部分が支配した。

ここからScreen/Tile上のSegmentをCompactに扱い、Visibilityを先に作ってShadingを分離する方向へ進む。

## Strand / Segment Budget

Sourceの代表Limit:

- High-end最大約65K strands
- Low-end最大約32K strands
- 64×64 tileあたり最大約2000 segments
- Global最大約2M segments
- Far distanceでは一部Vertex updateをSkip

LODはRandom Strand Order等を使い、Hair silhouette/volumeを保ちながら数量を減らす。DistanceだけでなくScreen tileの局所密度をBudgetに入れる。

## Simulation / Skinning

PBD系Simulationを使い、Hair rootはAnimation Mesh triangleへ直接Skin。複数Mesh LODへ対応しつつ、Sourceでは5 mesh LOD向け約80 bytes/strandのData例。

CollisionはPrebuilt Head SDFを使い、約0.25MBの例。General collision worldをHairごとに重くQueryするのでなく、頭部周辺へ必要なCollision representationを専用化する。

## Visibility / Software Raster

![Hair visibility / wave](./images/hair__visibility_wave_reconstructed_ja.svg)

*原資料の技術内容を基に日本語で再構成。*

Fine SegmentをTileへbinningし、Software RasterでCoverage/Visibilityを作る。Visibility Bufferを介してMarschner系Hair Shading等を後段に分離し、Geometry workloadとShading workloadを別々にScaleする。

## Async Pipeline

Simulation、Raster/Vertex-related workをAsyncへ寄せ、CompositionはBack-to-front。Async disabledのSource timing例:

| Platform | Total |
|---|---:|
| Series S | 2.39ms |
| Series X | 1.94ms |
| PS5 | 1.95ms |
| PS5 Pro | 1.64ms |

Async overlapで平均約0.5msを隠せる例が示される。

![Hair performance](./images/hair__performance_reconstructed_ja.svg)

*原資料の技術内容を基に日本語で再構成。*

## 情報境界

- Google Drive原本PPTXのSlide text / Speaker Notesを直接再取得して再構成した。
- TimingはSourceの特定Hair content/Platform条件を保持し、一般Hair Renderer性能として扱わない。
- 既存3図はPipeline / Visibility Algorithm / Performanceという独立Clusterとして継続採用した。
