# Seamless Rendering on Mobile — Adaptive NanoMesh / Cluster Rendering

<!-- SOURCE_FAITHFUL_V1 -->
<!--
source: AdavanceRealtimeRendering_NanoMesh0810.pdf
source_format: PDF
source_pages: 36
source_drive_id: 1obT-tA734X8LlgmAzc6bok_QvMUsKv-c
language: ja (technical identifiers preserved in English)
coverage_status: source-faithful
preservation_map: reports/source-faithful/legacy-002-nanomesh-preservation-map.md
-->

> SIGGRAPH 2024 Advances in Real-Time Rendering in GamesでTencent GamesのShun Gaoが紹介したMobile向けSeamless Rendering Pipeline。原資料の説明順を維持し、Mobile制約 → Cluster/VisBuffer背景 → Offline/Runtime Pipeline → Skinned Mesh → Brick GI → Shadow → Performance → Future Workの順に整理する。

## 1. Session context / Motivation（pp.1–5）

講演者はTencent Gamesの**Shun Gao**。テーマは**Seamless Rendering on Mobile**。

目標は、PlatformごとにMesh resourceを手作業でcustomize / tailorする負担を減らし、manual operation由来のerrorを減らすこと。同時に、Playerが注目する領域では十分な描画品質を維持し、Gameplay中のdynamic resource loadingによるvisual jumpやlagを避けることを狙う。

原資料のdemoでは、Mobile上で**80 million triangles**規模のSceneを描画する。Production assetはhigh-precision側を用意し、Runtimeでは**projection area**と**camera distance**に応じてCluster granularityを調整する。

MobileではDesktop / Consoleと比較して次の制約がある。

- Mesh Shaderを前提にできない。
- Bindlessを前提にできない。
- Rendering pipeline上の制約が大きい。
- Bandwidthが厳しい。
- IO / Streaming costが重い。
- Tile-based GPU architectureを考慮する必要がある。

講演のMethodologyは、こうしたHardware dependencyとBandwidth依存をできるだけ削り、**“keep everything simple and go with a light pack”**という方向で設計すること。

## 2. Background Technology（pp.6–8）

### 2.1 Cluster-based Rendering

Object単位のOcclusion Cullingでは、大きなObjectの一部しか見えていなくてもMesh全体が処理対象になりやすい。

そこでMeshをsmall clusterへ分割し、Cluster単位でCullingする。

効果:

- Occluded clusterのTriangleをGPUでskipできる。
- Cluster内Triangle数を制限することでVertex / Triangle Indexのbit幅を小さくできる。
- Bounding Boxを使ってCluster単位にon-demand loadでき、GPU Memory利用効率を上げられる。

![Cluster-based Rendering と Visibility Buffer の背景図](./images/nanomesh__cluster_visibility_overview_ja.svg)

### 2.2 Visibility Buffer

Fine triangleをForward / Deferredで直接ShadeするとQuad Utilizationが悪化しやすい。

Visibility BufferではGeometry Visibilityを先に解決し、Material Shadingを後段へ分離する。原資料ではMobile向けに**32-bitのextra overhead**で高いQuad Utilizationを得られる点をBackgroundとして説明する。

### 2.3 Referenced background

原資料はBackgroundとして、DrobotのAdvances講演、Brian Karisの講演、Wolfgang EngelのVisibility Buffer deck、SebastianのSIGGRAPH 2015 talkなどを挙げ、John Hableの2024 Advances sessionにも言及する。

## 3. Render Pipeline Architecture（p.9）

Pipelineは**Offline**と**Runtime**に分かれる。

- Offline: Mesh import / custom cluster data generation
- Runtime: Streaming / Culling / Rasterization / Shading

![Offline / Runtime を含む全体Render Pipeline](./images/nanomesh__render_pipeline_ja.svg)

## 4. Offline — Mesh Expression Formatの再設計（p.10）

TraditionalなMulti-level LODや単純なFlat Cluster列ではなく、Meshを多数のClusterへ分割し、それらを繰り返しrecombineしてcoarser levelを生成する。

UE5 Naniteに近い考え方だが、原資料では**merge coefficient function**を追加し、Asset controlやmanual mesh LODとの接続性を確保している。

各Clusterは最大**128 triangles**。

保持情報:

- Bounding Box
- Normal Cone
- LOD / Merge Error関連情報
- Material / Cluster metadata

Triangle数が最大128ならTriangle Indexは8-bit級で表現でき、Cluster dataを小さくできる。

## 5. Runtime Streaming（p.11）

Streamingは各Instanceの**roughest cluster**から開始する。

GPU Culling / LOD selection結果を基にFine Clusterをon-demandでloadする。

```text
Roughest Cluster resident
    ↓
GPU Culling / LOD Selection
    ↓
Fine Cluster required?
    ↓ yes
Streaming Request
    ↓
Cluster Bufferへ追加
```

LOD selectionとStreaming requestの単位をClusterへ揃えることで、必要箇所だけHigh-detailをresidentにできる。

## 6. GPU Culling / LOD Selection（p.12）

主なBuffer:

- `Instance Buffer`
- `Cluster Buffer`
- `Visible Cluster Buffer`

Flow:

1. Instance level HZB Culling
2. Frustum Culling
3. Occlusion Culling
4. Normal Cone based Backface Culling
5. Cluster LOD Culling

LOD判断にはNaniteに似たError metricを使いつつ、**distance curveから`LodFactor`を選択**する。

Nearでは十分なprecisionを残し、Farではrougher triangleを選ぶ。Fully automaticにせず、Traditionalなmanual LOD factor controlに近い調整感を残している。

## 7. Rasterization — Visible Clusterを32-bit VisBufferへ（p.13）

理想的には、Cluster化されたTriangleをまとめて1 Draw Callに近づけてVisBufferへ書く。

Object typeを大きく3種類へ分ける。

| Type | Runtime processing |
|---|---|
| Static / standard | VSでCluster / Triangle IDを準備し、PS処理を最小化 |
| Skinned Mesh | Bone情報を使ってVSでVertex Positionを再計算 |
| Masked Vegetation | Mask TextureをPSで評価し、VisBuffer writeをfilter |

Software Rasterizationは採用していない。

原資料が挙げる理由:

- Extra Scene Depth Passが必要になる。
- Mobile targetでは`atomic64` supportを前提にしにくい。
- 64-bit VisBufferはBandwidth負荷が高い。

32-bit VisBufferに収めることでMobileのBandwidth制約へ寄せる。

## 8. BindlessなしのDeferred Material Shading（p.14）

MobileではBindlessを前提にできないため、MaterialごとにDraw Callを分ける必要がある。

ただし、MaterialごとにFullscreen shadingすると、多くのPixelがそのMaterialではないため無駄が大きい。

そこでScreenをSmall Tileへ分割し、MaterialごとにTile Listを作る。

```text
VisBuffer
    ↓ materialID
Tile Classification
    ↓
Material-specific Tile List
    ↓
対象TileだけShading
```

Tile内ではVisBufferからMaterial IDを読み、現在処理中Materialと一致したPixelだけMaterial Shadingを実行する。

Geometry visibilityとMaterial shading workloadを分離し、Bindless不足をSchedulingで補う。

## 9. Skinned Mesh（pp.15–16）

Animation中はCluster Boundsが変形するため、Static Mesh用Precomputed Boundsはそのまま使えない。

一方、毎Frame全VertexからBoundsを再計算するのは高cost。

そこでClusterごとに**Main Bone Space Conservative Bounds**を持つ。

Offline:

- Main Bone
- Normal Cone
- Conservative Bounding Box in Main Bone Space

Main BoneはCluster内で最もVertex Weightが大きいBone。

Bounding Boxは全Animation中でClusterが取り得る範囲をMain Bone Spaceでconservativeに包含する。

Runtime:

1. CPUがBone TransformをGPUへ送る。
2. Cluster Culling時、Main Bone TransformでConservative BoundsをMesh Spaceへ変換。
3. 通常のCluster Cullingを実行。
4. Rasterizationでは通常のSkinning計算を使う。

![Skinned Mesh のMain Bone Space対応](./images/nanomesh__skinned_mesh_main_bone_space_ja.svg)

## 10. GI Motivation — Lightmapを使わない理由（p.17）

Seamless RenderingではGeometry precisionが高く、Pixel-level triangleに対してLightmap精度をどこまで上げるかがMemory / Storageへ強く影響する。

そこで原資料では**Fully Dynamic GI**を採用する。

![LightmapとDynamic GIの採用判断](./images/nanomesh__gi_lightmap_vs_dynamic_ja.svg)

## 11. Hierarchical Voxelization / Brick GI（p.18）

SceneをBlockへ分割してVoxelizeし、HierarchicalなBrick dataを使ってfast ray marchingする。

主要Data:

- `BrickTexture`
- `BrickMappingAtlas`
- `BrickVisFacesAlbedoAtlas`
- `BrickVisFacesNormalAtlas`
- `BrickVisFacesLightingAtlas`
- `BrickVisFacesEmissiveAtlas`
- `BrickGroupBitMask`
- `BrickBitMask`

`BrickTexture`はBrickData offset、`BrickMappingAtlas`はVoxelからVisFaceAtlasへのoffsetを保持する。

![Hierarchical Voxel / Brick GIのデータ構造](./images/nanomesh__hierarchical_voxel_brick_gi_ja.svg)

## 12. Brick GI Default Config（p.19）

原資料のdefault configを読みやすく正規化すると次の構成。

```text
BrickVoxelSize = 0.5m

VoxelGroupSize = 2 x 2 x 2
VoxelGroupCellSize = 1m

BrickSize = 8 x 8 x 8 voxels
BrickCellSize = 4 x 4 x 4m

BrickGroupSize = 4 x 4 x 4 bricks
BrickGroupCellSize = 16 x 16 x 16m

BrickGroupBitMask = 32 x 32 x 8 groups
Coverage = 512 x 512 x 128m
```

Hierarchyとしては、

```text
BrickGroup
  → Bricks
    → Voxels
      → VisFace Lighting Data
```

を辿る。

## 13. Brick → VisFace Lighting Lookup（pp.20–21）

Ray Tracing / Ray Marching時は、まず`BrickGroupBitMask`をqueryする。

`uint64` 1回のsamplingでBrickGroup内にvalid brickがあるかを高速判定する。

Readable normalization of source pseudocode:

```text
brickGroupCoord = GetBrickGroup(samplePosition)
brickGroupMask = BrickGroupBitMask[brickGroupCoord]

if brickGroupMask != 0:
    brickCoord = RayMarchValidBrick(brickGroupMask, samplePosition, rayDirection)
    brickIndex = ResolveBrickIndex(brickGroupMask, brickCoord)
    brickTexCoord = BrickIndexToTexCoord(brickIndex)

    brickMask = BrickBitMask[brickTexCoord]

    if brickMask != 0:
        voxelCoord = RayMarchValidVoxel(brickMask, samplePosition, rayDirection)
        opacity = BrickOpacityAtlas[voxelCoord]

        if opacity != 0:
            packedVoxelVisFaceInfo = BrickMappingAtlas[voxelCoord]
            visFaceIndex = UnpackVisFaceInfo(packedVoxelVisFaceInfo)
            lighting = BrickVisFacesLightingAtlas[visFaceIndex]
```

Sourceの説明順では、

1. `BrickGroupBitMask`でvalid Brickの存在を確認。
2. Bitmask + Sample PositionからBrick Indexを求める。
3. `BrickTexture`からBrick data / biasを取得。
4. `BrickBitMask`を使ってBrick内をray marchしvalid voxelを探す。
5. `BrickMappingAtlas`でVisFaceAtlas offsetを取得。
6. `BrickVisFacesLightingAtlas`からLighting Dataを読む。

というFlow。

p.21ではBrickMaskからvalid Brickを取得するpseudocodeを補足している。

## 14. Brick GI vs Lightmap（p.22）

Test condition:

- Scene area: **512 × 512m**
- Objects: **100+**
- Lightmap per object: **1024 × 1024**

| Item | Lightmap | Brick GI |
|---|---:|---:|
| Memory | 160MB以上 | 約30MB |
| GPU Time | lower | 約3ms |

SourceはBrick GIのGPU timeをLightmapよりやや高いとしつつ、Mobile gameで約3msをacceptable latencyとして扱う。

## 15. Brick GI Memory Breakdown（p.23）

Coverageは**512 × 512 × 128m**。

| Texture | Size | Format | Memory |
|---|---|---|---:|
| BrickGroupBitMask | 32 × 64 × 8 | R32_UINT | 64KB |
| BrickTexture | 128 × 128 × 32 | R16G16_UINT | 2MB |
| BrickBitMask | 64 × 256 | R32_UINT | 16KB |
| BrickOpacityAtlas | 512 × 1024 × 8 | R8 | 2MB |
| BrickMappingAtlas | 512 × 1024 × 8 | R32_UINT | 8MB |
| BrickVisFacesAlbedoAtlas | 1024 × 1024 | R32_UINT | 4MB |
| BrickVisFacesNormalAtlas | 1024 × 1024 | R32_UINT | 4MB |
| BrickVisFacesLightingAtlas | 1024 × 1024 | R11G11B10_FLOAT | 4MB |
| BrickVisFacesEmissiveAtlas | 1024 × 1024 | R11G11B10_FLOAT | 4MB |
| **Total** |  |  | **28MB** |

講演本文では約30MBと丸めて説明しており、table totalは28MB。

## 16. Coarse ClusterをGI Voxelizationへ使う（p.24）

Voxelization自体のprecisionには限界があるため、GI voxelizationにHigh-precision Clusterを使う必要はない。

Coarse Clusterの方がRasterization voxelizationしやすく、overall voxelization costを下げられる。

## 17. Direct Lighting / Shadow Optimization（pp.25–26）

Shadow Depth生成でもHigh-precision Clusterが必須ではない。

原資料の比較:

- Detailed geometry: **200+ Draw Calls**
- Coarse geometry: **約100 Draw Calls**
- Visual difference: barely noticeable

![Coarse Clusterを使ったShadow最適化](./images/nanomesh__shadow_coarse_cluster_comparison_ja.svg)

さらに**Shadow Caching**を有効な最適化として挙げる。

ここではMain ViewとShadow Passで同じGeometry precisionを使わず、Pass purposeに応じてCluster granularityを変えている。

## 18. Benefits / Mobile Environment（pp.27–28）

評価軸:

- Quality
- Performance
- Framerate
- Power Consumption
- Package Size
- Production Efficiency

Source resultでは、Mobile retail device上で**80 million triangles**を同時描画しつつ、stable framerate / acceptable power consumptionを維持する。

Production面では、PlatformごとのManual LOD作成を減らし、**LOD0 assetのみを中心に運用**できることをbenefitとして挙げる。

## 19. FPS（p.29）

Mobile FPS graphでは、Seamless Rendering適用後のblue / green lineを示す。

特にBlue curveは**約60 FPS**を維持し、fluctuationが小さいと説明される。

## 20. Device Class比較（p.30）

Sourceの概算:

- High-end Mobile: **約3ms GPU**
- Low-end Mobile（約5年前のDevice）: **約20ms GPU**

同じArchitectureでもDevice classによってCost差が大きいことを前提にする。

## 21. High-end Mobile Profiling — Immortalis-G715（p.31）

Frame Time contributionの内訳:

| Stage | Cost Time |
|---|---:|
| Instance Culling | 0.11ms |
| Cluster Culling | 0.07ms |
| Binning | 0.20ms |
| Rasterization | 0.72ms |
| Material Classify | 0.92ms |
| Material Shading | 0.87ms |
| **Sum** | **約3ms** |

原資料tableのStart Frame TimeはNanoMesh Off 5.32msから、各stageを有効化した最終Material Shading時点で8.21ms。

Primitive countは116.7kで大きく変わらず、Draw Callは89から最終190へ増える。

Culling costは小さく、このSceneではRasterization / Material Classify / Material Shading側が主要Cost。

### IO / Streaming

| Mode | Frame Time | Cost | Memory | Delta Memory |
|---|---:|---:|---:|---:|
| Streaming Off | 6.7ms | - | 623.66MB | - |
| Streaming On | 8.25ms | **1.55ms** | 660.22MB | **+36.56MB** |

原資料はこのIO / Streaming costをacceptableと評価している。

## 22. Low-end Mobile Profiling — 5 Years Ago（p.32）

| Stage | Cost Time |
|---|---:|
| Instance Culling | 1.08ms |
| Cluster Culling | 1.79ms |
| Binning | 3.25ms |
| Rasterization | 2.67ms |
| Material Classify | 3.42ms |
| Material Shading | **7.31ms** |
| **Sum** | **約20ms** |

Low-endではMaterial Shadingが最大Costになる。

つまり、Geometry virtualizationで大量Triangleを扱えるようになっても、Low-endではMaterial workloadがFrame全体を支配する。

## 23. Power Consumption（p.33）

Mobile deviceで**10分間**のPower testを実施。

Source resultではSeamless Rendering（blue）がTraditional Mesh Rendering modeよりsignificantly lower power consumptionを示した。

![Mobile GPU Performance まとめ](./images/nanomesh__mobile_performance_ja.svg)

この結果は講演の特定Scene / Device条件であり、Virtualized Geometry一般の保証値ではない。

## 24. Conclusion / Future Work（pp.34–35）

講演は「research and validation results」であり、まだbeginning / first stepと位置づける。

Future Work:

- Memory Usage Optimization
- Software VRS with Buffer
- IO Optimization
- GI cost reduction
- Ray Tracing support
- Mesh Shader support as mobile hardware evolves
- Bindless Material Shading support

原資料ではGI / related costの**1.5ms**をまだ少し重いと評価している。

講演時点では**Ray Tracingは未対応**。

Mobile hardware capabilitiesの進化に合わせてMesh Shader / Bindless Material Shadingを追加する方針。

## 25. Decision Trail

| Constraint / Problem | Decision | Result / Trade-off |
|---|---|---|
| Platform別にLODを手作業生成したくない | High-precision source + Cluster hierarchy | Production負荷削減。Offline metadata生成が必要 |
| Object単位CullingではLarge Meshの無駄が大きい | Cluster Culling | Triangle work削減。Cluster metadataが増える |
| Fine Triangleを直接ShadeするとQuad Utilizationが悪い | 32-bit Visibility Buffer | Geometry / Shading分離。後段Material schedulingが必要 |
| Mesh Shaderを前提にできない | Traditional raster + GPU-driven cluster selection | Mobile互換性を優先 |
| Bindlessを前提にできない | Material別Tile Classification | Fullscreen per-material shadingを回避。Draw/dispatch管理は残る |
| Software Rasterizationのatomic64 / bandwidthが重い | 32-bit hardware raster VisBuffer | Simpler / lower bandwidth path |
| Skinned Cluster BoundsがAnimationで変化 | Main Bone Space Conservative Bounds | 全Vertex bounds再計算を回避。Conservativeになる |
| High-density geometryでLightmap Memoryが重い | Hierarchical Brick GI | 160MB+ → 約30MB級。GPU約3msを支払う |
| GI voxelizationにFull-detailは不要 | Coarse Cluster voxelization | Voxelization cost削減 |
| ShadowにFull-detailは不要 | Coarse Cluster + Shadow Cache | 200+ → 約100 Draw Call例 |
| Low-endでGeometryよりMaterialが重い | Material scheduling / future Bindless | Geometry最適化だけではFrame全体を解決できない |

## 26. 情報境界

- Primary Source: Google Drive `AdavanceRealtimeRendering_NanoMesh0810.pdf`、36 pages。
- Sourceの説明・数値・Code roleを基準にし、Unity / Unreal固有の実装へ勝手に置き換えていない。
- “Nanite-like”は原資料の比較であり、UE5 Naniteと同一Feature set / implementationという意味ではない。
- 80 million triangles、160MB / 30MB、28MB breakdown、約3ms / 約20ms、各Pass ms、IO 1.55ms / +36.56MBはSourceの特定Test条件。
- MobileでMesh Shader / Bindlessが永久に使えないという意味ではなく、講演時点のtarget device制約。
- p.36はThanks / contactのみでunique technical informationがないためPreservation Mapでは`omitted-with-reason`。
