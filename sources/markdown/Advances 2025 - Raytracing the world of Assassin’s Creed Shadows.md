# Ray Tracing the World of Assassin’s Creed Shadows

<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
tags: RayTracing, RTGI, DiffuseGI, SpecularGI, ProbeVolume, GPUDriven, SceneDescription, Denoising, LightLeaks, PlatformScalability, Ubisoft
level: production / implementation / scalability
engine: Anvil / Assassin’s Creed Shadows
source_format: PDF
language: ja (technical identifiers preserved in English)
source_scope: Advances 2025 - Raytracing the world of Assassin's Creed Shadows.pdf, 141 pages, SIGGRAPH 2025 Advances in Real-Time Rendering in Games
coverage_status: full_primary_pdf
-->

> **Knowledge Note V2**: Ubisoft Montréal / Anvil Rendering Teamによる『Assassin’s Creed Shadows』RTGI講演を、Scene Description・Probe Volume・Per-pixel Diffuse・Specular GIだけでなく、Alpha-tested vegetation、Thin Translucency、Light Leak、Occlusion、Noise、Platform Performance、Production limitationまで追える形に再構成した日本語技術資料です。

## この資料で分かること

- 256 km²級のSystemic Open Worldで、11 Time-of-Day keyframes、14 Weather states、4 Seasonsを扱うとOffline Bakeがどうスケールしなくなるか。
- Baked GIとRTGIを同一製品内でPlatform / Quality modeに応じて使い分けるScalability設計。
- Raster Sceneより意図的に粗いRT Scene Descriptionを作り、Low LOD・Geometry culling・Unified RT materialでThroughputを優先する理由。
- Camera-following 5-cascade Probe Volume（10K+ probes）を、GBuffer cache / lighting-only update / quarter-resolution updateでtime-sliceする方法。
- Per-pixel Diffuse GIでScreen Trace→World BVH Trace→Hit/Miss Lighting→SH encode→Denoise→Bilateral UpscaleするPipeline。
- Specular GIを開発3か月、実装2か月＋QA 1か月という制約下で、Diffuse Pipelineを流用しながらQuality側へspecializeしたDecision。
- Dense vegetationのAlpha-test any-hit costに対して、Texture reference / limited any-hit / dithering / opaque approximationを比較した結果。
- Thin TranslucencyでFront/Back faceを確率選択しPDF補正する方法。
- Probe interpolation由来のIndoor/Outdoor Light Leakへ、Secondary Shadow Map、Probe offset、Visibility weighting、Indoor Volume、Probe AOを重ねる方法。
- Probe AO + RTAO + GTAOという複数Occlusion layerを組み合わせる理由。
- Short Ray + Radiance Cache fallbackがPerformance / Temporal stabilityを改善する一方、High-frequency detailを失うTrade-off。
- Typical urban sceneのBVH Memory、Probe Memory、PS5/PS5 Pro/Xbox/RTX 4070のProbe Update / Diffuse GI / Specular GI timings。
- Shipping two GI systems、Manual RT material simplification、BVH欠落、2D Motion Vector、Uniform Probe GridといったProduction limitation。

## 原資料カバレッジ

| Source範囲 | 主題 | 本文Section |
|---|---|---|
| pp.3-9 | World dynamism、Bake scaling、Platform scalability、Talk structure | Problem / Requirements / Platform Architecture |
| pp.10-26 | Algorithm overview、secondary ray、Probe radiance/irradiance cache | RTGI overview |
| pp.27-34 | Coarse Ray Tracing Scene Description、Geometry / Material baking / BVH update | RT Scene Description |
| pp.35-52 | 5-cascade Probe Volume、Selection、GBuffer、Relighting、Convolution、Relocation | Probe Data / Update Pipeline |
| pp.53-63 | Quarter-res Diffuse GI、Screen/World tracing、SH encode、Denoising、Upscale | Per-pixel Diffuse GI |
| pp.64-79 | Specular development constraint、GGX sampling、Alpha-test fallback、Far Cubemap、Demodulation、Firefly removal | Specular GI / Decision / Failure |
| pp.80-89 | Alpha-tested Material reference / limited any-hit / dithering / opaque approximation | Vegetation Alpha-test Trade-off |
| pp.90-95 | Thin Translucency、Front/Back lighting、probabilistic ray selection | Translucency |
| pp.96-110 | Direct/Indirect Light Leak、Secondary Shadow Map、Probe filtering、Indoor Volume、Probe AO | Light Leak Mitigation |
| pp.111-118 | Probe AO / RTAO / GTAO composite | Occlusion |
| pp.119-124 | Material-aware denoise、Short Ray fallback、Disocclusion、Vegetation temporal tuning | Noise / Denoising Failure |
| pp.125-131 | BVH statistics、Probe memory、Probe/Diffuse/Specular GPU timings | Performance |
| pp.132-134 | Implementation limitation、Algorithm limitation、Future Work | Production Constraints / Future |
| pp.136-140 | Baked GI / RTGI / Specular visual result | Final result context |

## 情報境界

- **Primary Source**: Google Driveの141ページPDFをraw取得し、全ページのtext layerを確認した。
- 講演はAnvilのProduction implementation。Snowdrop / NRD / DDGI等の先行技術に言及するが、本Noteでは講演内で説明された利用方法だけをSource Factとして扱う。
- Performanceは講演記載の特定Platform / Internal Resolution / Quality mode / Probe budgetを前提とする。一般的な「PS5でRTGIはX ms」という値へ拡張しない。
- Xbox Series SでRTGIがShippingしていない理由について、SourceはAC Shadows時点のMemory constraintをFuture Workで述べている。将来Title / SDK / Driverでも同じ制約が続くとは扱わない。
- RT materialはRaster materialを忠実に再現していない。Low LOD / simplified material / culled geometryを意図的に使うため、Raster SceneとBVH Sceneの差そのものがAlgorithm上のFailure sourceになる。
- Unity / Unreal Engineへ移植する具体APIはSource外。ここではAnvilでのArchitecture / trade-offを保持する。

## 1. Problem - Open WorldのLighting variationがBakeを破綻させる

`Assassin's Creed Shadows`は大規模Open Worldに加えて、Source上:

- Time of Day: **11 key frames** + dynamic transitions
- Weather: **14 unique states** + dynamic transitions
- Seasons: **4 seasons**

を持つ。

Uniform Probe Distributionを過去Titleから単純拡張したSource表:

| Title / Model | Area | Probe distance | Baked keyframes | Bake time | Physical disc size |
|---|---:|---:|---:|---:|---:|
| AC Unity | 4 km² | 0.5 m | 4 | 4 days | - |
| AC Syndicate | 6 km² | 1 m | 9 | 3 days | 9 GB |
| AC Origins* | 256 km² | 1 m | 11 | 156 days | 468 GB |
| AC Shadows* uniform extrapolation | 256 km² | 1 m | 44 | 624 days | ~1.9 TB |
| AC Shadows shipped baked solution | 256 km² | 0.5-2 m | 33 | 5 days | 約10 GB |

`*`はSource上のUniform distribution extrapolation。

ShadowsのBaked版でもSparse / variable spacingで大幅に削減しているが、Spring / Summer GIを統合するような妥協が必要だった。

RTGIは単なる「高品質Mode」ではなく、**World dynamismをBake data explosionから切り離す**ためのArchitecture changeでもある。

## 2. Platform Scalability - BakedとRTを両方Shippingする

SourceはPlatform / Quality modeに応じて、Diffuse GIではBaked Diffuse / Ray Traced Diffuse、Specular GIではDynamic Global Cubemap / Relightable Local Cubemap / SSR / Ray Traced Specularを組み合わせる。

Xbox Series S、Series X / PS5 Performance、Series X / PS5 Quality、PS5 Pro Performance / QualityでFeature tierが異なる。

重要なのは、**RTGI導入時点でもBaked GIを捨てていない**こと。Low platformを維持できる一方、後述する「2 GI systemsを同時にProduction supportするcost」を背負う。

## 3. Decision - RT SceneはRaster Sceneより正確でなくてよい

RT Scene Descriptionの方針はSourceで明確に **Speed over precision** とされる。

![Coarse Ray Tracing Scene Description（page 28）](./images/ac_shadows__028_ja.svg)

*図: Coarse Ray Tracing Scene Description（page 28） — **原資料の技術内容を基に日本語で再構成***

Geometry:

- Low LODを積極利用
- Vertex animation / Skinningなし
- Moving vegetationなし
- Small vegetation / clutterを強くcull
- TerrainはCamera周辺Patchをdynamic load
- Culling distanceはDistanceだけでなくSolid Angleも利用

Primary raster imageと同じGeometryをRTへ入れず、**Indirect Lightingに必要なVisibilityの近似**としてBVHを作る。

## 4. Technical Detail - Per-triangle DataをPre-bakeする

Ray Hit後にIndex Buffer→3 Vertex→Normal / UVと辿るより、Triangle dataを直接Fetchできるようpre-bakeする。

Source例:

- Face Normal: 32 bits
- UV vertices: 3 × 32 bits（各UVは16+16 bit）

概ね4×32bit fetchでHit shadingに必要なTriangle dataを得る。RT traversal後のMemory indirectionを減らし、Geometry fidelityよりHit throughputを優先する。

## 5. Unified RT Material - Raster Shader diversityを持ち込まない

Raster側ではMaterialごとに独自Shaderを持てるが、RT側はUnified representationへ落とす。

Material access:

```text
instanceDataID = ray.CommittedInstanceID + ray.CommittedGeometryIndex
materialID     = instanceData[instanceDataID]
```

保存する情報:

- PBR constant attributes
- Albedo / Alpha bindless texture
- Complex materialのBaked atlas
- Terrain world-space texture atlas
- Season LUT

Inline Ray Tracingを使いやすくし、Complex shader graphをHit shaderで再実行しない。

## 6. Opaque / Alpha-test / Vegetation Material Baking

OpaqueはTexture平均値をPBR constantへ変換。Complex tri-planar等はTexture AtlasへBakeしてから平均化する。

Alpha-testはAlpha-weighted averageを使い、Mesh TriangleをAlpha TextureへRasterizeしてMesh全体のAverage opacityも計算。このOpacityはRandom opaque hit selectionやOpaque geometry approximationへ利用する。

VegetationはSeason対応としてColor LUTと2-channel Alpha Textureを使用し、Leaves fallen / leaves presentをSeasonで切り替える。

## 7. BVH Runtime Update

毎Frame:

1. Streamingに応じInstance add/remove
2. Dynamic object Transform更新
3. Camera周辺Terrain patch更新
4. Distance + Solid AngleでInstance culling
5. 大量Instance cullingをtime-slice
6. TLASをAsync Queueでrebuild

Full Scene cullingはSource上1秒未満で一巡。Large Open World Streamingへ合わせ、BVH contentsそのものを動的に変える。

## 8. Probe Volume Architecture

Camera追従のCascaded 3D Uniform Grid。

![Probe data / texture atlas 構成（page 37）](./images/ac_shadows__037_ja.svg)

*図: Probe data / texture atlas 構成（page 37） — **原資料の技術内容を基に日本語で再構成***

- **5 cascades**
- 各Cascade: `16 × 16 × 8`
- 合計: **10240 probes**
- Spacing: **2 m - 32 m**
- Largest coverage: 約512 m
- Camera forward方向へ3D offset
- Toroidal addressing

Probe metadataはWorld-space offset、Sun / Sky / Local Light average luminance、Lighting scale、Indoor / Disabled / Half-resolution flags等。

## 9. Probe Data Structure / Memory

Octahedral Atlasで保存。

| Buffer | Resolution per Probe | Precision / Content |
|---|---:|---|
| Probe GBuffer material | 20×20 | Material attributes, 64 bits |
| Normal + Sun Shadow | 20×20 | 32 bits |
| Depth | 20×20 | 16 bits |
| Visibility | 10×10 + border →12×12 | Avg depth + Avg depth², 2×8 bits |
| Radiance cache | 10×10 + border →12×12 | RGBA16 |
| Irradiance | 5×5 + border →7×7 | RGBA16 |

Performance slideではGBuffer **55 MB**、Visibility **2.8 MB**、Radiance **11 MB**、Irradiance **3.8 MB**、Probe合計 **73 MB**。

GBuffer cacheによりGeometry ray castとRelightingを分離し、PlayerがLightをON/OFFする場面でも再traceせずLightingだけ更新できる。

## 10. Probe Update Types - 全Probeを毎FrameTraceしない

3 update mode:

1. Full Resolution Full Update
2. Quarter Resolution Full Update - RT cost最大約**40%削減**
3. Lighting + Convolution only - Cached GBuffer再利用

Load / Teleport等ではFull update scenarioも持つ。

## 11. Probe Selection Budget

Frame budget:

- Standard: **1024 probes / frame**
- 60fps mode / lower performance platform: **512 probes / frame**

Priority:

1. New Probe - Quarter-res full update
2. GBuffer refresh - Cascade round-robin、remaining budget約16%
3. Relight only - 残りBudget

Sourceの更新頻度目安はLighting約3回/秒、Full Update約2秒に1回。

## 12. Probe Classification / Terrain / Cave

Selected ProbeへIndoor / Outdoor classification、Terrain intersectionを適用。Terrain直下なら上へmove、深すぎるTerrain内部ならdisable。Cave / BasementのInterior Volume内ならUnder-terrainでもkeepする。

## 13. Probe GBuffer Update

Full / Quarter resolution probeでRayをTexel centerからcast。Temporal jitter / accumulationは使わず、GBuffer cachingとの整合を優先する。

Ray max distanceはCascade spacingに応じて増える。Back-facing triangle hit countを記録し、Geometry内部ProbeのRelocation / Disable判断へ利用。

## 14. Sun Shadow Cache - Slowly changing DataをGBuffer Updateへ寄せる

Sun ShadowはProbe GBuffer更新時に計算。Secondary Shadow Mapを試し、Coverage外なら必要に応じShadow Ray、Cloud Shadowを合成する。

Probe Full Updateが約2秒間隔でもSun movementが通常は小さいため近似として許容し、頻繁に変わるLocal LightとはUpdate frequencyを分ける。

## 15. Fast Time-of-Day Transition - 未選択ProbeもLighting Scaleだけ更新

SelectedされなかったProbeには新Sun / Sky lighting estimateと前後のAverage luminanceから**Lighting Scaleだけ**更新する。

Radiance / Irradiance全Texelを書き換えず、急なTime-of-Day transitionによる古いLightingを緩和。Per-probe scaleはDay / Night / Caveの大きなDynamic RangeでPrecision改善にも使う。

## 16. Lighting Classification - Hit / Missを別Dispatchへ分ける

Cached GBuffer texelをHit / Missへ分類し別Compute Dispatchへ送る。Atlas coordinateは`x | (y << 16)`で32bit encode。

Classification pass込みでもSourceではLighting costを約**20%削減**。

Hit: Sun + Local Lights + Previous-frame Irradiance Probe。Miss: Radiance Cache、Volume外なら8×8 Sky approximation。

## 17. Probe Convolution / Visibility

DepthからVariance Shadow Map相当のVisibilityを作り、RadianceからFiltered Radiance / Irradianceをconvolveする。同時にSky visibility、Average local-light luminance、Average luminanceを求めLighting Scaleへ使う。

## 18. Technical Detail - ConvolutionをLDS + Bilinearで4x高速化

Source implementation:

- 1 Thread Group / Probe
- Radianceを64 texels単位でLDSへload
- Hardware bilinearで4 sampleをまとめる
- 100 Radiance + 25 Irradiance = 125 threads → **128 threads / probe**

厳密Weightから少し外れるQuality lossと交換し、Convolutionを約**4倍高速化**。

## 19. Probe Relocation

Full Update Probeのみ。Back-face hit ratioでInside geometryを判定し、Depth min/maxからGeometry外へmove。解決不能ならdisableする。

## 20. Per-pixel Diffuse GI Pipeline

Diffuse passは通常**Quarter Resolutionで1 ray / pixel**。Full resolutionは4x costに対するQuality gainが小さくShippingではquarter-res。

```text
Cosine-distributed ray
    ↓
Screen-space trace
    ├─ Hit → Hit list
    ├─ Max-range miss → Miss list
    └─ Invalid/off-screen → World BVH
                         ↓
                    Hit/Miss Lighting
                         ↓
                      SH Encode
                         ↓
                    MSD Denoise
                         ↓
                 Bilateral Upscale
```

## 21. Screen Trace → World Trace Hybrid

Source代表比率:

- 約13% skip
- 約38% Screen RT only
- 約49% World RT

World Trace開始点は最後のValid Screen positionへBacktrack。Self intersection対策のminimum start distance例は`t = 0.05 m`。

Screen-spaceを先に使うのはPerformanceだけでなく、Coarse BVHから落としたRaster Geometryを補完する役割もある。

## 22. Diffuse Hit / Miss Lighting

HitではSun + Local Lights、CSM / Secondary Shadow Map、8 nearest Irradiance probes。Shadow coverage外はLeak防止でShadowed扱い。

MissではFiltered Radiance Probe、Volume外ならSky approximation。

## 23. SH Encoding - Denoise前にDirectional情報を残す

- Y: Order 1
- Co / Cg: Order 0
- 6 channels × 8 bit
- Max magnitude: 16 bit
- Total: **64 bit**

Hit distanceも16bitで保存しRTAO / Reprojection / Filter radiusへ利用。Quarter-resでもDirectional informationをDenoiserへ残す。

## 24. Denoising / Upscaling

Modular Snowdrop Denoiser（MSD）でSpatial / Temporal filtering、History Fix、Disocclusion Filtering、Temporal Stabilizationを行う。

Quarter-res SHをBilateral Upscaleし、Full-res NormalでSHを評価することでDirectionalityを戻す。

## 25. Decision - Specular GIを3か月でShippingへ入れる

Specular RTGIは本来Post-launch予定だったがLaunchへ前倒し。

- Total: **3か月**
- Implementation: 約2か月
- QA: 約1か月
- Initial iteration: 約3週間
- Data-side変更: ほぼ不可
- Optimization time: ほぼ無し

Diffuse AlgorithmをBaseにQuality issueへspecializeし、Shipping resolutionは**Half Resolution**。

## 26. Specular Trace - GGX / Roughness-based Ray Length

GGX Visible Normal Distribution FunctionでBRDF importance sampling。

```text
rayLength = maxDist * (1 - roughness² + 0.1)
```

Mirror-like surfaceほどLong Ray。WaterはWorld-space pixel projectionを考慮してNormal / Roughnessをfilterする。

Screen Ray MarchはLinear step + Binary search + Secant refinement。

## 27. Specular Optimization - Diffuse SHでRayをSkip

Diffuse passのPer-pixel SHを再利用し、High RoughnessやMirror directionから離れた低寄与Rayでは新しいTrace / Lightingをskip。

SourceではCasting + Lighting側を**20-30%削減**。

## 28. Failure - Diffuse用Opaque Vegetation ApproximationがSpecularで見える

DiffuseではAlpha-tested vegetationをOpaque approximationしても目立ちにくいがMirror ReflectionではSilhouette差が目立つ。

SpecularではAlpha Texture evaluationへ戻し、Any-hit最大**4 calls**。Diffuse / Specularが同じBVHを使うため、Specular enable時にはDiffuse側のApproximationもcompatibleな方法へ変更が必要だった。

## 29. Failure - Simplified RT MaterialがMirrorで見える

World hitをScreenへreprojectし、対応するGBuffer materialが十分近ければRaster側の高品質Materialを利用する。Lighting自体はreprojectせずMaterialだけ改善し、Screen / Off-screen切替差を抑える。

## 30. Specular Miss - Nearest Probe Fast Path / Far Cubemap

8 Probe interpolationはLighting evaluation costの約半分を占めるケースがある。Nearest Probe weightが高ければ1 Probeのみ使用し、それ以外だけ8 Probe interpolation。SourceではInterpolation timeを半分超削減しVisual difference無し。

Coarse BVHに無いFar Geometryは**128×128 Dynamic Far Cubemap**で補い、Terrain / Sky / Clouds / Far entitiesを含め1 face/frame更新。

## 31. Specular Volumetric / Radiance Demodulation

DiffuseではFogをskipするがSpecularではHorizon mismatchが目立つため1-step simplified fog integrationを追加。

Denoise前はRadiance Demodulationを用い、Full BRDF/PDFを評価してPre-integrated BRDFでdivide→Denoise→multiply backする。

## 32. Failure - Specular Firefly / HDR Noise

Bright exteriorをDark interiorからReflectするとExtreme RadianceでFireflyが出る。

SourceではPower compression `y = x^0.625`系を使い、Reinhard `x/(1+x)`はHigh valuesを抑えすぎるため不採用。Specular Denoiserにはdifferent reprojectionとFirefly removalを追加する。

## 33. Alpha-tested Material Trade-off

Dense ForestではAny-hit Texture FetchがGroup divergenceを起こす。

| Method | Cost vs Reference | Result |
|---|---:|---|
| Unlimited alpha sample | 100% | Reference、重い |
| Any-hit max2 | 約85% | Opaque bias |
| Any-hit max4 | 約90% | Referenceに近い |
| Dither average opacity | 改善無し | Noise / divergence改善せず |
| Dither + max2 | 約82% | Bias増 |
| Opaque approximation | **約60%** | DiffuseではReferenceに近い |

Diffuse shipping solutionはAverage Opacityに応じTriangleをscaleし完全Opaque intersection。SpecularはQuality不足でmax4 alpha-testへ戻す。

## 34. Thin Translucency

Shoji / Window paper / Foliage等をThin surfaceとして扱う。

Secondary hitではFront / Back両FaceのDirect/Indirect Lightingを評価。Primary per-pixel rayではTranslucency probabilityでFront / BackをRandom selection。

```text
Backface probability = t / (1 + t)
```

選択PDFでRadianceをrebalance。Backface RayではScreen Traceをskipし、SH encode / filtering時はFront-facing conventionへDirectionをflipする。

## 35. Light Leak - Direct Shadow情報の欠落

Direct Leak原因はCSM occluder optimization、Coverage外、Thin wall + Bias。

Secondary Shadow Map:

- **1024×1024**
- Coverage **128 m**
- Cameraから64 m offset
- 4×4 Tiles
- 16 frames time-sliced update

Probe用はGather4のMin等でConservative filteringする。

## 36. Decision - Shadow情報が無いならLitよりShadowed

CSM / Secondary Shadow Mapの両方外ではLeak回避のためShadowedと仮定。High quality platformではShadow Rayを追加。

Source cost:

- PC: 約**0.1 ms**
- PS5 Pro: 約**0.3-0.4 ms**

False shadowを受け入れてCatastrophic Leakを避けるConservative decision。

## 37. Indirect Light Leak - Probe interpolationのVisibility限界

Wall境界でExterior ProbeがInteriorへ強いLightingを注入する。

- Visibility map低resolution
- Thin / Angled wall / cornerを解像しきれない
- Exterior lightingがIndoorより大幅に明るい
- 1 Probe viewpointではCell内Occlusion complexityを表現しきれない

Uniform Probe GIに構造的に残るFailure。

## 38. Probe Filtering - Offset / Weighting

Sampling positionをView direction / Sampling direction / Inverse ray directionへoffset。Inverse ray offsetはHit distanceの半分までclamp。

WeightはDirectional wrap shading→VSM visibility→小Weight crush（Source 0.2）→Trilinear weightの順。

## 39. Indoor Volume / GI Blocker

Baked GIで持つInterior Volume plane listを再利用し、Probe / Secondary HitをIndoor / Outdoor分類。同じclassificationのProbeだけ利用する。

Very dark caveではGI Blocker meshも使い、False Occlusionと交換してLeakを抑える。

## 40. Probe AO

Probe Cell内Micro Occlusionを補うためHit distance / Grid spacing比からIrradianceを減衰。

```text
relativeHitDist = hitDistance / gridSpacing
irradiance *= saturate(relativeHitDist * scale + bias)
```

Irradiance Probeのみへ適用。

## 41. Occlusion Stack - Probe AO + RTAO + GTAO

1. Denoised Diffuse GI
2. + Probe AO
3. + RTAO
4. + GTAO

RTAOは既存Ray / Hit distance、GTAOはFiltering / BVH missing geometryで失ったMicrodetailを補う。異なるFailure scaleを別Layerで埋めるProduction design。

## 42. Noise - Material-aware Denoising

Translucent sampleがOpaqueへbleedするのをMaterial IDで防ぐ。Character / Vegetation等もCategoryごとにWeight / Neighbor samplingを調整する。

## 43. Decision - Infinite RayよりShort Ray + Radiance Cache

Long RayはInteriorの小OpeningからBright Exteriorを拾いNoiseが大きい。Shipping側はShorter Ray + Radiance Probe fallback。

利点: Performance / Temporal stability / Noise。欠点: High-frequency detail低下、Probe spacing由来のPrecision低下、Leak増加の可能性。

## 44. Failure - Disocclusion / 2D Motion Vector

Character disocclusionへProbe GIを代入する案はArtifactが多く不採用。Shippingでは8 / 16 sample Poisson extra spatial filter。

VegetationはNormal contributionをWeightから外し、Temporal criteriaを緩め、Temporal searchを4→16 pixelsへ拡大。

## 45. Performance - Runtime Scene Statistics

Typical urban scene / Xbox Series X:

- **2K+ BLAS**
- **30K+ TLAS instances**
- BLAS: **300 MB**
- TLAS: **20 MB**
- BVH total: 約**320 MB**

## 46. Performance - Probe Memory

10240 probes:

| Buffer | Pixels/probe | Bytes/pixel | Total |
|---|---:|---:|---:|
| GBuffer | 20×20 | 14 B | **55 MB** |
| Visibility | 10×10（12×12） | 2 B | **2.8 MB** |
| Radiance Cache | 10×10（12×12） | 8 B | **11 MB** |
| Irradiance | 5×5（7×7） | 8 B | **3.8 MB** |
| **Total** | | | **73 MB** |

## 47. Performance - Probe Update Timings

Quality mode 30fps Console profile:

| Pass | PS5 1024 | PS5 Pro 1024 | XBSX 1024 | XBSS 512 | RTX4070 512 |
|---|---:|---:|---:|---:|---:|
| GBuffer Update | 0.35 | 0.20 | 0.26 | 0.32 | 0.12 |
| Sun Shadows | 0.20 | 0.13 | 0.12 | 0.18 | 0.30 |
| Lighting Update | 0.49 | 0.26 | 0.35 | 0.46 | 0.44 |
| Convolution | 0.06 | 0.04 | 0.07 | 0.07 | 0.06 |
| Relocation | 0.11 | 0.09 | 0.12 | 0.09 | 0.05 |
| Total single-queue相当 | **1.24** | **0.66** | **0.92** | **1.12** | **0.97** |

Async overlap後のSource括弧値: PS5 0.91、PS5 Pro 0.60、XBSX 0.78、XBSS 0.88、RTX4070 0.42 ms。GBuffer UpdateでtraceされるProbeは約16%。

## 48. Performance - Diffuse GI Timings

Quarter-resolution trace。PS5/PS5Pro/XBSX/RTX4070は1440p、XBSSは900p。

| Pass | PS5 | PS5 Pro | XBSX | XBSS | RTX4070 |
|---|---:|---:|---:|---:|---:|
| Screen Trace | 0.61 | 0.29 | 0.49 | 0.38 | 0.27 |
| World Trace | 1.13 | 0.49 | 0.88 | 1.04 | 0.55* |
| Lighting | 3.34 | 1.23 | 2.03 | 2.52 | 0.97 |
| Denoising | 2.04 | 1.24 | 1.58 | 1.28 | 0.86 |
| Total single-queue相当 | **7.12** | **3.25** | **4.98** | **5.22** | **2.65** |

Async overlap後: PS5 4.58、PS5 Pro 2.48、XBSX 3.75、XBSS 3.19、RTX4070 1.90 ms。

## 49. Performance - Specular GI Timings

PS5 Pro Quality 30fps / PC、Half Resolution:

| Pass | PS5 Pro 1440p | RTX4070 1440p |
|---|---:|---:|
| Tracing | 0.99 | 0.70 |
| Lighting | 0.80 | 0.92 |
| Denoising | 1.98 | 1.60 |
| **Total** | **3.77 ms** | **3.22 ms** |

Quarter ResolutionはPS5 ProでQuality不足だったためHalfを維持した。

![RTGI shipping performance timings（page 129）](./images/ac_shadows__129_ja.svg)

*図: RTGI shipping performance timings（page 129） — **原資料の技術内容を基に日本語で再構成***

## 50. Production Limitation - 二つのGI SystemをShippingするCost

Baked / RTでContrastやGI resultが異なるためContent review・Specific data・Art tuningが二重になる。Platform scalabilityを実現した代償としてProduction Support loadが増える。

## 51. Production Limitation - RT Material SimplificationがManual Labor

Complex Raster ShaderをUnified RT materialへ簡略化する作業は完全自動ではない。Future WorkではBVH construction / Material simplification automationを増やす。

## 52. Algorithm Limitation - Probe Grid / Visibility / Raster-BVH差分

- Probe spacing / Buffer resolutionを上げるとUniform cascade全体costが増える
- Probe interpolationを完全Leak-proofにできない
- Screen TraceからWorld Traceへ切り替えるとSimplified BVHとの差でSelf-intersection / Occlusion disparity
- Source noteのWorst caseではRaster/BVH geometry差が約50 cm級
- Complex SceneはDenoise / Upscale後もNoiseが残る

## 53. Future Work

- BVH construction / Material simplification自動化
- Lower platformへScale（AC Shadows時点ではXBSS RTGIはMemory constraint）
- Importance Sampling
- Surface-aligned Probes / Sparse Cascades
- Better / Faster denoising
- RT World qualityのLOD化
- 3D Motion VectorでDisocclusion改善

## 54. Validation / Reproduction

### Scene Description
- RasterとRT Low LODを比較
- Character / Moving vegetation / Small clutterをBVHから除外
- Screen→World Trace切替でIntersection gap確認

### Probe Update
- Camera高速移動でNew Probe割合を増やす
- 512 / 1024 budget比較
- Full / Quarter / Relight-only割合を記録
- Day→Night高速transitionでLighting Scale correction確認

### Leak Test
- Thin wall
- Angled wall
- Interior / Exterior
- Cave / Basement
- Shadow coverage外

### Noise Test
- Bright exterior + Dark interior
- Fast Character movement
- Wind vegetation
- Thin translucency

### Performance
Internal resolution、Trace resolution、Probe update count、BLAS/TLAS instance count、Async overlap、Denoising costを一緒に記録する。

## 55. Decision Trail

```text
World / TOD / Weather / Seasonが増えBakeがscaleしない
    ↓
High-end pathでDynamic RTGI
    ↓
Raster SceneそのままのBVHは重い
    ↓
Low LOD / Cull / Unified RT Material
    ↓
Secondary indirectのLong Rayは重くNoiseが多い
    ↓
10K Probe VolumeをRadiance / Irradiance Cacheへ
    ↓
Probe GBuffer cacheでGeometry traceとRelightを分離
    ↓
512/1024 budgetでtime-slice
    ↓
Diffuse = Quarter-res Screen→World hybrid + SH + Denoise
    ↓
Specularを短期追加 → Half-res Quality specialization
    ↓
Diffuse用Vegetation approximationがMirrorで破綻 → SpecularはAlpha-test max4
    ↓
Probe interpolation leak → Secondary Shadow / Indoor Volume / Probe AO / RTAO / GTAO
    ↓
Infinite ray noise → Short Ray + Stable Radiance Cache
    ↓
Uniform Probe / Material labor / Denoiser costがLimitとして残る
```

## 56. Knowledge Library向け持ち帰り

- Open World RTGIではRaster Sceneの高精度Replicaより、Indirect Lightingに必要なGeometryへ意図的に簡略化する選択がある。
- Screen-space traceは安価なRayだけでなく、Coarse BVHの欠落Geometryを補完するQuality layer。
- Probe GBuffer cacheでGeometry visibility更新とLighting update frequencyを分離できる。
- Probe UpdateはNew / Geometry refresh / Relight-onlyへ分けたBudget schedulingが安定する。
- Alpha-tested vegetationではWave divergenceがcost source。Diffuse / SpecularでApproximationを分けられる。
- Leakを1 Algorithmで消せない場合、Shadow / Visibility / Indoor classification / AOを異なるScaleで積み重ねる。
- DenoisingはRTの後処理ではなくPipeline costの中心Component。
- Baked + RT Dual PathはPlatform coverageと引き換えにArt / QA / Data productionを二重化する。

## Knowledge Notes — 検証チェック

- [ ] Performance値にPlatform / Internal Resolution / Probe budget / Async overlapを付けたか。
- [ ] RT SceneとRaster SceneのGeometry差をDebug viewで確認したか。
- [ ] Probe GBuffer updateとLighting-only updateを別々にProfileしたか。
- [ ] Camera高速移動時のNew Probe budgetを確認したか。
- [ ] Alpha-tested vegetationをDiffuse / SpecularそれぞれのApproximationで比較したか。
- [ ] Indoor / Outdoor境界、Thin wall、Shadow coverage外でLeak testを行ったか。
- [ ] Disocclusion / VegetationへMaterial-aware Denoise ruleを適用したか。
- [ ] Denoising costをRay Trace costと同じ重要度で計測したか。
- [ ] BVH / Probe persistent memoryをGPU timingとは別にBudget化したか。
