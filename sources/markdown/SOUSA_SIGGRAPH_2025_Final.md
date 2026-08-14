# FAST AS HELL — idTech 8 Global Illumination

<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
source_format: PPTX
source_scope: full_pptx_text_and_speaker_notes
coverage_status: complete
language: ja
source_id: 1caexXCgoO1zDddHUl8bPsrsr5LNdIYa5
document_id: DOC-7AC1381980A0
-->

## この資料で分かること

- idTech 7のPath-Traced Lightmap中心GIが、*DOOM: The Dark Ages*級のLevel ScaleとProduction iterationでなぜ成立しなくなったか。
- idTech 8がHardware Ray Tracingを「Final Pixelを毎回shadeする仕組み」ではなく、**World Visibilityを取得するTool**として使う理由。
- Cascaded Light Grid / World Radiance Cache / Cascaded & Local Irradiance Volumes / Final Gatherをどう分離し、少数Rayの結果を階層的に再利用するか。
- Visibility Hitを128-bit packetとして保持し、Material / Lightingを後段のRadiance Cache更新へ集約する設計。
- 16³×6 Cascaded Irradiance VolumeとLocal Volumeをinterleave更新し、64 / 32 / 16 raysをPlatform / Qualityで切り替える方法。
- Final Gatherを「1 ray / pixel + cache lookup中心」にして、Denoise / Upscaleまで含めたGI全体を60 Hz向けBudgetへ収める考え方。
- Series S / Series X / PS5 / PS5 Pro / PCで同じ基本構造を維持しつつ、Async Compute・Resolution・Ray Count・Cascade DensityでScaleするProduction設計。

## Sourceの位置づけ

Primary SourceはSIGGRAPH 2025 *Advances in Real-Time Rendering in Games* のTiago Sousaによる`SOUSA_SIGGRAPH_2025_Final.pptx`。Google Drive上のPPTX本文とSpeaker NotesをReviewした。

講演はidTech 8のGlobal Illuminationを、研究アルゴリズム単体ではなく**Production Pipelineとして成立させたDecision Trail**を説明している。Early iterationは*Indiana Jones and the Great Circle*、より新しいiterationは*DOOM: The Dark Ages*で使われたとSourceは説明する。

最重要Requirementは`Performance > all else`であり、Low SpecはXbox Series S級のRT-capable hardware。全Platformで安定60 Hz以上を狙うこと、Pre-processingを減らしArt iterationを速くすること、より大きいLevelへScaleすることが同時要求だった。

## Failure — idTech 7のPrecomputed GIはLevel ScaleとIterationに耐えない

idTech 7ではStatic Opaque GeometryをPath-Traced Lightmapで処理していた。

主なPreprocessは次の通り。

- Unique UV unwrap
- BVH generation
- Lightmap LOD
- In-house cloud bake
- Per-texel raster / path trace / irradiance cache
- 2-band SH encode
- Platform差に備えた複数EncodingのNetwork保存

Lighting / Geometry / Quality Setting / Walkable Areaなどを変更するとRe-bakeが必要になる。

DOOM Eternal規模ではSourceが次のProduction値を示す。

| 項目 | Source例 |
|---|---:|
| Final quality bake | 約4〜10 h / level |
| 全map turnaround | 約4日 |
| Compressed lightmap | 約500 MB / level |
| Uncompressed | 約5 GB / level |
| Network storage | 約1.4 TB |

大きいMapでは40 h級まで伸び、最終的にはLightmap Resolutionを`1/2 × 1/2`へ下げ、Bake / Disk / Network / Memoryを約4倍削減していた。

一方、*DOOM: The Dark Ages*はSourceの最終統計として、walkable surfaceの合計が約5000 km²、DOOM Eternal比でLevelが4〜10倍、Single-player base level数が13から22へ増えたとされる。

旧PipelineをそのままScaleする概算は、最大側で40〜100 h / level、全体Disk約44〜110 GB、Network Storage約9.5〜24 TB、全map turnaround約27〜68日。Machine数を増やすだけでは、Re-bake dependencyや複数Systemの壊れやすさまでは解決しない。

ここがidTech 8 GIの出発点である。

## Decision — Hardware RTを「Visibility Tool」として使う

idTech 8はHardware RTを大量RayによるFull Path Tracingへ直結させず、**Visibility / Queryの取得へ寄せる**。

Ray Hit時点では高価なMaterial / Lightingを毎回実行しない。まずHit情報を保存し、その結果をWorld-space CacheとIrradiance Volumeへ集約する。

![idTech 8 GI Frame Pipeline](./images/idtech8_gi__011_ja.svg)

*図: 原資料のFrame GI Pipelineを基に、日本語のArchitecture Figureへ再構成。*

Frameの大きな流れは次の通り。

1. Cascaded Light Gridを更新する。
2. Irradiance ProbeからWorld VisibilityをSamplingする。
3. HitをWorld Radiance Cacheへ登録し、Active Entryだけをshadeする。
4. Radiance Cache結果からCascaded / Local Irradiance Volumesを更新する。
5. Final GatherでScreen-space / Radiance Cache / Irradiance Volumeをlookupする。
6. Spatial Denoiseを行う。
7. Upscale + Temporal Filterを行う。
8. Transparency向けにはFroxel Irradiance Volumeへ同じ仕事を再利用する。

重要なのは、**Visibility、Shading、Temporal / Spatial Reuse、Final Reconstructionを別Stageに分けている**こと。

## Cascaded Light Grid — RT Hit地点からLighting Candidateを引く

Raster向けTile / Cluster BinningはCamera Frustumへ強く依存するため、World-spaceのRT Hit位置からそのまま使いにくい。そこでDOOM Eternal RT Updateから導入したCascaded Light GridをidTech 8でも使う。

Source例は以下。

- `16 × 16 × 16` cells
- 8 cascades / exponential distribution
- First cascade: 32 m bounds
- First cascadeでは約2 m cube / cell
- Max 64 IDs / cell
- ID type: Light / Reflection Probe / Decal
- VRAM: 約30 MB

BuildはAsync Computeの1 dispatchで行い、Coarse → DetailedのHierarchical Gatherを使う。

1. CPU markupでCascadeに完全に存在しないItemをBitmask除外する。
2. Coarse CellでItem OBB vs Cell AABBを判定する。
3. Group Shared MemoryのFlat Bit ArrayへCandidateを集める。
4. Fine CellでCandidateだけ再判定する。
5. Final IDsを書き出す。

Sourceの測定例では約`0.2 ms consoles / 0.1 ms PC`。遠方CascadeほどCellが大きくなりOverdrawが増えるため、Cascade ResolutionとのTrade-offがある。Sourceでは16³をMemory / PerformanceのSweet Spotとしている。

## World Sampling — 最初に取得するのはVisibilityだけ

Cascaded Irradiance VolumesとLocal Irradiance VolumesのProbeからVisibility RayをTraceする。

Source構成は次の通り。

| 項目 | Source構成 |
|---|---|
| Cascaded volume | `16 × 16 × 16 × 6 cascades` |
| Local volume | `10 × 10 × 10` |
| Lower-spec cascade | `12 × 12 × 12` |
| Update cadence | 1 cascade + 1 local volume / frame |
| Visibility rays | 64 / 32 / 16 rays / probe update |

ここでは**Visibilityだけ**を取得する。

HitしたRayは128-bit Packetへ圧縮して後段へ渡す。

```text
uint packedVbuffer0; // SBT index + primitiveID part
uint packedVbuffer1; // instance index + primitiveID part
uint barycentrics;
float hitDistance;
```

Source上のbit allocation例では、`packedVbuffer0`に23-bit SBT Index + 9-bit Primitive ID、`packedVbuffer1`に24-bit Instance Index + 8-bit Primitive ID partを持たせている。

この分離によりRay Queryの段階では「どこに当たったか」をCompactに記録し、Material復元とLightingは後でまとめて処理できる。

## World Radiance Cache — Ray HitをSpatial Hashへ変換する

World Radiance CacheはSpatial Hashingを使った1D Cacheである。

![World Radiance Cache](./images/idtech8_gi__019_ja.svg)

*図: Visibility Hit → Quantize → GPU Hash → Shade → Reuseの流れをSourceに基づいて再構成。*

Source例では、World Positionを約25 cm³ CellへQuantizeし、Camera Distanceに応じたLODを加えてHashする。Cache Memoryは約14 MB。

Hash Collisionは次のEntryへLinear Searchして処理する。Active CellはShader / Dispatch IndexごとのCounter / Listへ登録し、後段のIndirect Dispatchへつなぐ。

Active EntryのShadingでは、Packed HitからTriangle / Barycentric / Materialを復元し、Cascaded Light GridとBindless Resourceを使ってRaster側と近いLighting Loopを実行する。

Sourceでは、

- Shader typeは10未満程度
- Async Indirect Dispatch / shader type
- 約20k Cache Entriesをframeごとに更新
- ResultをN frames再利用
- Previous-frame Irradiance VolumeをMultiple Bounceへ利用

という構成が示される。

つまり高価なMaterial + Lightingを「各Rayが当たるたびに毎回行う」のではなく、**Spatial Cache Entry単位の仕事へ集約する**。

## Irradiance Volumes — Cache結果を低頻度なLighting Fieldへ落とす

ProbeはWorld Radiance CacheからRadianceを回収し、Irradianceへ変換してVolumeへ保存する。

![Irradiance Volume Update](./images/idtech8_gi__020_ja.svg)

*図: Probe VisibilityとShadingを分離し、Radiance CacheからIrradiance Atlasへ集約するProcess。*

更新対象はCurrent Frameの1 Cascade + 1 Local Volume。Sourceでは8×8 Thread Groupを用い、Cache ResultをGroup Shared Memoryへ集め、Previous FrameとBlendする。

Storage例は次の通り。

- Octahedral Environment Mapping
- `RGB9E5` color
- `RG16F` visibility
- Atlas: `2560 × 1585`
- 8×8 tile（Border込み10×10）
- 約64 MB
- Lower spec: 約30 MB
- Update cost例: 約0.08 ms

ここでも重要なのは、ProbeごとにMaterial / Lightingを再計算せず、Radiance Cacheを参照して仕事を再利用すること。

## Final Gather — 1 ray / pixelでも「Shadeしない」

Final GatherはCosine-weightedな1 Ray / Pixelを使う。Quality Settingにより`1/2 × 1/2`または`1/4 × 1/4` Resolutionで処理する。

ただしSourceが強調するのは、Final Gatherでは**0 shading、cache lookupのみ**という点である。

Lookupは概念的に近い情報から順に行う。

1. Screen-space cache
2. World Radiance Cache
3. Cascaded / Local Irradiance Volume fallback

この構成によってFinal Gatherは「新しくLightingを解くStage」ではなく、「すでに蓄積したRadiance / Irradianceを最終Pixelへ再構成するStage」になる。

OutputはDirectional Detailを残すため2-band SHとして保持し、その後Spatial DenoiseとUpscale / Temporal Filterへ送る。

## Denoise / Upscale — GI内部でもSpatialとTemporalを役割分担する

Spatial DenoiseはFinal Gather ResolutionでSeparable Bilateral Gaussianを使い、Normal / Depth / Ray Hit Distance DeltaをWeightへ使う。

UpscaleはBilateralなReconstructionとTemporal Filterを組み合わせる。SourceではColor Encodingについて`RGB9E5`を好むCaseも説明され、Platformによって`R11G11B10F`のColor Shift / Bandingを問題視している。

ここもSource Factとしては特定PipelineのProduction Choiceであり、すべてのGI Pipelineへの一般的なFormat推奨ではない。

## Indirect Specular / Transparency — Diffuse GIと完全に同じ解法へ無理に統一しない

idTech 8の「Simplify / Unify」は、すべてを1 Algorithmへ押し込むことではない。

Indirect SpecularではReflection Probeを残しつつ、SSRを優先してMissだけRTへ送る構成が使われる。ConsoleでRT SpecularをPerformance理由からDisableしたCaseもSourceに含まれる。

TransparencyではVolumetric FogのFroxelへ2-band SH Irradiance Volumeを保存し、Particle / Glass等で再利用する。Opaque GIで行ったLookup WorkをTransparencyごとに繰り返さない。

この設計は「Diffuse / Specular / Transparencyを同一Algorithmにする」より、**Visibility / Cache / Lighting Dataを共有できるところで共有する**方向の統合である。

## High-frequency Detail — GI Cacheに入らない情報をDirectional Occlusionで補う

SourceはBLAS / GI CacheへScene Detailをすべて保持しているわけではないことも明示する。

その不足をScreen-space Directional Occlusionで補完し、POM、per-light Contact Shadow、Specular Occlusionなどを組み合わせる。

低周波GI Fieldだけで最終Surface Detailまで解こうとせず、**低周波Lightingと高周波Visibility Detailを合成する**のがProduction上の境界である。

## Shipping Performance — Serial CostではなくAsync後の実効Costを見る

![idTech 8 GI Shipping Performance](./images/idtech8_gi__031_ja.svg)

*図: SourceのShipping Hotspot PerformanceをPlatform別に再構成。*

SourceのShipping Hotspot例では次のTotalが示される。

| Platform / Resolution | Serial Total | Async Effective |
|---|---:|---:|
| Xbox Series S / 900p | 約2.11 ms | **約1.71 ms** |
| Xbox Series X / 1440p | 約1.90 ms | **約1.40 ms** |
| PS5 / 1440p | 約2.05 ms | **約1.55 ms** |
| PS5 Pro / 1800p | 約1.923 ms | **約1.82 ms** |
| PC / 4K | 約1.70 ms | N/A |

SourceではAsync ComputeでSeries X / PS5は約0.5 ms、Series Sは約0.4 ms隠せたと説明する。PS5 Proでは対象Async Dispatch自体が速く、隠せる量は小さい。

これらは講演内の特定Hotspot / Captureに対する値であり、別Scene・別GPU・別Settingsへそのまま保証できる性能値ではない。

## Production Result — HoursからMillisecondsへIteration単位を変える

SourceのResultは単なるGPU ms短縮だけではない。

- Baked GI DataのDisk Spaceを`0`へする。
- ArtへInstant Feedbackを返す。
- Precompute dependencyを減らす。
- Static / Dynamic / Transparency間のLighting Data reuseを増やす。
- Level Size増加へBake Timeを比例させない。
- Multi-system dependencyとStale Bake failureを減らす。

idTech 8 GIの中心的な成果は、Lightmap Bakeを高速化したことではなく、**Production Feedback Loopから大規模Bakeそのものを外したこと**にある。

## Decision Trail

| 問題 | 直接の対策 | 次に発生する課題 | 最終的な構成 |
|---|---|---|---|
| idTech 7 LightmapがLevel Scaleで破綻 | Real-time GIへ移行 | RT Rayを大量には投げられない | RTをVisibility Toolとして限定 |
| RT HitごとのShadingが高価 | Hit Dataを128-bit Packet化 | Material / Lightingをどこで解くか | World Radiance Cacheへ集約 |
| World-spaceでLight Candidateが必要 | Cascaded Light Grid | Far cascadeのoverdraw | Cascade densityをBudget化 |
| Radianceを毎Pixelで再計算できない | Spatial Hash Cache | Low-frequency Fieldが必要 | Irradiance Volumeへ再投影 |
| VolumeだけではPixel Detailが足りない | Final Gather | Noise / Low Resolution | Denoise + Upscale + Temporal |
| Transparencyで同じGI lookupを繰り返す | Froxel Irradiance Volume | Data Pathの増加 | Existing Lighting Workを共有 |
| GIだけでHigh-frequency Visibilityが足りない | Directional Occlusion | Extra screen-space cost | Low-frequency GIと別Layerで合成 |

## 実装を読むときの重要な分離

このSourceから読み取るべき境界は次の4つ。

### 1. VisibilityとShadingを分離する

Ray QueryはHit Packetを作る。Material / LightingはRadiance Cache更新でまとめて実行する。

### 2. Spatial ReuseとTemporal Reuseを分けて考える

Radiance CacheはWorld-space Spatial Reuse、Irradiance VolumeはよりLow-frequencyなSpatial Field、Previous Frame BlendはTemporal Reuseを担当する。

### 3. Update RateをData Frequencyへ合わせる

すべてを毎Frame・全Cell更新しない。Cascade / Local VolumeをInterleaveし、Ray CountもPlatform Tierで変える。

### 4. Final GatherをSolverに戻さない

Final Gatherで再び高価なShadingを始めると、前段Cacheの意味が消える。SourceではFinal GatherをCache Lookup中心へ限定する。

## 情報境界

- 本NoteはGoogle Drive上の`SOUSA_SIGGRAPH_2025_Final.pptx`本文とSpeaker NotesをPrimary Sourceとする。
- `5000 km²`、4〜10倍Level、22 vs 13 LevelなどはSourceが示す*DOOM: The Dark Ages*のProduction Statisticsであり、一般的なAAA Level規模ではない。
- idTech 7をそのままScaleした44〜110 GB / 9.5〜24 TB / 27〜68日等はSource内のRough Estimateであり、実測Shipping Dataと混同しない。
- `16³×8` Light Grid、`16³×6` Irradiance Volume、64 / 32 / 16 rays、14 MB Radiance Cache、64 / 30 MB Irradiance StorageなどはidTech 8のSource構成値であり、他Engineの最適値ではない。
- Shipping PerformanceはSourceの特定Hotspot / Platform / Resolution条件。別Workloadへ同じmsを保証しない。
- RT Specular、Reflection Probe、Froxel Irradiance、Directional OcclusionはSourceで説明されたComplementary Pathであり、Diffuse GIのCore Pipelineと同一Algorithmとして扱わない。
- Unity / Unreal / 他Engineへの移植手順や推奨値はSourceに含まれないため、本Noteでは追加しない。
