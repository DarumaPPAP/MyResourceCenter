<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
tags: NanoMesh, Mobile, ClusterRendering, LOD, GPUDriven, Geometry, BrickGI
level: algorithm / implementation
engine: Mobile rendering
source_format: PDF
source_scope: full
coverage_status: complete
knowledge_pipeline: progressive-rebuild-v2
language: ja
-->

# Adaptive NanoMesh — Mobileで高密度GeometryをSeamlessに描く

## この資料で分かること

- Mesh Shader / Bindless前提にできないMobile GPUで、数千万Triangle級のSceneを扱うための制約整理。
- Offline Cluster HierarchyとRuntime Culling / LODを分離し、Visible ClusterだけをRasterへ流す構造。
- Visibility Bufferを使ってGeometry RateとMaterial Shading Rateを分離する理由。
- Skinned MeshをMain Bone Spaceで扱い、BoundsとCullingを破綻させない工夫。
- LightmapのMemory/Authoring Costに対してHierarchical Voxel / Brick GIを組み合わせたDecision。
- High-end約3msから旧世代端末約20msまでのSource実測を、Mobile scalabilityとして読む観点。

## 制約から始める — Desktop GPU Drivenをそのまま持ち込まない

SourceのGoalは、MobileでSeamlessかつ高密度なGeometryを描き、Demoでは約80M triangles規模を扱うこと。ただしMobileではDesktop/Consoleの実装をそのまま前提にできない。

- Mesh Shaderが使えない/広く前提にできない。
- Bindless Resourceに依存しにくい。
- Memory bandwidthとI/Oが厳しい。
- Tile-based GPUではRender Pass / Framebuffer trafficのCost構造が違う。
- 発熱/Powerも長時間Performanceへ影響する。

したがって中心課題は「Triangleを大量に生成する」ことではなく、**必要なClusterだけを早く選び、Material/LightingのData trafficを抑えること**。

## OfflineでCluster Hierarchyを作り、Runtimeは選択へ集中する

Meshを最大128 triangles程度のClusterへ分割し、階層化したLOD StructureをOfflineで生成する。RuntimeではInstance → Cluster → Visible Clusterへ段階的に絞る。

![Cluster visibility overview](./images/nanomesh__cluster_visibility_overview_ja.svg)

*原資料の技術内容を基に日本語で再構成。*

Runtime CullingはFrustum / Occlusion / Normal Cone / LOD Error等を組み合わせる。重要なのはLODが単なる距離切替ではなく、**Screen-space ErrorとVisibilityの両方でCluster選択量を制御すること**。

![Rendering pipeline](./images/nanomesh__render_pipeline_ja.svg)

*原資料の技術内容を基に日本語で再構成。*

## Visibility Buffer — GeometryとShadingをDecoupleする

Visible GeometryはCompactなVisibility情報としてRasterし、Material Shadingは後段へ分離する。Sourceでは32-bit VisBufferを用い、MaterialごとにTile/Listへ分類してShadingする。

MobileではBindlessを使えない/使いにくい条件があるため、Material IDから任意Resourceを直接引くDesktop型より、**MaterialごとのWorkをまとめてDispatch/Drawする方がData accessを制御しやすい**。

この構造はTiny TriangleのRaster costを消すわけではないが、Geometry Densityが増えてもExpensive ShadingをVisible Pixel側へ寄せられる。

## Skinned Mesh — World Space Boundsを毎回作り直さない

Skinned GeometryではBone AnimationによってCluster Boundsが動く。SourceはMain Bone SpaceへBounds/Vertex relationを持たせ、RuntimeのSkinning/Culling costを抑える。

![Skinned mesh in main bone space](./images/nanomesh__skinned_mesh_main_bone_space_ja.svg)

*原資料の技術内容を基に日本語で再構成。*

この設計のポイントは、「Static Mesh向けCluster SystemへSkinned Meshを無理に例外追加する」のではなく、**Clusterの基準空間を変えて同じVisibility Pipelineへ載せる**こと。

## Lighting — Geometryを軽くしてもLightmapが支配する

高密度Geometryだけを解決しても、MobileではLighting DataがMemory/Streamingを支配し得る。SourceはLightmapとDynamic/Hierarchical GIを比較し、Hierarchical Voxel / Brick表現を使う。

![Lightmap vs dynamic GI](./images/nanomesh__gi_lightmap_vs_dynamic_ja.svg)

![Hierarchical voxel / brick GI](./images/nanomesh__hierarchical_voxel_brick_gi_ja.svg)

SourceのTestでは100超Object・1024 lightmaps相当で、Lightmap約160MBに対してBrick GI約30MBの例が示され、Runtimeは約3ms程度を許容するTrade-offとして扱われる。これは一般的なLightmap否定ではなく、**GeometryのSeamless StreamingとLightingのData modelを同時に設計する必要がある**という事例。

## Shadow / Coarse Geometry

遠距離やShadowではFull-detail Geometryが不要なCaseがある。Cluster HierarchyからCoarse representationを選び、Visible resultに寄与しない細部を避ける。

![Shadow coarse cluster comparison](./images/nanomesh__shadow_coarse_cluster_comparison_ja.svg)

*原資料の技術内容を基に日本語で再構成。*

ここでも「すべて同じLODを使う」のではなく、Passの目的に応じて必要Precisionを変える。

## Performance — Device Classごとの差を前提にする

![Mobile performance](./images/nanomesh__mobile_performance_ja.svg)

*原資料の技術内容を基に日本語で再構成。*

SourceのHigh-end device例では合計約3ms級、5年程度古いLow-end deviceでは約20ms級まで広がる。High-end Breakdown例ではInstance Cull約0.11ms、Cluster Cull約0.07ms、Binning約0.2ms、Raster約0.72ms、Material Classification約0.92ms、Shading約0.87msが示される。

したがってこの資料を「80M trianglesがMobileで60fps」という一文へ圧縮するのは危険。成立条件は、Cluster selection、Visibility Buffer、Material grouping、Lighting Memory、Device classごとのQuality/LOD controlをセットで読む必要がある。

## 情報境界

- 原資料36ページのText Layerと図表を再確認し、既存NoteをSource順ではなくArchitecture / Data Flow / Trade-off順へ再構成した。
- 既存7図は固定ノルマではなく、Geometry Pipeline / Skinned / GI / Shadow / Performanceがそれぞれ独立したVisual Knowledge ClusterであるためRepresentation Decisionで継続採用した。
- SourceのDevice Performance値は特定Demo/Hardware条件の実測であり、一般Mobile GPU性能としては扱わない。
