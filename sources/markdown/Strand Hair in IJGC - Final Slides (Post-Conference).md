# Strand-based Hair and Fur in *Indiana Jones and the Great Circle*

<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
source_format: PPTX
source_scope: full_pptx_text_and_speaker_notes
coverage_status: complete
language: ja
source_id: 1EcWb7hDcGdfLmeooDze7yFad3KvTzKKz
document_id: DOC-E10B437D456F
-->

## この資料で分かること

- *Indiana Jones and the Great Circle* が、Hair Card fallbackを前提にせずStrand HairをCurrent-gen Console / RT-capable PCの60 FPS targetへ載せたとき、何を固定Budgetとして設計したか。
- Strand countだけでなく、screen-space segment density、全Hair合計segment数、Visibility Atlas pixel数まで上限化してworst caseを制御する方法。
- Hair Segmentがpixelより細いことを前提に、Hardware RasterizationではなくAsync Compute上のConservative Software Rasterizerを採用した理由。
- 3 front layers + additive coverageのLayered Visibility Bufferを32-bit payloadへ圧縮し、Tile Atlas / Wave Request Stack / SortingでAtomic・Divergence・L2 missを削減する流れ。
- Per-vertex Marschner shadingと、Deep Opacity Map / Density Volume Raymarching / Stochastic Visibility Probeを比較したうえで、Offline Ray TracingによるPrecomputed Self-VisibilityをShippingしたDecision Trail。
- Hair model単位のBack-to-front composition、3 front samplesからのCoverage / Radiance reconstruction、Motion Vector保持までをTransparency pipelineへ統合する方法。
- Series S / Series X / PS5 / PS5 ProでのShipping timing、Async Compute overlap、Memory budgetと、Source自身が残したDynamic Hair / Streamingの未解決事項。

## Sourceの位置づけ

Primary SourceはSIGGRAPH 2025 *Advances in Real-Time Rendering in Games* のSergei Kulikov / MachineGamesによる`Strand Hair in IJGC - Final Slides (Post-Conference).pptx`。Google Drive上のPPTX本文とSpeaker NotesをReviewした。

講演の中心は**Rasterization / Shading / Compositionを60 FPS向けにProduction最適化した方法**である。SimulationとHair Path Tracingは講演冒頭で「時間の都合で主題から外す」と説明されており、SimulationについてはPipeline上必要な範囲だけが提示される。そのため本NoteもSource以上のSolver detailやPath Tracing実装を補完しない。

対象EngineはMOTOR。SourceではidTech 7を基盤とし、Clustered Forward Lighting、Real-time Ray-Traced Diffuse GI、Static-sized GPU Buffers、Graphics Engineerが直接書くShader、Heavy Async Computeを特徴として説明している。

## Requirement — Strandを「高品質専用Fallback」にしない

ゲームはStory-drivenでCutsceneが多く、First-person combatでもCharacter Faceを近距離で見る。Hair qualityだけでなくAuthoring iterationも重要で、Hair CardではAtlas作成、Card配置、Normal調整などTechnical Stepが多い。

Strandを直接使えばGroom splineを中心にAuthoringできるため、SourceのRequirementは次のように置かれた。

- Xbox Series X/S、PS5、RT-capable Desktop GPUで**60 FPS**。
- Min-specのworst caseでHair Simulation + Renderingを**約2 ms**へ収める想定。
- Worst caseは約1 dozen Characterが見え、その一部がCamera close-upになる状況。
- Strand asset用にHair Card版を別Authoringしない。
- Physical correctnessは目標だが、Performance benefitが大きい場合は近似を許容する。

実際にはCharacter Groom、Facial Hair、服のFur、一部Animal、Hand / Finger HairまでStrandを使用した。一方で犬など一部AnimalはHair Cardを残しており、「全AssetをStrand化できた」とはSourceは述べていない。

![Strand Hair shipping rendering pipeline](./images/hair__pipeline_reconstructed_ja.svg)

*図: SourceのPipeline / Budget / Queue配置を基に再構成。SimulationはGraphics Queue、Visibility / Shadingは主にAsync Compute、CompositionはBlended Geometryへ戻す。*

## Frame Integration — UniformなHair WorkをAsync Computeへ置く

CPU側はVisible Hair Modelを集め、LODを決め、GPU Dispatchを発行するだけの小さなSetupに留める。

GPU側は大きく3段階に分かれる。

1. **Simulation** — Artistがasset単位で有効化。Opaque Lighting前に完了させるためGraphics Queue。
2. **Rendering** — HairをLayered Visibility BufferへRasterizeしVertex Shading。Async ComputeでForward Opaque Lighting / Diffuse GIとOverlap。
3. **Composition** — Hairを他のTransparent Geometryと同じBack-to-front passへ戻す。

SourceはHair workloadを「predictable / uniform」と説明し、Graphics Queueのgapを埋めるAsync workloadとして相性が良かったとしている。Async PassのTimeline上の長さそのものをHair単独costと解釈してはいけない。

## Shipping Timing — AsyncなしのSerial値と実Frame costを分ける

Sourceが示す平均shotのApproximate TimingはAsync Computeを無効化した値である。

| Pass | Series S 1080p | Series X 1800p | PS5 Base 1800p | PS5 Pro 2160p |
|---|---:|---:|---:|---:|
| Simulation | 0.49 ms | 0.36 ms | 0.36 ms | 0.29 ms |
| Skinning | 0.17 ms | 0.14 ms | 0.14 ms | 0.14 ms |
| Culling | 0.10 ms | 0.09 ms | 0.08 ms | 0.07 ms |
| Rasterization | 0.61 ms | 0.55 ms | 0.55 ms | 0.45 ms |
| Shading | 0.62 ms | 0.40 ms | 0.39 ms | 0.26 ms |
| Composition | 0.40 ms | 0.40 ms | 0.42 ms | 0.43 ms |
| **Serial Total** | **2.39 ms** | **1.94 ms** | **1.95 ms** | **1.64 ms** |

SourceではAsync Computeによって平均**約0.5 ms**を隠せたとしており、Series SでSerial Totalが2 msを超えてもFrame Budgetへ近づけている。

初期PrototypeはSeries XでHair Model 2つだけでも、Culling + Rasterizationが**8.4 ms**、Shading + Compositionが**2.6 ms**だった。Shipping版の設計は「Algorithmを1個変えた」結果ではなく、Workload upper bound、Data packing、Wave divergence、Cache locality、Async schedulingを積み上げた結果である。

![Strand Hair shipping performance](./images/hair__performance_reconstructed_ja.svg)

*図: SourceのAsync無効時平均shotとPrototype値を基に再構成。Shipping msを別Scene / 別Resolutionへ一般化しない。*

## LOD — Strand数ではなく「画面上で発生する仕事」を制限する

### Asset Load時のStrand上限

Strand順序をRandomizeし、LOD時はBufferのtailを捨てる。Strand数を減らした分はThicknessを増やしてHair shapeを維持する。

Source例:

- PC High / Series X / PS5: **最大65k strands / asset**。
- PC Low / Series S / Steam Deck: **最大32k strands / asset**。

Small Hair Modelは削減効果が小さく見た目への影響が大きいため、一律に同じ割合で減らさない。

### Screen-space Segment Density

毎Frame、Hair Modelのscreen areaを使ってStrand数を調整する。Sourceの上限は**64×64 tileあたり2000 segments**。さらにVisible Hair全体を**2 million segments**でClampし、超えた場合は各ModelのStrand数を比例的に落とす。

これによりPer-vertex calculationとMemoryへHard upper boundを置く。

Far ModelではStrand内のevery other vertexをskipしてShaded Vertex数を半減できる。ただしPixel Coverageは変わらないため、Source自身が「Rasterization costには効かない」と明記している。

## Simulation — 詳細SolverではなくRendering入力として理解する

Sourceが提示するSimulationはPBDで、Müllerらの*Fast Simulation of Inextensible Hair and Fur*を基礎にする。

- 全Strand / 全Vertexをsimulate。
- OutputはLocal Position、Velocity、Density Voxel Grid。
- Head joint movementを反映するが、Body GeometryとのCollisionは行わない。
- Head Collision用にPrebuilt SDFを持ち、Source例は**0.25 MB / head**。
- SimulationはArtistがasset単位でOptionalにできるが、Hair Shadow on Skinを使うassetでは必要。

Density GridはCollisionだけでなくHair Shadow計算にも利用される。

## Root Skinning — Parent Mesh Triangleへ直接Bindingする

Import時、各Strand RootについてParent Mesh上のclosest triangle、barycentrics、tangent frameを求める。

```cpp
struct hairRootSkinningInfo_t
{
    uint32 idxTriangle;
    uint32 barycentrics;      // packed x/y, z reconstruct
    uint32 triangleNormal;    // octahedral encoded
    uint32 triangleTangent;   // octahedral encoded
};
```

Parent Mesh LODごとにTriangle indexが変わるため、Sourceでは5 Mesh LOD分を持ち**80 bytes / strand root**としている。

RuntimeではHead Meshをpre-skinし、そのTriangleからHair Vertexを変換する。Post-transform resultはGlobal Cacheへ置き、Rasterization / Shading / Composition / Motion Vectorで再利用する。

Source例では2 million verticesで**32 MB**、Low specは1 million vertices。Series Sで平均**0.17 ms**、Memory Bandwidth boundと説明されている。

## Culling — General-purposeだけでなくContent-specific constraintも使う

SourceはFrustum / Occlusion / Fedoraの3系統を組み合わせる。

- Frustum Culling。
- 1/16 downscaled depthを使うOcclusion Culling。
- Indiana JonesのHat clipを避ける**Fedora Culling**。

Fedora CullingはExclusion BoxでHat上のSegmentを落とし、そのBoxからSphere領域をくり抜いてHat直下の必要Hairを残すContent-specific heuristicである。

Visible SegmentはAtomicでbitを上げるが、Wave Intrinsicsでまとめ、実Atomic writeをwaveあたり1回へ減らす。同じ段階でVisible Segmentの実Screen Boundsも求め、後段Visibility Atlas allocationへ使う。

## Software Rasterizer — Small PrimitiveとAsync Computeを優先する

Hair Segmentはpixelより細いことが多く、SourceはHardware Rasterizationがsmall primitiveでsuboptimalになりやすい点を理由の1つに挙げる。加えて、可能な限りAsync Computeへ寄せたいことと、Anti-aliased Lineを直接制御したいことから、Short Line Segment向けConservative Software Rasterizerを採用した。

各Laneが1 Segmentを受け取り、SegmentをTrapezoidとして2D LoopでRasterizeする。

1. Pixel Coverage計算。
2. Full precision Scene DepthとのDepth Test。
3. Visibility BufferへAtomic Write。

初期版はDependent Read、Cache miss、Lane Divergence、Multilayer Atomicが重く、単純なSoftware RasterizerをComputeへ移しただけでは速くならなかった。

## Layered Visibility Buffer — Front 3 SamplesとTotal Coverageに分ける

1 Pixelにつき、Depth順のFront **3 layers**と、全Fragmentを足し込むAdditive Coverageを保持する。

初期64-bit payloadでは、3×64-bit + 32-bit coverageとなり、1080pで**56 MB**。そこでPayloadを32-bitへ縮小した。

### 32-bit Payload

- **22 bit**: Segment Index。
- **10 bit**: Depth。

10-bitではScene Depthを表せないため、Hair Model Bounds内でDepthをLinearize / Renormalizeし、Hair Model内のsorting用途へ限定する。Sourceは少数のZ-fighting artifactが出るが目立ちにくかったとしている。

Model IndexをPayloadへ入れる余地がないため、異なるHair Modelを同じVisibility regionへ書かないことがArchitecture Constraintになる。

### Tiled Visibility Atlas

Full-screen bufferではなく**64×64 pixel tile**のAtlasを使用する。

- Visible SegmentのScreen BoundsからHair ModelごとにTileをallocate。
- 全SegmentがculledならAllocationしない。
- Hair Modelごとに別Atlas regionを持つ。
- SourceのAtlas capacityは**2 million pixels / 32 MB**。
- Tile不足時はModelごとにResolutionをdownscaleし、Rasterize pixel数にもupper boundを置く。
- ResolveはPoisson-disk sampleを使いStochasticに行い、Downscale pixelationを目立ちにくくする。

![Layered Visibility Atlas and Wave optimization](./images/hair__visibility_wave_reconstructed_ja.svg)

*図: 32-bit Payload、64×64 Tile Atlas、Wave Request StackをSource内容から再構成。*

## Coverage — Front 3 Fragment以外を捨ててもOpacityを失わないようにする

Front 3 layersだけではDense HairのOpacityを表せないため、全FragmentのCoverageを別Bufferへ`atomicAdd`する。

Composition時はAdditive CoverageからAlpha-blended Total Coverageを近似する。SourceのShipping式は次のQuadratic approximation。

```hlsl
float x = additiveCoverage / 1024.0f;
float totalCoverage = saturate(
    x - 0.5f * x * saturate(0.5f * x)
);
```

Sourceでは5th-degree polynomialの方がNumerical Fitは良いが、Quadraticの方が安く、見た目もややOpaque / Volume-richになるためShippingしたとしている。

## Early Cull — Last Layerより後ろなら高価なAtomic Chainを避ける

Front 3 layersの最後をnon-atomic loadし、Incoming Fragmentがそれより後ろなら3 LayerへのAtomic writeをskipする。一方Additive Coverageは更新する。

Atomic writeとnon-atomic readを同じlocationで扱う点をSource自身がSpecification上の“grey area”と表現し、対象Hardwareでは問題を確認しなかったとしている。Dense HairではRasterizationを**最大約50%**高速化した例がある。

この値は特定Contentでの最大例であり、一般的なSpeedup保証ではない。

## Wave Divergence — Global Memory OperationをLaneごとに待たせない

初期Rasterizerは平均で半分以上のLaneがinactiveになるほどDivergenceが大きかった。

Sourceの改善は2段階。

### Loop Flattening

Nested LoopをFlattenし、Laneごとに異なる進行を許す。これだけでDivergenceを約10 percentage points改善した。

### Pixel Request Stack

Depth TestやVisibility Writeをその場で実行せず、Wave専用のLDS StackへPixel Requestを積む。Stackに十分なRequestが溜まったらWave全LaneでHeavy Operationをまとめて実行する。

ShippingではDepth Test用とActual Pixel Write用の**2 stacks**を使用。各Waveに`waveSize * 2` request分を予約し、Wave同士でLDS領域を共有しないためGroup BarrierではなくWave Barrierで済ませる。

Source結果では、Flatten後からさらにDivergenceを約25 percentage points減らし、Raster Shaderはおおむね**約2倍高速化**した。

LDSを増やし過ぎるとOccupancyが落ちるため、32-bit PayloadへのPackingはMemory削減だけでなくRequest Stack成立条件でもある。

## L2 Locality — RasterとShadingで最適なOrderは違う

LODのためStrand順序をRandomizeした結果、隣接SegmentがScreen上では離れ、Visibility Atlas writeのL2 hit rateが悪化した。

Rasterization前にはScreenをBucketへ分けGlobal Counting Sortを行い、同じWorkgroupのSegmentをSpatially closeにする。Sourceでは**100 µs未満**の例を示す。

さらにWorkgroup内でMorton orderへSortする追加最適化も行ったが、効果と最適Group SizeはGPU依存であり、Source自身がMeasureするよう注意している。

Shadingは逆にStrand-space dataを連続して読みたいので、Raster用Spatial Orderのままでは不利になる。そこでVisible Segmentを“natural” orderへ戻す。**1つのOrderを全Passで共有しない**のが重要なDecisionである。

## Shading — MarschnerをPer-vertexへ落とす

StrandはPer-vertexでShadeし、Interpolationして使う。Single-strand scatteringはMarschner modelを基礎とし、Glintは含めない。

- `R`: Untinted Reflection。
- `TT`: Backlitで目立つTransmission。
- `TRT`: Tinted second reflection。
- Karis / TafuriのReal-time approximationを利用。
- Multiple scattering approximationを追加。
- Artist control用に各Pathへnon-PBR scalarを追加。

Sourceの焦点はBRDF式そのものより**Self-shadowingを全Lightで安く成立させること**にある。

## Self-shadowing Decision Trail — Runtime exactnessよりContent特性を使う

Marschnerの`R` / `TT`は多くのLight directionで強く、Self-shadowingが無いとHairが過度に明るくなる。しかもProductionではShadowを持たないLightも使えるため、Shadow-casting Lightだけへ依存できない。

検討された方式は次の通り。

| Approach | 利点 | Sourceでの問題 |
|---|---|---|
| Deep Opacity Maps | High-frequency quality | LightごとにHairを追加Rasterize、High-res / Multi-channel Memoryが必要 |
| Density Volume Raymarch per Light | 追加Raster不要、Memory追加が小さい | Light数にScale、High-frequency shadowが弱い。Groomによって256³級Densityが必要 |
| Stochastic Density Visibility Probe | Light数からDecouple、SH/SGへencode可能 | Series Sの単一Hair Piece例で約6 ms。Quality / Grid Resolution trade-offが大きい |
| Offline Software Ray Tracing | Light数に依存せずHigh-frequency visibilityをRuntime lookup化 | Deformationに完全追従せず、Strong WindなどでArtifactが出る |

Shippingでは、多くのGroomが比較的Short / Staticで、Self-shadowingに重要なLocal NeighborhoodがWindでも大きく変化しにくいというContent特性を利用し、**Offline Software Ray TracingでStrand visibilityをBake**した。

Parent MeshもTrace対象に含めるため、HairはHeadによるOcclusionも持つ。SourceはStrong Wind時のArtifactを認めつつ、対象Contentではacceptableだったとしている。

## Precomputed Visibility × LOD — 削除したStrandの“Ghost”が残る

Precomputed VisibilityはFull Strand ModelでBakeされる。一方LODはRandomized Strand Bufferの一部を落とすため、既に消えたStrandによるOcclusionがVisibility dataには残る。

つまりLOD後に**見えないStrandがVisible Strandをshadowする**。理想はLODごとのrebakeだが、連続的なStrand LOD数だけBakeするとMemoryが成立しない。Sourceはこの点でClassic Fixed-step LODの方が相性が良い可能性を示している。

このFailureは「Precomputed Self-Visibilityが一般に正解」ではなく、Static / Short GroomというShipping Contentへ合わせたTrade-offであることを示す。

## Hair Shadow on Skin — Full Strand Shadowを再Rasterizeしない

Player CharacterでHairがSkinへ落とすShadowにはSimple sculpted shadow proxy meshを使う。FaceをinvertしてDouble-shadowingを避け、通常Shadow Mapへ描く。

SourceはArtistが作りやすく非常に速い方法として説明しており、Full Strand GeometryをLightごとに再Rasterizeする設計ではない。

## Composition — Hairを独立OIT SystemにせずBlended Geometryへ戻す

各Hair ModelはVisibility Atlas上で別領域を持つため、CompositionもHair Model単位。Camera-facing Quadを1 modelごとに描き、Particles / Glassなど他のBlended GeometryとBack-to-front順で処理する。

SortingはDepth-basedだがHeuristic biasを持つ。

- Facial HairはMain Hair Pieceより必ず手前になるようLarge bias。
- その他Hairは近いParticleより前に出すためSmaller bias。
- Glassを含む複雑caseではManual tweakが必要。

したがってSourceのCompositionはPerfect OITではない。

## Front 3 SamplesからRadianceをReconstructする

各PixelでLighting情報を持つのはFront 3 Samplesだけ。一方Total Coverageは全Fragment分ある。

CompositionではFront 3を通常のAlpha Blendとして扱い、残りCoverageのRadianceは既存SampleのWeighted Sumで近似する。奥側Sampleをやや強く重み付けするのは、失われたSampleがFront 3より奥にある可能性が高いため。

Near viewではFront 3だけで十分なDetailが得られ、DistanceではReconstructionの寄与が増える設計になっている。

## Motion Vector — Conservative RasterとTemporal処理のため位置をFrame跨ぎで保持する

Upscaler / TAA / Motion Blur向けにMotion Vector qualityを重視し、Post-transform Vertex Cacheを圧縮して次Frameへ保持する。

ConsoleとNon-pathtraced PCではPost-transform NDCのX/Yをそれぞれ2 bytesへpackする。SourceはConservative Rasterizerとの組み合わせでは十分だったとしている。

一方ConservativeでないRasterizationではTAAによるHair reconstruction依存が強くなるため、Memoryを許容できるならFull Precisionの方がImage Clarityに有利だというSpeaker recommendationもある。

## Memory — Runtime BudgetをContent-independent / Asset-dependentに分ける

SourceのXbox Series S / Low PC設定ではContent-independent allocationが**131 MB**。

- Simulation data: **69 MB**。
- Render data: **62 MB**。
- Render側の内訳例にはVisibility Atlas 32 MB、Vertex post-transform cache 16 MB、Shading points 4 MB、Previous-frame positions 4 MBなどが含まれる。
- High specはStrand上限を増やすためRender dataを**90 MB**まで許容。
- Single LOD0 Hair AssetはSource例で**約10–30 MB**。

Hair Asset Geometry StreamingはShipping時点で未実装。SceneによってAsset-dependent memoryが変化するため、SourceはFuture WorkとしてSimulation requirement削減とAsset Streamingを挙げる。

## Production Lessons

この講演の中心は「Strand Hairが常に安い」という主張ではない。SourceのConclusionは、Current-gen hardwareでPrimary Hair Solutionとして成立し得るが、**Pick your battles**と明示的なWorst-case upper boundが必要、というもの。

成立させた要素は相互依存している。

- Artist workflowを二重化しないため、Strandをfallback扱いしない。
- Strand / Segment / Tile / Pixel / MemoryへHard upper boundを置く。
- Small PrimitiveはCompute Software Rasterへ寄せる。
- 32-bit PayloadでMemoryとLDS occupancyを両方改善する。
- Divergent Heavy OperationをWave Request Stackでまとめる。
- RasterとShadingで別Sorting orderを使う。
- Self-shadowはContent特性を利用してRuntime workをOfflineへ移す。
- Async ComputeでUniform Hair workloadをGraphics QueueへOverlapする。

Sourceは最後にDynamic Hairについて、Performanceとより良いHair Movementの間にまだTrade-offがあり、60 FPS targetへ向けて追加最適化が必要だとしている。

## 情報境界

- 本Noteの数値は*Indiana Jones and the Great Circle* / MOTORの特定Production Configuration。`65k / 32k strands`、`2000 segments / 64×64 tile`、`2M segments`、`32 MB Atlas`などを一般的なHair Systemの最適値として扱わない。
- Shipping TimingはSource掲載の平均shot / Resolution / Platform条件。別Sceneや別GPUへの性能保証ではない。
- Prototype `8.4 ms + 2.6 ms`とShipping値は別実装段階であり、単純Speedup ratioへ変換しない。
- Deep Opacity / Density Raymarch / Stochastic Probeの比較はこのTitleのContent / Budgetに対する判断であり、手法自体の一般的優劣ではない。
- Offline Self-VisibilityはShort / relatively static groomに成立した近似。Long HairやLarge Deformationへ同じ品質を保証しない。
- 32-bit Payloadの10-bit DepthはHair Model Bounds内sorting用であり、Scene Depth精度の一般的推奨ではない。
- Last-layer Early Cullのnon-atomic read + atomic write混在はSource自身が“grey area”と説明している。API / GPU全般で安全と一般化しない。
- CompositionはBack-to-front + bias heuristicであり、完全なOITを実現しているわけではない。
- SourceはHair SimulationとHair Path Tracingを講演の主要対象外としている。本Noteも不足部分を外部知識で埋めていない。

## Source内で参照される主な先行研究

- Taillandier / Valdes — *Every Strand Counts: Physics and Rendering Behind Frostbite’s Hair*。
- Müller / Kim / Chentanez — *Fast Simulation of Inextensible Hair and Fur*。
- Ishihara / Mishima — *Resident Evil 4 Hair Discussion*。
- Marschner et al. — *Light Scattering from Human Hair Fibers*。
- Karis — *Physically Based Hair Shading in Unreal*。
- Tafuri — *Strand-based Hair Rendering in Frostbite*。
- Yuksel / Keyser — *Deep Opacity Maps*。
- Jansson et al. — *Real-Time Hybrid Hair Rendering*。
