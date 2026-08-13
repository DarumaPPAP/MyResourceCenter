# モバイル向け Seamless Rendering / Adaptive NanoMesh

<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
source_format: PDF
source_scope: full
coverage_status: complete
language: ja
-->

## この資料で分かること

- Mesh Shader / Bindlessが前提にできず、Bandwidth・IO・Tile-based GPU制約が強いMobileでVirtualized Geometryを成立させる設計。
- OfflineでCluster Hierarchyを生成し、RuntimeではStreaming / Visibility / LOD selectionへ処理を寄せる理由。
- 32-bit Visibility BufferでGeometry RateとMaterial Shading Rateを分離し、BindlessなしでもMaterial単位のTile Classificationで画面全体Shadingを避ける方法。
- Skinned MeshのBoundsを毎Frame全Vertexから再構築せず、Main Bone SpaceのConservative BoundsでCluster Cullingへ載せる方法。
- 高密度GeometryでLightmap Memoryが支配的になる問題に対し、Hierarchical Voxel / Brick GIを組み合わせる設計。
- ShadowではMain Renderingと同じGeometry精度を要求せず、Coarse Clusterを使ってDraw Callを削減する考え方。
- High-end Mobile約3ms級から約5年前のLow-end端末約20ms級まで、Device Class差を前提にPerformanceを読む方法。

## 制約から始める — Desktop GPU Drivenをそのまま持ち込まない

この講演の出発点は「MobileでもNanite相当を作る」ではなく、Mobileで使えない機能と高いCostを先に列挙することにある。

原資料が挙げる主な制約は次の通り。

- Mesh Shaderを前提にできない。
- Bindless Material Shadingを前提にできない。
- Memory Bandwidthが厳しい。
- IO / Streaming Costが大きい。
- Tile-based GPU Architectureを考慮する必要がある。
- Desktop / Console向けPipelineをそのまま移植すると、Hardware dependencyとBandwidthが増えやすい。

狙いは、高精度AssetをPlatformごとに作り分けず、Productionでは基本的に高精度側を保持し、RuntimeでCamera distanceとProjection areaに応じて必要なCluster粒度を選ぶこと。講演デモではMobile上で**80 million triangles**規模のSceneを示している。

![Cluster-based Rendering と Visibility Buffer の背景図](./images/nanomesh__cluster_visibility_overview_ja.svg)

*原資料のCluster / Visibility構造を日本語で再構成。*

## OfflineでCluster Hierarchyを作り、Runtimeは選択へ集中する

MeshはObject単位のLOD列ではなく、多数の小Clusterへ分割する。各Clusterは最大**128 triangles**で、Triangle indexを8 bit級へ圧縮できる。

Offlineでは次のHierarchyを作る。

1. 高精度MeshをClusterへ分割する。
2. Cluster同士を再結合して、より粗いClusterを生成する。
3. 再結合を反復してHierarchyを構築する。
4. 各ClusterへBounding Box / Normal Cone / Merge Error等を保存する。
5. Merge coefficient functionにより、Asset側の制御性や既存LOD設計との接続性を残す。

Runtime側はGeometry生成ではなく、**どのClusterを残すか**に集中する。

![Offline / Runtime を含む全体Render Pipeline](./images/nanomesh__render_pipeline_ja.svg)

*原資料のOffline生成からRuntime Streaming / Culling / Rasterization / Shadingまでを再構成。*

### Runtime Streaming

Streamingは最も粗いClusterから開始し、GPU Culling結果を使って必要なFine Clusterを追加Loadする。

```text
Coarse Cluster resident
    ↓
Instance / Cluster Culling
    ↓
LOD Error + Distance Curve
    ↓
必要なFine Clusterを選択
    ↓
Streaming Request
    ↓
Cluster Bufferへ追加
```

この形にするとLODとStreamingの判断単位が同じClusterになるため、Mesh全体をLoadしてからLODを選ぶ構成よりGPU Memoryを必要箇所へ寄せやすい。

## GPU Culling — ObjectではなくClusterまで落とす

主なBufferは次の3つ。

- `Instance Buffer`
- `Cluster Buffer`
- `Visible Cluster Buffer`

Cullingは大きく、

1. Instance level HZB Culling
2. Frustum Culling
3. Occlusion Culling
4. Normal Cone based Backface Culling
5. Cluster LOD Culling

の順で絞る。

LODはMerge ErrorだけでなくDistance Curveから`LodFactor`を決め、NearではDetailを維持し、Farでは粗いClusterを選ぶ。完全自動化だけを狙わず、従来のManual LOD Factorに近い制御感を残している点がProduction上重要。

## Visibility Buffer — GeometryとShadingをDecoupleする

微細TriangleをForward / Deferredで直接ShadingするとQuad Utilizationが悪化しやすい。そこで中間結果を**32-bit Visibility Buffer**へ記録する。

基本的にはCluster IDとTriangle IDを持ち、Geometry Visibilityを先に確定してMaterial Shadingを後段へ分離する。

Rasterization時のObjectはおおむね3種類に分ける。

| 種別 | 処理 |
|---|---|
| Static / standard | Vertex Shader中心でCluster / Triangle IDを書き、Pixel Shader処理を最小化 |
| Skinned Mesh | Bone情報からVertex Positionを再計算 |
| Masked Vegetation | Alpha MaskをPixel Shaderで評価してVisBuffer書き込みを選別 |

Software Rasterizationは採用していない。原資料では、追加Scene Depth Pass、Mobileでの`atomic64`不足、64-bit VisBufferによるBandwidth増を理由に挙げている。

Cluster最大128 trianglesならTriangle IDは7 bitで足り、残りbitをCluster識別へ回せる。

## BindlessなしのMaterial Shading — Screen全体を毎Material塗らない

Bindlessを前提にできないため、MaterialごとにDraw Callを分ける必要がある。ただし各MaterialをFullscreenでShadingすると無駄が大きい。

そこでScreenをSmall Tileへ分割し、MaterialごとのTile Listを作る。

```text
VisBuffer
  ↓ materialID抽出
Tile Classification
  ↓
Material別 Tile List
  ↓
対象TileだけRaster / Shade
```

各TileでVisBufferからMaterial IDを読み、現在処理中Materialと一致したPixelだけShadingする。GeometryのVisibility解決とMaterial Shaderの実行範囲を分離することで、Bindless不足を別のWork Schedulingで補う設計になっている。

## Skinned Mesh — World Space Boundsを毎回作り直さない

AnimationでCluster形状が変わるため、Static Mesh用のPrecomputed Boundsはそのまま使えない。しかしRuntimeで全VertexからBoundsを再計算すると高Cost。

そこで各Clusterへ**Main Bone Space**のConservative Boundsを持たせる。

Offlineで保存する情報:

- Main Bone
- Normal Cone
- Conservative Bounding Box in Main Bone Space

Main BoneはCluster内で最もVertex Weightが大きいBone。Bounding Boxは全Animation中にClusterが取り得る範囲を包含する。

RuntimeはBone TransformをGPUへ渡し、Culling時だけMain Bone TransformでConservative BoundsをMesh Spaceへ変換する。Rasterization自体は通常のSkinningを行う。

![Skinned Mesh のMain Bone Space対応](./images/nanomesh__skinned_mesh_main_bone_space_ja.svg)

*全Vertex Bounds再生成を避けながらCluster Cullingへ統合する構造。*

## Lighting — Geometryを軽くしてもLightmapが支配する

高密度GeometryをCluster化しても、LightmapをObjectごとに高解像度で持てばMemory / Storage Costが別の支配項になる。講演ではこの問題からFully Dynamic GIへ進む。

![LightmapとDynamic GIの採用判断](./images/nanomesh__gi_lightmap_vs_dynamic_ja.svg)

### Hierarchical Voxel / Brick GI

SceneをBlockへ分割しVoxelizeし、階層化されたBrick dataをRay Marchingする。

主なData Structure:

- `BrickTexture`
- `BrickMappingAtlas`
- `VisFaceAtlas`
- `BrickGroupBitMask`
- `BrickBitMask`

![Hierarchical Voxel / Brick GIのデータ構造](./images/nanomesh__hierarchical_voxel_brick_gi_ja.svg)

Lookupはまず`brickGroupBitMask`を`uint64`でSamplingし、Group内に有効Brickがあるかを判定する。Set bitからBrickを特定し、`BrickTexture` → `BrickMappingAtlas` → `VisFaceAtlas`へ辿ってLighting Dataを取得する。

### LightmapとのSource比較

原資料のTest条件:

- Scene area: **512 × 512 m**
- Object: **100+**
- 各ObjectのLightmap: **1024 × 1024**

| 項目 | Lightmap | Brick GI |
|---|---:|---:|
| Memory | 160 MB以上 | 約30 MB |
| GPU Time | より低い | 約3 ms |

Brick GIはGPU Costを増やすが、Memoryを大きく減らすTrade-off。さらにVoxelization自体の精度が有限なので、最高精度Clusterを使わずCoarse ClusterでVoxelizeできる。

## Shadow / Coarse Geometry — Passごとに必要な精度は違う

Main Viewで高精度Clusterが必要でも、Shadow Depthで同じDetailが必要とは限らない。

原資料では、Detailed側が**200+ Draw Calls**、Coarse側が**約100 Draw Calls**で、見た目の差が小さい例を示す。Shadow Cachingも有効な最適化として挙げられている。

![Coarse Clusterを使ったShadow最適化](./images/nanomesh__shadow_coarse_cluster_comparison_ja.svg)

これは「LODをCamera距離だけで一意に決める」のではなく、**Passの目的に応じてGeometry Rateを変える**設計と読める。

## Performance — Device Classごとの差を前提にする

High-end MobileのBreakdown例:

| Stage | GPU Time |
|---|---:|
| Instance Culling | 0.11 ms |
| Cluster Culling | 0.07 ms |
| Binning Pass | 0.20 ms |
| Rasterization | 0.72 ms |
| Material Classify | 0.92 ms |
| Material Shading | 0.87 ms |

Cullingは比較的安く、Rasterization / Material Classification / Material Shadingが主なCostになる。

Device Classでは、講演例としてHigh-end Mobileが**約3 ms GPU**、約5年前のLow-end Mobileが**約20 ms GPU**。Low-endほどMaterial Shading支配が強い。

![Mobile GPU Performance まとめ](./images/nanomesh__mobile_performance_ja.svg)

10分間のPower testでは、Seamless RenderingがTraditional Mesh Renderingより低消費電力となる結果も示される。ただしこれは講演の特定Scene / Device条件であり、Virtualized Geometry一般の保証値ではない。

## Productionで得るもの

この方式の価値はTriangle throughputだけではない。

- LOD0中心のAsset運用へ寄せられる。
- Platformごとの手動LOD作成を減らせる。
- Streaming / LOD transitionによるPopを抑えやすい。
- Package Size削減が期待できる。
- Geometry / Shadow / GIで同じCluster Hierarchyを異なる精度で再利用できる。

一方、Material Shading、IO、Memory、Powerの問題が消えるわけではない。特にLow-endではGeometry CullingよりMaterial側が支配的になるため、「大量Triangleを描ける」ことと「Frame全体が軽い」ことは同義ではない。

## 今後の改善点

原資料が挙げるFuture Work:

- Memory Usage削減
- Software VRS / Buffer改善
- IO Optimization
- GI Cost削減
- Ray Tracing対応
- Mobile Hardware進化後のMesh Shader対応
- Bindless Material Shading対応

講演時点ではRay Tracingは未対応。

## Decision Trail

| 問題 | 採用判断 | 得たもの / 残る制約 |
|---|---|---|
| Object LODでは部分OcclusionとStreaming粒度が粗い | Cluster Hierarchy | Visibility / LOD / Streamingを共通単位化。Metadata管理は増える |
| Forward/Deferredで微細Triangleを直接Shadeすると効率が落ちる | 32-bit Visibility Buffer | GeometryとShadingを分離。後段Material schedulingが必要 |
| Bindlessが使えない | Material別Tile Classification | Fullscreen Material shadingを回避。Materialごとのdispatch/draw管理が必要 |
| Skinned boundsが毎Frame変わる | Main Bone Space Conservative Bounds | 全Vertex Bounds生成を回避。Boundsは保守的になる |
| High-density GeometryでLightmap Memoryが重い | Hierarchical Brick GI | Memory削減と引き換えに数ms級GPU Cost |
| ShadowにFull-detailは過剰 | Coarse Cluster + Shadow Cache | Draw削減。Pass別LOD判断が必要 |

## 情報境界

- Primary SourceはGoogle Drive上の`AdavanceRealtimeRendering_NanoMesh0810.pdf`全文。講演本文を再確認し、既存Evidence WorkspaceのCritical / Important claimを照合した。
- 80 million triangles、160MB / 30MB、約3ms / 約20ms、各Passのmsは原資料の特定Test条件。別端末・別Sceneへ一般化しない。
- 「Naniteに近い」は原資料自身の比較に基づく。UE5 Naniteと同一実装・同一Feature setという意味ではない。
- MobileでMesh Shader / Bindlessが永続的に使えないという主張ではなく、講演時点の対象Device制約。
- Unity / Unreal固有APIへの移植方法はSource外なので追加していない。
- 既存7 SVGはRepresentation Decisionで再評価し、Pipeline / Main Bone Space / GI Data Flow / Numeric Comparisonの理解を文章だけより速くするため継続採用した。
