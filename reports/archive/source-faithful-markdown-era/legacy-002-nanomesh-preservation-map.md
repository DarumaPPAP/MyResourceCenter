# Legacy #002 NanoMesh - Source Preservation Map

> Source: `AdavanceRealtimeRendering_NanoMesh0810.pdf`  
> Google Drive ID: `1obT-tA734X8LlgmAzc6bok_QvMUsKv-c`  
> Source pages: **36**  
> Review date: 2026-08-15  
> Protocol: `docs/SOURCE_FAITHFUL_REBUILD_PROTOCOL.md`

## Source review result

- Google DriveのPrimary Sourceを取得し、36ページすべてをpage-by-pageでReviewした。
- PDFはPowerPoint由来・非暗号化。本文text layerとslide visualの両方を確認した。
- Existing Markdownは主要技術を保持していたが、Brick GIの設定値 / pseudocode / memory breakdown、High-end / Low-end profiling表、IO Streaming値などがSource-faithful基準では不足していた。
- Technical slideは削除せず、visual-only factは本文または既存reconstructed figureで保持する。

## Preservation summary

| State | Count |
|---|---:|
| `normalized` | 28 |
| `merged-with-adjacent` | 3 |
| `visual-preserved` | 4 |
| `omitted-with-reason` | 1 |
| `unreadable` | 0 |
| **Total** | **36** |

`omitted-with-reason`はp.36のclosing / contact slideのみ。Technical informationのあるpageはすべて保持する。

## Page-by-page map

| Page | Source unit | State | Destination cluster | Representation / note |
|---:|---|---|---|---|
| 1 | SEAMLESS RENDERING ON MOBILE / Shun Gao | `normalized` | Session context | Speaker / Tencent Games / title retained. |
| 2 | Motivation | `normalized` | Motivation | Platform-specific manual mesh tailoring削減、quality、no visual jumps / loading lagを保持。 |
| 3 | 80 million triangles demo | `normalized` | Motivation / target | 80M triangles、projection area / camera distanceによるcluster granularityを保持。 |
| 4 | Current technology landscape | `normalized` | Mobile constraints | Mesh Shader / Bindless不足、Bandwidth / IO / tile-based GPU制約を保持。 |
| 5 | Methodology divider | `merged-with-adjacent` | Mobile constraints | “Keep everything simple and go with a light pack”の方針を次Sectionへ統合。 |
| 6 | Cluster-based Rendering | `normalized` | Background | Cluster culling、8-bit index、on-demand loadingを保持。 |
| 7 | Visibility Buffer | `normalized` | Background | Fine triangleでQuad Utilization向上、32-bit overheadを保持。 |
| 8 | References / background talks | `normalized` | Background / references | Drobot / Brian Karis / Wolfgang Engel / Sebastian / John Hableのcontextを保持。 |
| 9 | Render Pipeline | `visual-preserved` | Pipeline architecture | Offline + runtime streaming/culling/rasterization/shadingのpipeline diagramを既存reconstructionで保持。 |
| 10 | Redesign mesh expression format | `normalized` | Offline cluster hierarchy | Cluster generation/recombine、merge coefficient、128 triangles、bbox / normal coneを保持。 |
| 11 | Streaming and culling | `normalized` | Runtime streaming | Coarsest cluster start、GPU selectionによるon-demand loadを保持。 |
| 12 | Delegate culling and LOD selection to GPU | `normalized` | GPU culling | HZB instance cull、frustum/occlusion/normal cone、LOD error + distance curveを保持。 |
| 13 | Render visible clusters to VisBuffer | `normalized` | Visibility rasterization | Static / skinned / masked categories、32-bit VisBuffer、software raster不採用理由を保持。 |
| 14 | Deferred material shading | `normalized` | Material shading | Bindlessなし、material別tile list、materialID compareによる限定shadingを保持。 |
| 15 | Additional: Skinned Mesh | `normalized` | Skinned mesh | Dynamic bounds問題とMain Bone Space approachを保持。 |
| 16 | Skinned Mesh details | `visual-preserved` | Skinned mesh | Main bone / normal cone / conservative bbox / runtime transform flowを既存figure + textで保持。 |
| 17 | Additional: GI for Seamless Rendering | `normalized` | GI motivation | Lightmap precision / memory問題からFully Dynamic GI採用へ至るcontextを保持。 |
| 18 | Hierarchical Voxelization Global Illumination | `visual-preserved` | Brick GI architecture | BrickTexture / BrickMappingAtlas / VisFaceAtlas hierarchyを既存figure + textで保持。 |
| 19 | Default config variables | `normalized` | Brick GI config | 0.5m voxel、2³ voxel group、8³ brick、4³ brickgroup、512×512×128m coverage等を保持。 |
| 20 | Brick → VisFace lighting lookup pseudocode | `normalized` | Brick GI traversal | uint64 BrickGroupBitMask → Brick → voxel → BrickMappingAtlas → VisFaceAtlasのlookup手順を保持。 |
| 21 | Valid brick from brickmask pseudocode | `normalized` | Brick GI traversal | BrickMaskからvalid brickを選ぶpseudocode roleを保持。 |
| 22 | BrickGI vs Lightmap | `normalized` | GI comparison | 512×512m、100+ objects、1024² lightmaps、160MB+ vs 30MB、BrickGI約3msを保持。 |
| 23 | Brick GI memory breakdown | `normalized` | GI memory | 512×512×128m coverage、各texture size/format/memory、Total 28MBをtable化。 |
| 24 | Coarse cluster voxelization | `normalized` | GI optimization | High precision cluster不要、coarse clusterがraster voxelizationに向く説明を保持。 |
| 25 | Shadow coarse cluster | `normalized` | Shadow optimization | 200+ drawcalls vs ~100 drawcalls、visual差小を保持。 |
| 26 | Shadow quality comparison | `visual-preserved` | Shadow optimization | 200 vs 100 drawcall visual comparisonとshadow cachingを既存figure + textで保持。 |
| 27 | Benefits divider | `merged-with-adjacent` | Results | Quality / performance / framerate / power / package / production efficiencyへ統合。 |
| 28 | Test on mobile environment | `normalized` | Benefits | 80M triangles、stable FPS/power、package size、LOD0-only productionを保持。 |
| 29 | FPS on mobile | `normalized` | Performance | Blue/green lines、blue約60fpsで変動小を保持。 |
| 30 | Profiling across device classes | `normalized` | Performance | High-end約3ms / 5-year-old low-end約20msを保持。 |
| 31 | High-end Immortalis-G715 profile | `normalized` | Performance | 0.11/0.07/0.20/0.72/0.92/0.87ms、IO 1.55ms、+36.56MBを保持。 |
| 32 | Low-end / 5 years ago profile | `normalized` | Performance | 1.08/1.79/3.25/2.67/3.42/7.31ms、material shading支配を保持。 |
| 33 | Power on mobile | `normalized` | Power | 10-minute test、Seamless Renderingの消費電力がtraditional mesh modeより低いSource resultを保持。 |
| 34 | Conclusion divider | `merged-with-adjacent` | Conclusion / future work | “beginning / first step”をFuture Workへ統合。 |
| 35 | In the Future | `normalized` | Future work | Memory / software VRS / IO / GI 1.5ms / Ray Tracing未対応 / Mesh Shader / Bindless future supportを保持。 |
| 36 | Thanks / contact | `omitted-with-reason` | Closing | Unique technical informationなし。 |

## Gate notes

- `SRC`: CLOSED — Primary PDF 36 pages acquired and reviewed.
- `MAP`: CLOSED — 36 / 36 Source Units accounted.
- `TXT`: candidate ready; missing numeric/code detail identified for canonical Markdown update.
- `VIS`: four visual-first slides explicitly represented; existing reconstructed figures are retained where they preserve source-specific structure.
- No source unit is `unreadable`.
