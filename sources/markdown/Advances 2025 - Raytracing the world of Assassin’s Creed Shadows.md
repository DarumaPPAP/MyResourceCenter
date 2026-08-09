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

Weather transitionはBakeへ直接Keyframeを増やさないとしても、Material / Lighting / Sky / Season variationの組み合わせが大きい。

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

SourceはPlatform / Quality modeに応じて、

### Diffuse GI

- Baked Diffuse
- Ray Traced Diffuse

### Specular GI

- Dynamic Global Cubemap
- Relightable Local Cubemap
- Screen Space Reflection
- Ray Traced Specular

を組み合わせる構成を示す。

Xbox Series S、Series X / PS5 Performance、Series X / PS5 Quality、PS5 Pro Performance / QualityでFeature tierが異なる。

重要なのは、**RTGI導入時点でもBaked GIを捨てていない**こと。

これによりLow platformを維持できる一方、後述する「2 GI systemsを同時にProduction supportするcost」を背負う。

## 3. Decision - RT SceneはRaster Sceneより正確でなくてよい

RT Scene Descriptionの方針はSourceで明確に:

> Speed over precision

とされる。

![Coarse Ray Tracing Scene Description（page 28）](./images/ac_shadows__028_ja.svg)

*図: Coarse Ray Tracing Scene Description（page 28） — **原資料の技術内容を基に日本語で再構成***

Geometry:

- Low LODを積極利用
- Vertex animation / Skinningなし
- Moving vegetationなし
- Small vegetation / clutterを強くcull
- TerrainはCamera周辺Patchをdynamic load
- Culling distanceはDistanceだけでなくSolid Angleも利用

つまりPrimary raster imageと同じGeometryをRTへ入れず、**Indirect Lightingに必要なVisibilityの近似**としてBVHを作る。

## 4. Technical Detail - Per-triangle DataをPre-bakeする

Ray Hit後に:

```text
triangle index
  ↓
index buffer fetch
  ↓
3 vertex fetch
  ↓
normal / UV interpolation
```

とするより、Triangle dataを直接Fetchできるようpre-bakeする。

Source例:

- Face Normal: 32 bits
- UV vertices: 3 × 32 bits（各UVは16+16 bit）

概ね4×32bit fetchでHit shadingに必要なTriangle dataを得る。

RT traversal後のMemory indirectionを減らし、Geometry fidelityよりHit throughputを優先する。

## 5. Unified RT Material - Raster Shader diversityを持ち込まない

Raster側ではMaterialごとに独自Shaderを持てるが、RT側はUnified representationへ落とす。

理由:

- Inline Ray Tracingを使いやすい
- 複数Platformで一般に高速
- Any-hit / Closest-hitでComplex shader graphを再実行しない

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

## 6. Opaque / Alpha-test / Vegetation Material Baking

### Opaque

Textureの平均値をPBR constantへ変換。Complex tri-planar等はまずTexture AtlasへBakeし、その結果をAverageする。

Albedo / AlphaはTextureを直接参照する場合もある。

### Alpha-test

単純Averageでは透明部分がMaterial averageへ混ざるため、Alpha-weighted averageを使う。

さらにMesh TriangleをAlpha TextureへRasterizeし、Mesh全体のAverage opacityを計算。

このOpacityは後に:

- Random opaque hit selection
- Opaque geometry approximation

へ利用する。

### Vegetation

Season対応:

- Global material variation index = season
- Color LUT
- Alpha Texture 2 channels
  - Red: Leaves fallen / winter側
  - Green: Leaves present

Source notesでは4 SeasonsのStart/Endを含む8 variation valuesを扱う。

## 7. BVH Runtime Update

毎Frame:

1. Streamingに応じてInstance add/remove
2. Dynamic objectのTransform matrix更新
3. Camera周辺Terrain patch更新
4. Distance + Solid AngleでInstance culling
5. 大量Instance cullingをtime-slice
6. TLASをAsync Queueでrebuild

Full Scene cullingはSource上1秒未満で一巡するtime-slice設計。

GeometryをStatic BVHへ固定するのではなく、Large Open World Streamingへ合わせ、**BVH contentsそのものを動的に変える**。

## 8. Probe Volume Architecture

Camera追従のCascaded 3D Uniform Grid。

![Probe data / texture atlas 構成（page 37）](./images/ac_shadows__037_ja.svg)

*図: Probe data / texture atlas 構成（page 37） — **原資料の技術内容を基に日本語で再構成***

構成:

- **5 cascades**
- 各Cascade: `16 × 16 × 8`
- 合計: **10240 probes**
- Spacing: **2 m - 32 m**
- Largest coverage: 約512 m
- Camera forward方向へ3D offset
- Toroidal addressing

Probe metadata:

- World-space offset
- Sun / Sky average luminance
- Local Light average luminance
- Lighting scale
- Flags: indoor / disabled / half-resolution等

Toroidal addressingによりCamera移動でGridがShiftしても、Texture Atlas上のProbe slotを再利用する。

## 9. Probe Data Structure / Memory

Octahedral Atlasで保存。

| Buffer | Resolution per Probe | Precision / Content |
|---|---:|---|
| Probe GBuffer material | 20×20 | Material attributes, 64 bits |
| Normal + Sun Shadow | 20×20 | 32 bits |
| Depth | 20×20 | 16 bits |
| Visibility | 10×10 + 1px border →12×12 | Avg depth + Avg depth², 2×8 bits |
| Radiance cache | 10×10 + border →12×12 | RGBA16 |
| Irradiance | 5×5 + border →7×7 | RGBA16 |

Performance slideのMemory:

- GBuffer: **55 MB**
- Visibility: **2.8 MB**
- Radiance Cache: **11 MB**
- Irradiance: **3.8 MB**
- Total Probe buffers: **73 MB**

GBufferが最大なのは、**Geometry rayをcastする処理とRelightingを分離**するため。

PlayerがLightをON/OFFするようなSceneでも、Cached Geometry属性を使えば再traceせずLightingだけ更新できる。

## 10. Probe Update Types - 全Probeを毎FrameTraceしない

Full 10K probesを毎Frame更新するのは高cost。

3 update mode:

1. Full Resolution Full Update
   - GBuffer trace
   - Lighting
   - Convolution
   - Relocation
2. Quarter Resolution Full Update
   - New probe等
   - RT costを最大約**40%削減**
3. Lighting + Convolution only
   - Cached GBuffer再利用

Load / Teleport等ではFull update scenarioも持つ。

## 11. Probe Selection Budget

Frame budget:

- Standard: **1024 probes / frame**
- 60fps mode / lower performance platform: **512 probes / frame**

Greedy selection:

### Priority 1 - New probes

Camera追従で新しく入ったGrid boundary probes。

- Quarter-resolution full update
- Camera movementにより0-50%程度
- 通常は12.5%未満

### Priority 2 - GBuffer refresh

各CascadeをRound-robin。

- Full resolution full update
- Remaining budgetの約16%

### Priority 3 - Relight only

残りBudgetを各CascadeへRound-robin。

Cameraが高速移動していなければBudgetの約80%超をLighting-onlyに使える。

Sourceの更新頻度目安:

- Lighting: 各Probe 約3回/秒
- Full Update: 約2秒に1回

## 12. Probe Classification / Terrain / Cave

Selected Probeへmetadata initialization。

- Indoor / Outdoor classification
- Terrain intersection check
- Terrain直下なら上へmove
- 深すぎるTerrain内部ならdisable
- Cave / BasementのInterior Volume内ならUnder-terrainでもkeep

Probe Volumeが単純Camera gridでも、World topologyへ適応するためMetadata / relocationを使う。

## 13. Probe GBuffer Update

Full / Quarter resolution probeでRayをTexel centerからcast。

Sourceは:

- Temporal jitterなし
- Temporal accumulationなし

を選ぶ。

理由は**GBuffer cachingとの整合**。

Probe GBufferを後FrameのRelightingへ使うため、Geometry sample位置をFrameごとに揺らすより固定する。

Ray max distanceはCascade spacingに応じて増える。

Back-facing triangle hit countを記録し、Geometry内部ProbeのRelocation / Disable判断へ利用。

## 14. Sun Shadow Cache - Slowly changing DataをGBuffer Updateへ寄せる

Sun ShadowはProbe GBuffer更新時に計算。

- Secondary Shadow Mapを試す
- Coverage外なら必要に応じShadow Ray
- Cloud Shadowを合成

Sun positionは動くが、Probe Full Updateが約2秒間隔でもSourceでは「通常その間にSunは大きく動かない」ため近似として許容。

頻繁に変わるLocal Lightと、比較的ゆっくり変わるSun Visibilityを異なるUpdate frequencyへ分ける。

## 15. Fast Time-of-Day Transition - 未選択ProbeもLighting Scaleだけ更新

SelectedされなかったProbeを完全放置すると、Sun / Skyが急変した際に古いLightingが残る。

そこで:

1. 新Sun / Sky lighting estimate
2. Previous / New average luminance estimate
3. Probe lighting scaleだけ更新

する。

Radiance / Irradiance Texture全Texelを書き換えずScaleを変える。

さらにPer-probe lighting scaleは、Day / Night / Cave等でExposureが大きく変わる場合のPrecision改善にも使う。

Source notesではExposure rangeが概ね-16〜+16まで変わるケースを挙げる。

## 16. Lighting Classification - Hit / Missを別Dispatchへ分ける

Probe LightingではCached GBufferからTexelを:

- Hit geometry
- Miss

へ分類し、別Compute Dispatchへ送る。

Atlas coordinateは32bitへ:

```text
x | (y << 16)
```

としてencode。

Classification pass込みでもSourceではLighting costを約**20%削減**。

### Hit

- Direct: Sun + Local Lights
- Indirect: Previous-frame Irradiance Probeによるrecursive multi-bounce

### Miss

- Probe Radiance Cache
- Probe Volume外なら毎Frame更新の8×8 Sky approximation

## 17. Probe Convolution / Visibility

DepthからVariance Shadow Map相当のVisibility cacheを作る。

DepthをProbe spacing基準でnormalize/clampしてから:

- Avg Depth
- Avg Depth²

を8bitへ格納。

Border texelを複製しBilinear sample可能にする。

Radianceから:

- Filtered Radiance
- Irradiance

をconvolve。

同時に:

- Sky visibility
- Average Local Light luminance
- Average luminance

を求め、Lighting Scaleを更新する。

## 18. Technical Detail - ConvolutionをLDS + Bilinearで4x高速化

Naiveに1 Output TexelがInput全Sampleをpoint fetchすると高cost。

Source implementation:

- Thread groupが1 Probeを処理
- Radianceを64 texels単位でLDSへload
- Hardware bilinearで4 sampleをまとめる
- 100 Radiance outputs + 25 Irradiance outputs = 125 threads
- 64の倍数へ丸め**128 threads / probe**

Bilinear sampleのweightは厳密ではないため小さなQuality lossと交換するが、Convolutionを約**4倍高速化**。

## 19. Probe Relocation

Full Update Probeのみ。

Inside geometry判定:

- Back-face hit ratioがthreshold超過

Depth Buffer全体のmin/maxを見て:

- Geometryから離す
- 外へ移動
- 解決不能ならdisable

ProbeをGrid centerへ固定するより、Cell内の代表Visibilityを改善するためLocal offsetを許可する。

## 20. Per-pixel Diffuse GI Pipeline

Diffuse passは通常**Quarter Resolutionで1 ray / pixel**。

Full resolution supportはあるが、Sourceでは4x costに対するQuality gainが小さくShippingではquarter-resを選ぶ。

Flow:

```text
Ray direction from cosine distribution
        ↓
Screen-space trace
        ├─ Valid hit → Hit list
        ├─ Max range miss → Miss list
        └─ Invalid / off-screen → World BVH trace
                              ↓
                       Hit / Miss list
                              ↓
                       Lighting passes
                              ↓
                       SH Encode
                              ↓
                       MSD Denoise
                              ↓
                       Bilateral Upscale
```

## 21. Screen Trace → World Trace Hybrid

Sourceの代表比率:

- 約13% skip
- 約38% Screen RT only
- 約49% World RT

World BVHへcastする条件:

- RayがScreen外へ出る
- Screen DepthよりRayが奥へ抜ける
- Translucent materialでScreen geometryのBehind側へcast

World Trace開始点は最後のValid Screen positionへBacktrack。

Self intersection対策のminimum start distance例:

`t = 0.05 m`

Hit positionそのものは保存せず、Hit distanceと同じRandom seedからRay directionを再生成してpositionを復元する。

## 22. Diffuse Hit Lighting / Miss Lighting

### Hit

Direct:

- Sun
- Local Lights
- CSM
- Secondary Shadow Map
- Coverage外はLeak防止のためShadow扱い

Indirect:

- 8 nearest Irradiance probes

### Miss

- Filtered Radiance Probe
- Volume外ならSky approximation

Screen-space hitを先に使うのはPerformanceだけでなく、**Coarse BVHに含めなかったGeometryをRaster resultから拾う**役割もある。

## 23. SH Encoding - Denoise前にDirectional情報を残す

Lighting resultを単純RGBではなくSpherical Harmonicsへencode。

Source:

- Y: Order 1
- Co / Cg: Order 0
- 6 channels × 8 bit
- Maximum magnitude: 16 bit
- Total: **64 bit**

RadianceはPrevious frame exposureでscaleしPrecisionを上げる。

Hit distanceも16bitで保存し、

- RTAO
- Reprojection
- Filter radius

へ利用。

Quarter-resolutionでDirectional informationを失わないための重要Data representation。

## 24. Denoising / Upscaling

Modular Snowdrop Denoiser（MSD）を利用。SourceはNVIDIA NRDに近いmulti-pass structureと説明。

- Pre Filtering
- Temporal Accumulation
- History Fix
- Disocclusion Filtering
- Spatial Filtering
- Temporal Stabilization

Quarter-res SHをBilateral upscaleし、Full-res NormalでSHを評価する。

単純RGB upscaleより、Surface directionに応じたIndirect Lighting detailを戻しやすい。

## 25. Decision - Specular GIを3か月でShippingへ入れる

Specular RTGIは本来Post-launch planだったが、Product delayに合わせてLaunchへ前倒し。

開発制約:

- Total: **3か月**
- Implementation: 約2か月
- QA: 約1か月
- Initial iteration: 約3週間
- Data-side変更: ほぼ不可
- Optimization time: ほぼ無し

そのためDiffuse AlgorithmをBaseに、Quality issueを優先してspecialize。

Shipping resolutionは**Half Resolution**。

これは「最適な最終Algorithm」ではなく、強いSchedule constraint下のProduction Decisionである。

## 26. Specular Trace - GGX Importance Sampling / Roughness-based Ray Length

Ray direction:

- GGX Visible Normal Distribution FunctionでBRDF importance sampling

Ray length:

```text
maxDist * (1 - roughness² + 0.1)
```

Mirror-like SurfaceほどLong Rayをcast。

WaterはWorld-space pixel projectionを考慮してNormal / RoughnessをfilterしAliasingを抑える。

Screen Ray March:

- Linear step
- Binary search
- Secant refinement

## 27. Specular Optimization - Diffuse SHでRay自体をSkipする

Diffuse passでPer-pixel SH radiance approximationを既に持っている。

以下では新しいSpecular Rayをcast / lightせずSH evaluationで代用:

- Roughnessがthresholdより高い
- Generated rayがMirror reflection directionから十分離れる

SourceではCasting + Lighting側を**20-30%削減**。

既に生成したIntermediateを別Featureのfallbackへ使うCross-pass reuse。

## 28. Failure - Diffuse用Opaque Vegetation ApproximationがSpecularで見える

DiffuseではAlpha-tested vegetationをOpaque approximationしても目立ちにくい。

しかしMirror-like ReflectionではGeometry silhouette differenceが明確に見える。

Specularでは:

- Alpha Texture evaluationへ戻す
- Any-hit最大**4 calls**

を採用。

Diffuse / Specularが同じBVHを使うため、Specular有効時はDiffuse側のGeometry approximationもcompatibleな方法へ変更する必要があった。

## 29. Failure - Simplified RT MaterialがMirrorで見える

Coarse RT materialはDiffuse / high roughnessでは目立ちにくいが、Specular ReflectionではRaster Materialとの差が見える。

対策:

1. World hitをScreenへreproject
2. GBufferに近い対応PixelがあればHigh-quality Raster Materialを利用
3. 差が大きすぎる場合は切替Artifactを避けるため利用しない

Lightingそのものはreprojectせず、Materialだけを改善する。

## 30. Specular Miss - Nearest Probe Fast Path / Far Cubemap

8 Probe interpolationはLighting evaluationの約半分costを占めるケースがある。

Optimization:

- Nearest Probe weightが十分高ければ1 Probeだけ使用
- それ以外は8 Probe interpolation

SourceではProbe interpolation timeを半分超削減しVisual difference無しとする。

さらにCoarse BVHに無いFar Geometryを補うため、Sky approximationを**128×128 Dynamic Far Cubemap**へ置換。

- Terrain
- Sky
- Clouds
- Far entities

を含み、1 face / frame更新。

WaterではScreen-space trace lengthも調整してFar Geometryをより拾う。

## 31. Specular Volumetric / Radiance Demodulation

FogはDiffuse GIではOptimizationとしてskipしているが、Mirror-like SpecularではHorizon mismatchが見えるため、Specularで簡易Fog integrationを追加。

- 1-step integration
- Near Fogは評価しない

Denoise前にはNRD系の**Radiance Demodulation**を使う。

単純にBRDFを外すだけではGrazing Angleで誤差が出るため:

1. Lighting時にFull BRDF / PDFを評価
2. Pre-integrated BRDFでdivideしてdemodulate
3. Denoise
4. Pre-integrated BRDFをmultiply back

する。

## 32. Failure - Specular Firefly / HDR Noise

Bright exteriorをDark interiorからReflectionするとRadiance distributionが極端になりFirefly / Noiseが出る。

対策:

### Luminance compression

SourceではPower function:

`y = x^0.625`

に近いCompressionを利用。

Reinhard `x/(1+x)`も候補だがHigh valueを抑えすぎReflectionが弱くなるため不採用。

### Specular specialized denoiser

- Different reprojection
- Firefly removal
- Neighbor averageに対してLuminanceが高すぎるPixelをclamp

## 33. Alpha-tested Material Trade-off

Dense ForestではAny-hit Texture FetchがGroup divergenceを起こし高cost。

Source比較（NVIDIA GPU上Reference relative cost）:

| Method | Cost | Bias / Result |
|---|---:|---|
| Unlimited alpha sample | 100% reference | 正確だが高cost |
| Any-hit max 2 | 約85% | 強いOpaque bias |
| Any-hit max 4 | 約90% | Referenceに近い |
| Dither average opacity | Performance gain無し | Noise / divergence改善せず |
| Dither + max2 | 約82% | Bias増 |
| Opaque approximation | **約60%** | Source上Referenceに近い見た目 |

Diffuse shipping solutionはTriangleをAverage Opacityに応じscaleし、完全Opaque intersectionとして扱うApproximation。

SpecularではQuality不足のためmax4 alpha-testへ戻す。

**同じGeometry problemでもDiffuseとSpecularで正解を分けている**。

## 34. Thin Translucency

Shoji door / Window paper / Foliage等のThin Translucencyを扱う。

### Secondary hit

Direct Lighting:

- Front / Back両Faceを評価
- Backface normalは反転Normal
- Translucency factor / Albedoを反映

Indirect:

- 8 nearest probesをFront / Back classification
- 各FaceのIrradianceを別に評価して合成

### Primary per-pixel ray

Translucency probabilityでFront / Back directionをRandom selection。

Source式:

```text
Backface probability = t / (1 + t)
```

選択PDFでRadianceをrebalance。

Backface rayではScreen Traceをskipし、SH encode / filtering時にはRay directionをFront-facing conventionへflip。

## 35. Light Leak - Direct Shadow情報の欠落

Direct leak原因:

- CSMがScreen visible向けにOccluder最適化され、Hidden regionで必要Objectが無い
- CSM coverage外
- Thin Wall + Bias

これを補うSecondary Shadow Map:

- **1024×1024**
- Coverage **128 m**、Cameraから64 m offset
- 4×4 Tiles
- 16 framesでtime-slice update
- 全OccluderをよりConservativeに含める

Probe用はGather4のMin等でAggressive filteringしLeakを減らす。

## 36. Decision - Shadow informationが無いなら「Lit」より「Shadowed」

CSM / Secondary Shadow Mapの両方外では、Probe / Diffuse GIでLight Leakを避けるため**Shadowedと仮定**する。

高Quality ModeではShadow Rayを追加。

Source cost:

- PC: 約**0.1 ms**
- PS5 Pro: 約**0.3-0.4 ms**

False shadowを受け入れてCatastrophic Light Leakを避けるConservative decision。

## 37. Indirect Light Leak - 8 Probe interpolationのVisibility限界

Wall付近のSecondary Hitで8周辺Probeをinterpolateすると、Exterior ProbeがInteriorへ強いLightingを注入する。

原因:

- Probe Visibility mapが低resolution
- Thin / Angled Wall / Cornerを解像できない
- Exterior illuminationがInteriorより何倍も明るい
- 1 Probe viewpointではCell内Occluder complexityを全て表せない

これはUniform Probe GIに構造的に残るFailure。

## 38. Probe Filtering - Position Offset + Weighting

Sampling positionを:

- View direction
- Sampling direction
- Inverse ray direction

へoffset。

DDGI Resampling由来のInverse ray offsetはHit distanceの半分までにclamp。

Probe weight:

1. Directional weight（Wrap Shading）
2. Visibility（Variance Shadow Map）
3. 小Weightをcrush（Source threshold 0.2）
4. Trilinear interpolation weight

それでもExterior / Interior brightness差が大きい場合、Leakは残る。

## 39. Indoor Volume / GI Blocker

Baked GIで既に持つInterior Volume plane listを再利用。

- ProbeをIndoor / Outdoor分類
- Secondary Hit位置も分類
- 同じclassificationのProbeだけ使う
- Translucencyは両Face別classification
- CaveではTerrain下Probe維持にも使用

非常に暗いCaveではGI Blocker meshも使い、Hit rayのLightingをKill。

False Occlusionを追加する代わりにLeakを抑えるArtist / Production tool。

## 40. Probe AO - Probe Cell内のMicro Occlusionを補う

Probeは1 viewpointからCellを代表するため、Cell内の小さい遮蔽を失う。

Secondary rayのHit distanceがProbe spacingより短い場合、Missing Occlusionがあると仮定。

```text
relativeHitDist = hitDistance / gridSpacing
irradiance *= saturate(relativeHitDist * scale + bias)
```

Irradiance Probeだけへ適用。

## 41. Occlusion Stack - Probe AO + RTAO + GTAO

Final diffuse GIのOcclusionは1 techniqueではない。

1. Denoised Diffuse GI
2. + Probe AO
3. + Ray Traced Ambient Occlusion
4. + GTAO

RTAOは既存Indirect Ray / Hit distanceから得るArtistic occlusion。

GTAOはFiltering / BVH missing geometryで失ったMicro detailをPost Effectとして戻す。

Physically pureなSingle solutionより、**異なるFailure scaleを別Occlusion layerで埋める**Production design。

## 42. Noise - Material-aware Denoising

Spatial FilterでTranslucent sampleがOpaque surfaceへbleedする問題。

Material ID maskを使い:

- Translucency
- Character
- Vegetation

等でNeighbor sampleを除外 / Weight調整。

Denoiserへ単純Depth/Normalだけでなく**Content category**を渡す。

## 43. Decision - Infinite RayよりShort Ray + Radiance Cache

Indoor small openingからBright exteriorが見えるSceneでは、Long / Infinite rayがHigh-frequency lightingを拾いNoiseが大きい。

SourceのShipping decision:

- Shorter rays
- Miss時Radiance Probe Cache fallback

利点:

- Better performance
- Temporally stable cache利用
- Noise減少

欠点:

- High-frequency detail低下
- Probe spacing 2mのためPrecision低下
- Light leak増加の可能性

Noise / StabilityとSpatial precisionの明確なTrade-off。

## 44. Failure - Disocclusion / 2D Motion Vector

Character movementでDisocclusion PixelはHistoryが無くNoiseが強い。

試した案:

- Character disocclusionへProbe GIを代入
- **Artifactが多く不採用**

Shipping側:

- Disoccluded pixelへ8 / 16 sample Poisson extra spatial filter

Sourceは2D Motion VectorにDepth情報が無く、Reproject validationが難しいことをImplementation limitationとして挙げる。

Vegetationでは:

- Normal contributionをWeightから外す
- Temporal reprojection criteriaを緩める
- Temporal searchを4 pixels→16 pixelsへ拡張

WindでNormal variance / Disocclusionが激しいContent専用調整。

## 45. Performance - Runtime Scene Statistics

Typical urban scene / Xbox Series XでSource計測:

- **2K+ BLAS**
- **30K+ TLAS instances**
- BLAS data: **300 MB**
- TLAS data: **20 MB**
- BVH total: 約**320 MB**

Probe dataと合わせるとRTGIはExecution costだけでなく大きなPersistent Memory budgetを持つ。

## 46. Performance - Probe Memory

10240 probes:

| Buffer | Pixels/probe | Bytes/pixel | Total |
|---|---:|---:|---:|
| GBuffer | 20×20 | 14 B | **55 MB** |
| Visibility | 10×10（12×12 border込み） | 2 B | **2.8 MB** |
| Radiance Cache | 10×10（12×12） | 8 B | **11 MB** |
| Irradiance | 5×5（7×7） | 8 B | **3.8 MB** |
| **Total** | | | **73 MB** |

## 47. Performance - Probe Update Timings

Quality mode 30fps Console profile。Source table:

| Pass | PS5 1024 probes | PS5 Pro 1024 | XBSX 1024 | XBSS 512 | RTX 4070 512 |
|---|---:|---:|---:|---:|---:|
| GBuffer Update | 0.35 | 0.20 | 0.26 | 0.32 | 0.12 |
| Sun Shadows | 0.20 | 0.13 | 0.12 | 0.18 | 0.30 |
| Lighting Update | 0.49 | 0.26 | 0.35 | 0.46 | 0.44 |
| Lighting Convolution | 0.06 | 0.04 | 0.07 | 0.07 | 0.06 |
| Probe Relocation | 0.11 | 0.09 | 0.12 | 0.09 | 0.05 |
| Total single-queue相当 | **1.24** | **0.66** | **0.92** | **1.12** | **0.97** |

SourceではAsync / Graphics overlap後の括弧内値も示す:

- PS5: 約0.91 ms
- PS5 Pro: 約0.60 ms
- XBSX: 約0.78 ms
- XBSS: 約0.88 ms
- RTX4070: 約0.42 ms

GBuffer Updateで実際にtraceされるProbeは約**16%**。

XBSSはUpdate frequencyを半分にしてcostを合わせる。

## 48. Performance - Diffuse GI Timings

Quarter Resolution trace。

- PS5 / PS5 Pro / XBSX / RTX4070: 1440p internal
- XBSS: 900p

| Pass | PS5 | PS5 Pro | XBSX | XBSS | RTX4070 |
|---|---:|---:|---:|---:|---:|
| Screen Trace | 0.61 | 0.29 | 0.49 | 0.38 | 0.27 |
| World Trace | 1.13 | 0.49 | 0.88 | 1.04 | 0.55* |
| Lighting | 3.34 | 1.23 | 2.03 | 2.52 | 0.97 |
| Denoising | 2.04 | 1.24 | 1.58 | 1.28 | 0.86 |
| Total single-queue相当 | **7.12** | **3.25** | **4.98** | **5.22** | **2.65** |

Async overlap後のSource括弧値:

- PS5: 4.58 ms
- PS5 Pro: 2.48 ms
- XBSX: 3.75 ms
- XBSS: 3.19 ms
- RTX4070: 1.90 ms

`*`RTX 4070のWorld TraceにはSource表上注記あり。

注目点はDenoisingが大きな割合を占め、Future Workでも「current denoising costs almost half the pass」とされること。

## 49. Performance - Specular GI Timings

Specular RTはSource上:

- PS5 Pro Quality 30fps
- PC

で利用。

Half Resolution:

| Pass | PS5 Pro 1440p | RTX 4070 1440p |
|---|---:|---:|
| Tracing | 0.99 ms | 0.70 ms |
| Lighting | 0.80 ms | 0.92 ms |
| Denoising | 1.98 ms | 1.60 ms |
| **Total** | **3.77 ms** | **3.22 ms** |

Quarter ResolutionはPS5 ProでQuality不足だったため、Target framerate / resolutionを満たす範囲でHalfを維持した。

## 50. Production Limitation - 二つのGI SystemをShippingするCost

Sourceが最初に挙げるImplementation limitation:

> Shipping two GI systems is time-consuming

Baked / RTで:

- Contrastが違う
- GI resultが違う
- Content reviewが二重
- SolutionごとのSpecific dataが必要

Platform scalabilityを実現した代償として、Production Support loadが増える。

## 51. Production Limitation - RT Material SimplificationがManual Labor

Complex Raster ShaderをUnified RT materialへ簡略化する作業は完全自動ではない。

Source:

- Complex shaders cannot always be easily simplified
- Long manual labor

Future WorkではBVH construction / Material simplificationのAutomationを増やすことをGoalにする。

## 52. Algorithm Limitation - Probe Grid / Visibility / Screen Trace差分

Sourceが残す構造的Failure:

### Uniform Probe Grid

Detailを増やすには:

- Probe spacingを狭める
- Buffer resolutionを上げる

必要があるが、Cascade全体でUniformに増やすと高cost。

### Probe interpolation always leaks

完全にLeak-proofなVisibility解が無い。

### Raster / BVH mismatch

Screen TraceからWorld Traceへ移行する際、Simplified BVH Geometryとの差でSelf-intersection / Occlusion disparity。

Worst caseではSource notesに約**50 cm**のGeometry difference例があり、単純offsetでは解決しない。

### Complex Scene noise

Basement等でIndoor Volumeを外さざるを得ないケース、Probe fallbackを減らすとNoise増加、Modern UpscalerがGI noiseをさらにfilter/upscaleする問題。

## 53. Future Work

Sourceの方向性:

1. Production support load削減
   - BVH construction automation
   - Material simplification automation
2. Lower platformへScale
   - AC ShadowsではXBSS RTGIはMemory constraintで非対応
3. Noise / Leak削減
   - Importance Sampling
   - Surface-aligned Probe generation
   - Sparse Cascades
4. Better / Faster denoising
   - 現状DenoiserがPass costの大きな割合
5. RT World qualityのLOD化
   - 現状はPlatformごと固定Quality
6. 3D Motion Vector
   - Disocclusion validation改善

## 54. Validation / Reproduction

このSystemを別Engine / Prototypeで評価するときは、Feature単体だけでなく**Approximation boundaryを意図的に壊すTest**を用意する。

### Scene Description

- RasterとRT Low LODを並べる
- Character / Moving vegetationをBVHから除外
- Small clutter culling distanceを変える
- Screen Trace→World Trace切替地点でIntersection gapを確認

### Probe Update

- Cameraを高速移動しNew Probe割合を増やす
- 512 / 1024 update budgetを比較
- GBuffer Full / Quarter / Relight-only割合を記録
- Day→Nightを高速transitionし未更新ProbeのLighting Scale correctionを見る

### Leak Test

- Thin wall
- Angled wall
- Interior / Exterior境界
- Cave / Basement
- CSM / Secondary Shadow coverage外

を用意し、Probe offset / Indoor classification / Probe AOを段階的にON/OFF。

### Noise / Disocclusion

- Bright exterior + Dark interior
- Fast Character movement
- Wind vegetation
- Thin translucency

でHistory無しFrameを確認。

### Performance

必ず:

- Internal resolution
- Trace resolution（quarter / half）
- Probe update count
- BLAS / TLAS instance count
- Async overlap有無
- Denoising cost

を一緒に記録する。

## 55. Decision Trail

```text
World / TOD / Weather / Seasonが増えBakeがscaleしない
    ↓
High-end pathでDynamic RTGIを導入
    ↓
Raster SceneをそのままBVHへ入れると重い
    ↓
Low LOD / Cull / Unified RT MaterialでSpeed over Precision
    ↓
Secondary indirectを毎回長Rayで解くと重い・Noiseが多い
    ↓
10K Probe VolumeをRadiance / Irradiance Cacheとして利用
    ↓
Probe GBufferをcacheしGeometry traceとRelightingを分離
    ↓
Probeは512/1024 budgetでtime-slice
    ↓
Per-pixel DiffuseはQuarter-res + Screen→World hybrid trace
    ↓
SH encode + Denoise + Full-res normal evaluationでDirectionalityを戻す
    ↓
Specularを短期間で追加 → Half-res / Quality優先specialization
    ↓
Diffuse用Vegetation approximationはMirrorで破綻 → SpecularはAlpha-test max4
    ↓
Probe interpolationはLeakを完全解決できない
    ↓
Secondary Shadow / Indoor Volume / Probe AO / RTAO / GTAOを重ねる
    ↓
Infinite rayはNoiseが多い → Short Ray + Stable Radiance Cache
    ↓
Shipping後もUniform Probe / Material labor / Denoiser costがLimitとして残る
```

## 56. Knowledge Library向け持ち帰り

- RTGIをRaster Sceneの高精度Replicaとして設計すると、Open WorldでMemory / Update costが破綻しやすい。**Indirect lightingに必要なGeometry representationへ意図的に簡略化**する選択がある。
- Screen-space traceは「安いRay」だけでなく、Coarse BVHが落としたRaster Geometryを補完するQuality layerにもなる。
- Probe GBuffer cacheによってGeometry visibility更新とLighting update frequencyを分離すると、Dynamic Lightが多いSceneで有利。
- Probe Updateは「全Probeを低頻度」より、New / Geometry refresh / Relight-onlyへ分けたBudget schedulingがProduction stabilityを作る。
- Alpha-tested vegetationではAny-hit countだけでなくWave divergenceがcost source。Diffuse / SpecularでApproximationを分けるのも有効。
- Leakを完全な1 Algorithmで消せない場合、Direct Shadow / Probe Visibility / Indoor classification / AOを異なるscaleで組み合わせる。
- DenoisingはRTの後処理ではなく、Pipeline costの中心Component。Trace resolutionを下げるほどDenoiser / Upscale architectureが重要になる。
- Baked + RTのDual PathはPlatform coverageを広げる一方、Art / QA / Data productionを二重化する。

## Knowledge Notes — 検証チェック

- [ ] Source performanceを引用するとき、Platform / Internal Resolution / Probe budget / Async overlapを併記したか。
- [ ] RT SceneとRaster SceneのGeometry差をDebug viewで確認したか。
- [ ] Probe GBuffer updateとLighting-only updateを別々にProfileしたか。
- [ ] Camera高速移動時のNew Probe budget overflowを確認したか。
- [ ] Alpha-tested vegetationをDiffuse / SpecularそれぞれのApproximationで比較したか。
- [ ] Indoor / Outdoor境界、Thin wall、Shadow coverage外でLeak testを行ったか。
- [ ] Disocclusion pixelとVegetationへMaterial-aware Denoise ruleを適用したか。
- [ ] Denoising costをRay Trace costと同じ重要度で計測したか。
- [ ] BVH / Probe persistent memoryをGPU timingとは別にBudget化したか。
