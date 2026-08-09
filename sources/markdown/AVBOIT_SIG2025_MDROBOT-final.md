# Adaptive Voxel-Based Order Independent Transparency（AVBOIT）

<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
tags: Transparency, OIT, AVBOIT, VBOIT, Voxel, Extinction, GPUAtomics, VFX
level: algorithm / production implementation
engine: Call of Duty / General OIT architecture
source_format: PDF
language: ja (technical identifiers preserved in English)
source_scope: AVBOIT_SIG2025_MDROBOT-final.pdf, 136 pages, SIGGRAPH 2025 Advances in Real-Time Rendering in Games
coverage_status: full_primary_pdf
-->

> **Knowledge Note V2**: Activision Central TechnologyによるAVBOIT講演を、OITの理論分類だけでなく、Call of Dutyで捨てた方式、Atomic voxelization、Overflow処理、Occupancy Prepass、Zero-Transmittance Cull、Adaptive Depth Warp、Production導入後のContent問題、Platform performanceまで追えるよう再構成した日本語技術資料です。

## この資料で分かること

- Transparencyを「描画順のsort」ではなく、view ray上の**Transmittance Integral approximation**として捉える設計。
- Exact / Stochastic / Weighted Blend / MBOIT / WBOITが、Memory・Bandwidth・Depth Complexity・Shift invarianceのどこで破綻するか。
- Call of DutyでManual Sort / CPU Sortと9-layer A-Bufferを運用した結果、何がProduction問題になったか。
- VBOITが透明EventをView-space VoxelへExtinctionとしてsplatし、Integration LUTを生成するPipeline。
- `alpha → extinction = -log(1-alpha)`変換によって、Multiplication問題を`InterlockedAdd`へ変換する方法。
- 8-bit packed sliceのcarry / overflowを、Spinlockで正確に直すのではなく**最初のoverflow depth**を記録して高速に扱う方法。
- RGB extinctionを1 U32 atomicへpackする設計。
- Point / Linear splatting、sampling bias、slice overlapが生むArtifact。
- Sparse occupancyを使ったClear / Integration最適化とZero-Transmittance Depthによる透明・Opaque draw culling。
- VBOITの「固定slice精度」問題を、Depth Warp LUTでoccupied rangeへ物理解像度を再配分する**Adaptive VBOIT**。
- MBOIT / WBOIT / AVBOITを同じFrameworkで比較した4K PS5 performance。
- RGB OITの追加cost、Gen8 / Low-spec GPUへのscaling。
- Environment Art / VFX / 3D UIで、OIT導入後に何が楽になり、何が新しい問題として残ったか。

## 原資料カバレッジ

| Source範囲 | 主題 | 本文Section |
|---|---|---|
| pp.1-20 | Transparency問題、Exact / Stochastic / Weighted / Transmittance Integral分類 | 問題設定 / OIT Architecture |
| pp.21-26 | Call of Duty Manual Sort / CPU Sort / Black Ops 4 A-Buffer / 新要件 | Production History / 採用要件 |
| pp.27-45 | MBOIT / WBOIT比較、Depth Complexity / Shift invariance失敗 | 捨てた案 / Decision Trail |
| pp.46-61 | VBOIT basic pipeline、Depth distribution、Atomic Extinction、Packing、Overflow、RGB | VBOIT Implementation / Data Layout |
| pp.62-74 | Integration、Splat / Sample aliasing、Scalar/RGB slice occupancy | Integration / Failure Mode |
| pp.75-85 | Tiled occupancy prepass、Sparse clear/integrate、Zero Transmittance early-out | GPU Optimization / Culling |
| pp.86-97 | Same-slice overlap fail、Linear splat、Adaptive VBOIT、Depth Warp LUT | Failure / Adaptive Resolution |
| pp.98-110 | MBOIT / WBOIT / AVBOIT shared test、4K PS5、RGB practical cost | 性能 / Performance |
| pp.111-117 | Production impact、Manual Sort expectation、3D UI、Gen8 / low-spec | Production運用 / Constraints |
| pp.118-122 | Conclusion、Distortion拡張、Motion Vector / DOF、Sparse Voxel future work | Extensions / Future Work |
| pp.126-136 | Bonus: RGB color approximation、self tint、fog skew、self correction | RGB Approximation Failure / Memory-constrained path |

## 情報境界

- **Primary Source**: Google Driveの `AVBOIT_SIG2025_MDROBOT-final.pdf` 136ページをraw fileで取得し、text layerを全抽出してSection coverageを確認。
- 本資料のPerformance値はSourceに記載されたPS5 / PS4 / GTX1060等の特定条件。現在のEngine・Hardwareへ一般化しない。
- MBOIT / WBOIT等の論文詳細は講演が説明した範囲だけを保持し、各Paperから別Factを混ぜていない。
- 「AVBOITが常にNo OITより速い」という意味ではない。Sourceの表でもBase AVBOITはNo OITより高costで、Zero-Transmittance CullやContent条件によって差が縮む。
- BonusのMemory-constrained RGB approximationは完全RGB extinctionと同じ結果ではなく、Fog color skew / Self tint等のFailureを持つ。
- Unity / Unreal固有のRenderPass実装はSource外なのでここでは追加しない。

## 1. 問題設定 - Transparencyは「Sort」だけの問題ではない

GameではGlass、VFX Mesh、VFX Card、Smokeなど多数のTransparent Surfaceを扱う。

通常のAlpha Blendはorder-dependentであり、Painter's Algorithmならback-to-front順へ並べる必要がある。正確だが、pixelごとに重なるN個のEventの順序を解くことは高cost。

OIT研究はSource内で大きく3系統へ整理される。

### Exact OIT

例:

- Linked List
- Depth Peel
- Bounded A/K Buffer

正しい順序を保持できる一方、Memory / Bandwidth / Synchronizationが重い。

### Stochastic OIT

Alphaに応じてDitherし、Spatial / Temporal Supersamplingで収束させる。CheapだがScenario依存が大きい。

### Approximate Weighted Blend

Weighted Sum / Weighted Average / Weighted Blended OITなど。

低costでGame向きだが、Weight functionのtuningがad-hocになりやすく、Occlusion functionを正確に表現しにくい。

## 2. OIT Architecture - Transmittance Integralとして見る

講演の重要な視点は、Transparent Eventを直接sortする代わりに、Depth方向の**Transmittance Function**を近似すること。

```text
Transparent Events
      ↓
Low-resolution Transmittance / Extinction representation
      ↓
Depth方向へIntegral
      ↓
Full-resolution Transparency Drawでdepth sample
      ↓
Resolve
```

この系統に、

- Transmittance Function Mapping
- Moment-Based OIT（MBOIT）
- Wavelet-Based OIT（WBOIT）
- Voxel-Based OIT（VBOIT）

が位置する。

「Eventのlistを並べ替える」のではなく、**Ray上でどれだけ光が残るかを表す関数を圧縮して持つ**と考えると、各方式のFailureが理解しやすい。

## 3. Call of Duty Production History - Manual Sortは速いが運用が重い

Call of Dutyの現行系ではSource上、

- Emitter / Material / MeshへManual sort order
- CPU sort
- Inter-emitter sorting
- Blend Add RGB
- Flare culling用8-bit accumulated alpha

などを利用。

長所は速さとMemory overheadの小ささ。

短所は、

- Labor intensive
- Sometimes doesn't work

と明記される。

つまりRender costは低くても、Content creatorが**「どのEffectをどの順序に置くか」を継続的に管理する人的cost**が高い。

## 4. 捨てた案 - Black Ops 4の9-layer A-Buffer

Black Ops 4系ではExact sortingとして9-layer A-Bufferを使用。

Sourceの4K Memory estimate:

| Variant | Sum bits / pixel | Memory @4K |
|---|---:|---:|
| Monochrome | 512 bits | 約530 MB |
| RGB | 728 bits | 約754 MB |

さらに、

- MeshはUAV raster
- Overflow時は1 layerへblend fallback
- VFXはSoftware CS raster + A-Buffer sort / resolve
- Adaptive Transparency OIT structureも生成

という複雑な構成。

Shipped titleで使えた実績はあるが、後のContentでは問題が増えた。

- Current non-OIT比 **2.5x超**のPerformance hit
- Software Raster pathのMaintenance cost
- Camera-oriented card以外のModern VFX増加でA-Buffer overflowが増える
- Multi-resolutionのsimple supportがない
- 4K / RGBではMemory / Performanceがprohibitive

この経験が「Exactであること」より、**Productionで維持できる近似方式**を求める理由になる。

## 5. 採用要件 - Gameplay Occlusion / RGB / Long Distance / Cost

新方式で特に重要とされた要件:

- **Occlusion**: Smoke grenadeによるvisibilityはGameplay feature。
- **Polychromic Transparency**: Colored glassを多用。
- **Long-distance robustness**: Open World / long sightlineで破綻しにくい。
- **Memory / Performance**: Multi-platform productionで成立する。

他GameでWeighted OIT / MBOIT / Bounded A-Bufferが使われていても、Call of Dutyではこの組合せを満たす必要があった。

## 6. MBOIT Failure - Depth Complexity invariantではない

Moment-Based OITはTransmittanceをMomentから復元する。

通常Sceneでは良い結果を出せるが、thin opaque / near-opaque featureのstep-like transmittanceを有限Momentで表現するのが難しい。

SourceではSmoke GrenadeのDepth Complexityが増えるにつれTransmittance curveが変形し、背景Occlusionが不安定になる例を示す。

必要だったのは、Event数が増えても関数表現そのものの意味が大きく変わらない **Complexity invariance**。

## 7. WBOIT Failure - Shift invariantではない

Wavelet-Based OITはDepth separationでMBOITより良い場面を持つ。

ただしWavelet basisはDepth shiftに対して不変ではない。

CameraやSurfaceが移動してEventがfrequency boundaryを跨ぐと、OcclusionがoscillateするようなArtifactを生む。

新方式へ要求された条件:

- Complexity invariant
- Shift invariant

これがVoxel representationへ進むDecisionになる。

## 8. VBOIT Pipeline - View-space VoxelへExtinctionを集約

Volumetric Fogと似た発想でCamera FrustumをDepth sliceへ分ける。

基本:

1. Depth distributionを生成。
2. Extinction VolumeをClear。
3. Transparent Eventをlow-resolution volumeへSplat。
4. View ray方向へExtinctionを積分し3D LUTを生成。
5. Opaqueを描画。
6. Transparencyを任意順序で描画。
7. Surface depthでIntegrated ExtinctionをsampleしResolve。

![Adaptive voxel depth distribution（page 49）](./images/avboit__049_ja.svg)

*図: Adaptive voxel depth distribution（page 49） — **原資料の技術内容を基に日本語で再構成***

## 9. Depth Distribution

Parametric logarithmic curveでNearへ高いDepth precisionを配る。

調整parameter:

- Far plane
- Linearization factor
- Slice count

Sourceでは128 / 1024 slicesの例を示し、Slice countとLinearization factorを一緒に変えることでNear CameraのSpatial slice resolutionを概ね一定に保ちながらFar coverageを伸ばす。

ただしFixed slice countには後述する「同じsliceへEventが重なる」Failureが残る。

## 10. Technical Detail - AlphaをExtinctionへ変換してAtomic Addする

Raster MRTでTransmittance `(1-alpha)`をMultiply accumulationする方法は可能だが、Array SliceへのRaster制約やCamera-facing quad制限がある。

VBOITはAtomic voxelizationへ移る。

Multiplication用Atomicはないため、AlphaをLog-space Extinctionへ変換する。

```hlsl
float extinction = saturate(
    -log(1.0 - alpha) /
    -log(1.0 / ((float)VBT_EXTINCTION_BIT_MASK)));

uint depthSlice = depth * (float)VbtGetVoxelSliceCnt();
uint uintExtinction =
    ((float)VBT_EXTINCTION_BIT_MASK) * extinction + 0.5;

InterlockedAdd(vbt[uint3(coord, depthSlice)], uintExtinction);
```

原理的には、

```text
Transmittance multiplication
    ↓ -log
Extinction addition
```

へ変換することで`InterlockedAdd`を使える。

1080p / PS5 / 17M overdraw pixels:

| Splat | Time |
|---|---:|
| MRT MUL | 0.75 ms |
| U32 Atomic | 0.91 ms |

Atomicは少し高いが、Mesh / VFXをより一般的にvoxelizeできる。

## 11. 8-bit Packing - Memory削減とCarry問題

U32 / sliceではMemoryが大きい。

そこで4つの8-bit sliceを1 U32へpackする。

問題:

1. 8-bit valueのOverflow
2. Integer AddのCarryが隣Wordへ漏れる

正確なSaturating Addを`InterlockedCompareExchange` loopで実装できるが、SourceではReference versionが **2x-10x expensive**。

Spinlock方式をそのままProductionへ入れるのは高cost。

## 12. Decision - Overflowを「直す」のではなく最初の飽和Depthだけ覚える

重要な観察:

> Ray integrationではTransmittanceが0まで飽和したDepthより後ろのExtinctionは最終画像へ影響しない。

そこでPacked 8-bit内でOverflowが起きたら、

- `InterlockedMin`で最初のOverflow Zを記録
- Integration時にそのDepthでSaturate
- それより後ろをStop

する。

これによりCarryで後ろのwordが壊れても、その領域を読む前にRayを終了できる。

「Overflowを完全に防ぐ」のではなく、**最終Integralに不要な領域として無効化する**設計。

既存Sourceの計測では、CompareExchange spinlockが約1.95 msまで上がるのに対し、Overflow-Min方式はAtomic pathの約0.91 ms級を維持する。

## 13. RGB Extinction - 1 AtomicにColorを詰める

Colored GlassにはRGB transmittanceが必要。

RGB fieldをU32へpackしsingle atomic updateを維持する。

Sourceでは最初8-bit field間にoverflow bitsを挟む案を示し、最終的にはcarry保護のため10-bit fieldへ8-bit valueを入れる。

代表Performance:

| Method | Time |
|---|---:|
| MRT 8UNORM MUL | 0.75 ms |
| MRT 10R10G10B MUL | 0.81 ms |
| U8 Overflow Min | 0.91 ms |
| RGB 10/10/10 Overflow Min | 0.95 ms |

RGB化による追加costはあるが、single U32 atomicを維持し、SourceごとにScalar / RGB Bufferを分けることで不要なRGB costを避ける。

![AVBOIT integration process（page 61）](./images/avboit__061_ja.svg)

*図: AVBOIT integration process（page 61） — **原資料の技術内容を基に日本語で再構成***

## 14. Integration CS

Compute Shaderで全Depth sliceをfront-to-backに走査し、Integrated Transmittance LUTを作る。

- Extinctionを加算
- Transmittanceへ変換
- Saturation / Overflow depthでstop

という流れ。

Source captureではScalar / RGB Extinction BufferともZ occupancyが非常にSparseであることが示され、これが後半のOptimizationへ繋がる。

## 15. Failure Mode - Splat Aliasing

Point SplatではEvent depthがSlice boundaryを跨いだ瞬間、Extinctionが別Sliceへjumpする。

Camera / Geometryの微小移動がDiscreteなOcclusion変化になりAliasする。

対策は**Linear Splatting**。

- Fractional Zに応じZ / Z+1へExtinctionを分配
- Scalarは2 destination
- RGBも同様

1080p PS5 / 17M overdrawのSource例では、

| Method | Time |
|---|---:|
| Mono Point | 0.75 ms級 |
| Mono Linear | 0.81 ms級 |
| RGB Point | 0.91 ms級 |
| RGB Linear | 0.95 ms級 |

と、小さい追加costでDepth quantization artifactを減らす。

## 16. Failure Mode - Sampling Alias / Self Occlusion

Splat pointとResolve時Sampling pointが一致しないと、同じSurfaceが自身のExtinctionをsampleしてSelf Occlusionする可能性がある。

SourceではHW Linear samplingとDepth biasを組み合わせ、Scalar / RGB sliceでInterpolationを扱う。

ただしSampling改善だけでは**複数Eventが同じSliceへ重なる問題**は解決しない。

## 17. GPU Optimization - Tiled Depth Occupancy Prepass

Extinction Buffer captureを見ると、Depth / Screenとも空き領域が多い。

そこでLow-resolution occupancy bit bufferを先に作る。

- XY: Extinction resolutionの **1/8**
- Z: 1 bit / virtual slice
- U32へpacking
- Bounding box / quadをCSでconservative rasterize / voxelize
- Scalar / RGBを分離

Sourceの傾向:

- 多くのVFXはScalar
- 多くのMeshはRGB

このoccupancyをClear / Integration / Resolve optimizationで共有する。

## 18. Sparse Clear / Integration

1440p targetのRGB OIT例:

- Scalar Extinction: `320 × 180 × 32 UINT32`（8/8/8/8 packed）
- RGB Extinction: `320 × 180 × 128 UINT32`（10/10/10 packed）
- Integrated Extinction: `320 × 180 × 128 RGBA8`
- Total: **66.5 MB**

Full Volumeを全部clear / integrateする代わりにOccupancy bitをWave単位で読み、Empty regionをskip。

| Pass | Full | Occupied only |
|---|---:|---:|
| Clear | 0.153 ms | **0.010 ms** |
| Integrate | 0.200 ms | **0.040 ms** |
| Total | 0.353 ms | **0.050 ms** |

Clear / Integration costを物理Volume sizeではなく**実際のspatial occupancyへ近づける**のがポイント。

Async Compute candidateとも説明される。

## 19. Zero-Transmittance Depth - 完全に見えない後方Drawを止める

Extinction Integralが十分大きくなりTransmittanceが0とみなせるPixelでは、それより後ろの、

- Transparent
- Opaque

を描画する必要がない。

Integration Jobで最初のZero Transmittance sliceを保存し、Screen TileごとにConservative depth quadを生成してDepth Bufferへ書く。

SourceはFullscreen `SV_DEPTH` writeより、Tile Quadを`DrawIndirect`する方式が速いとする。

4K Depth Buffer / 480×270 ZeroTransmittance / PS5:

| Pass | Quad approach | SV_DEPTH fullscreen |
|---|---:|---:|
| Spawn | 0.004 ms | N/A |
| Depth Draw | 0.010 ms | 0.200 ms |
| Total | **0.014 ms** | **0.200 ms** |

Tile sizeは最低16×16を使い、Compressed Depth / HiZ benefitも得る。

## 20. Zero-Transmittance Cullの実測

VRS 4K / RGB VBOIT 480×270 / PS5例:

| Metric | VBOIT | VBOIT + ZeroTrans | Alpha Blend |
|---|---:|---:|---:|
| Transparency Raster | 2.035 ms | 1.780 ms | 1.730 ms |
| Total | 1.980 ms | **1.742 ms** | 1.730 ms |
| Transparent Pixels Drawn | 21,276,176 | **18,922,855** | 21,276,176 |
| Opaque Pixels Drawn | 2,759,432 | **1,867,980** | 2,759,432 |

Cull用0.014 msを払っても、後方Transparent / Opaque Draw削減でBase VBOITとの差を回収できる。

## 21. Failure - 同じSliceに複数Eventが重なる

VBOITの大きなFailureは**Depth separationがslice resolutionに制約される**こと。

2 Surfaceが十分離れて別Sliceなら正しくOcclusionできるが、同じSliceへ重なるとExtinctionが混ざり、Event orderを区別できない。

Point Splatでは特に明確。

Linear Splatはweightで多少分離しArtifactを弱めるが、完全には解決しない。

Sourceの結論:

> Precise resultには「必要な場所へ十分なsliceを与える」必要がある。

ここからAdaptive VBOITへ進む。

## 22. Adaptive VBOIT - Sparse DepthへResolutionを再配分する

VBOIT BufferはDepth方向にもSparse。

さらにVoxel methodは空き区間でDataが存在しないため、そのDepth rangeへ同じphysical slice densityを割く必要がない。

既にOccupancy Prepassがあるので、どこが空かは分かっている。

この情報から**Depth Warp LUT**を生成する。

### 22.1 Virtual Z Coverage

高いVirtual slice resolutionでZ occupancyを集計。

### 22.2 Prefix Sum / Compaction

Occupied rangeをPrefix Sumで詰め、空きDepth intervalを圧縮する。

### 22.3 Filterable boundary

Occupied rangeのbegin / endをfilterable pointとしてmarkし、Empty rangeを跨いだLinear Filteringが誤ったExtinctionを混ぜないようにする。

### 22.4 Physical Sliceへfit

Physical slice数へ収まらなければ、Virtual resolutionやLog Depth Curveを下げて再調整。

結果として、**同じMemory poolを、Eventが存在するDepthへ集中させる**。

![RGB AVBOIT performance results（page 100）](./images/avboit__100_ja.svg)

*図: RGB AVBOIT performance results（page 100） — **原資料の技術内容を基に日本語で再構成***

## 23. Adaptive VBOITの設計意味

Depth Warp LUTは、

- Sample cost: Sourceではほぼ0追加
- Generate cost: Sourceではほぼ0追加
- Integration cost: occupied slicesに比例

という性質を狙う。

Physical Memory量を固定したまま、Scene contentに応じてDepth precisionを変えるため、**Memory ↔ PrecisionをDynamicに交換**できる。

このAdaptive化が固定Voxel Gridのsame-slice overlap問題への本命対策。

## 24. 性能 / Performance - Shared Framework比較

MBOIT / WBOIT / AVBOITは同じTransparency Rendering / Resolve frameworkで比較。

- Transmittance Prepass: 1/8 resolution
- 同じDepth bounds
- 同じResolve / Transparency Draw

Memory representationは異なる。

Sourceの1/8 4K比較:

| Method | Write bpp | Read bpp | Sampling | Size | Access |
|---|---:|---:|---|---:|---|
| MBOIT | 10 | 10 | 2×2D | 1.3 MB | dense |
| WBOIT | 8 | 8 | 3×2D | 2 MB | dense |
| AVBOIT | 1 | 1 | 1×3D | 16.8 MB | sparse |

AVBOITはMemory size自体は大きいが、Sparse access / Occupancy skipを活かす設計。

## 25. 4K PS5 Performance - OIT方式比較

Source表:

| Pass | MBOIT | WBOIT | AVBOIT | AVBOIT+Cull | No OIT |
|---|---:|---:|---:|---:|---:|
| Clear | 0.001 | 0.001 | 0.013 | 0.013 | N/A |
| Prepass | 0.196 | 0.199 | 0.204 | 0.204 | N/A |
| Cull | N/A | N/A | N/A | 0.006 | N/A |
| Integration | N/A | N/A | 0.025 | 0.025 | N/A |
| Draws | 5.4 | 5.6 | 5.2 | **4.5** | 4.4 |
| Resolve | 0.108 | 0.108 | 0.108 | 0.108 | N/A |
| **Total** | **5.705** | **5.908** | **5.667** | **4.967** | **4.4** |

Base AVBOITだけを見るとMBOIT/WBOITと同等級だが、Zero-Transmittance CullによるDraw削減まで含めるとNo OITへ近づく。

SourceはMBOIT/WBOIT側についてHardware accelerated clear / zero outputを前提にしたBandwidth favorable設定で比較していることも明記する。

## 26. RGB Practical Performance

RGB sourceだけ追加costを払うようScalar / RGB Bufferを分ける。

SourceではMBOIT / WBOITのRGB化がPrepass / Drawで大きく増えるのに対し、AVBOITはRGB sourceに限定できるため平均追加costを抑えやすいとする。

4K / PS5のpractical total:

| Mode | Total |
|---|---:|
| No OIT | **2.80 ms** |
| AVBOIT Monochrome | 2.95 ms |
| AVBOIT Total Extinction Only | 3.02 ms |
| AVBOIT RGB Transmittance | **3.11 ms** |

Full RGBでもNo OITとの差を約0.31 msに抑えたScene例。

## 27. Long-distance Robustness

150 m long-distance engagementの比較では、

- No OIT: 遠景car occlusionは正しいがbuilding glass orderingが誤る
- MBOIT / WBOIT: Glass / Smokeはある程度解くが、background glassのocclusionを失敗
- AVBOIT: 両問題を解く

という結果をSourceが示す。

Call of Duty要件の「Long-distance robustness」が単なる理論条件ではなく、実Sceneの選定理由になっている。

## 28. Production Impact - Environment ArtではManual Sortが消える

AVBOIT導入後のSource feedback:

### Environmental Art

- No impact / no new bugsという評価
- 既存problemが解決
- Manual sorting不要
- Custom sort-order material不要
- Design時にTransparency orderを考える必要が減る

Render Algorithmの価値をGPU msだけでなく、**Content authoring cost削減**として評価している点が重要。

## 29. Production Failure - VFXは「Manual Sortが効かない」をBugとして報告する

VFXはEnvironmentより物理的に整ったlayeringをしないことが多く、Smoke & MirrorsとしてManual Sortを演出意図に使っていた。

OITへ切り替えるとRecurring bugとして、

- VFX emitters don't sort according to manual sort
- UI doesn't sort correctly

が上がる。

これはAlgorithmが壊れたのではなく、**旧Contentが「不正確なsorting behavior」を演出仕様として利用していた**ため。

OIT導入はRendererだけの変更ではなくContent contract変更になる。

## 30. 3D UIはOITと相性が悪い

一部ContentではVFXを使って2D UIを3D world内へ配置していた。

UIはStrict layering / composition orderを要求するが、OITはまさにそのClose-depth overlapでEvent orderを消すためFailureになりやすい。

Sourceが示す選択肢:

1. 一部SliceをStrict layering用にdedicate。
2. Vertex Shaderでdepthを手動offsetし擬似sort。
3. **推奨**: UIをOffscreen 2D compositeし、完成Textureとして3D worldへ貼る。

最後の方法はUIのcomposition logicをOITの責務から切り離せる。

## 31. Min-spec / Gen8 Performance

SourceはGen8 / Low-spec PCでも似たscalingを示す。

PS4 1080p:

| Case | MBOIT | WBOIT | AVBOIT | No OIT |
|---|---:|---:|---:|---:|
| Transparency | 3.31 | 3.04 | **2.11** | 1.80 |
| VFX | 3.34 | 3.12 | **2.91** | 2.72 |
| Total | 6.65 | 6.16 | **5.03** | 4.50 |

NVIDIA GTX 1060 Cinematic 1080pのSource例:

- AVBOIT RGB Transmittance: **12.2 ms**
- No OIT: **11.2 ms**

AVBOITをHigh-end専用にせず、Gen8 / Low-specでもReasonable alternativeとして設計している。

## 32. Extensions - Distortion / Motion Vector / DOFへTransmittanceを再利用

Once Transmittance Integralが得られると、Colorだけでなく他DataもTransmittanceでweightできる。

Sourceの候補:

- Distortion
- Motion Vector
- Optical depth for DOF
- Refraction
- Scattering

つまりOIT data structureを「Alpha resolve専用buffer」にせず、Transparencyに関係するScreen-space effectの共通weightとして拡張可能。

## 33. Future Work - Sparse Voxel Texture

高Depth precisionは大量Memoryを要求するが、実際のoccupancyはSparse。

Future Workとして、

- Target resolutionでSoftware bounds depth prepass
- OccupancyからVirtual buffer chunkをallocate
- Physical memory overflow時は低いTarget resolutionへ再allocate
- Failしたらresolutionを下げてretry

というSparse Voxel Texture方向を示す。

Adaptive Depth Warpからさらに進み、**Physical memoryをoccupied chunkだけへ割く**構想。

## 34. Bonus - Memory-constrained RGB ApproximationとFailure

Full RGB Extinction Bufferが厳しいPlatform向けに、Monochrome Transmittance Integralを維持しつつFinal colorをaccumulated RGB extinctionでskewする近似案が示される。

ただしこれは完全なRGB OITではない。

Failure:

- Same sliceで異なるColor sourceが重なるとchromaticityが混ざる
- Volumetric Fog scatteringまでcolor skewを受ける
- Surface自身のReflection等がSelf tintする

Self correctionとしてResolve時にself-extinctionを再構築し、自分自身のTint寄与を補正する案がBonusにある。

Memory constrained pathは「RGB bufferを省けば同じ結果」ではなく、**明確な画質Failureと交換する近似**として扱う。

## 35. 検証 / Reproduction

AVBOITを別環境で検証するときは、Sourceの比較条件を分離して再現する。

1. No OIT / MBOIT / WBOIT / AVBOITで同じTransparency Draw / Resolveを使う。
2. Transmittance Prepass resolutionを揃える。
3. Scalar sourceとRGB sourceを分けてcostを計測。
4. Camera movementでDepth slice boundaryを跨がせ、Point / Linear splat aliasingを比較。
5. 2 Surfaceを同一sliceへ近づけ、same-slice overlap failを意図的に再現。
6. Long-distance Smoke / Glassでbackground occlusionを比較。
7. Zero-Transmittance DepthをDebug Viewし、Cull後にVisual artifactが出ないことを確認。
8. `Transparent Pixels Drawn` / `Opaque Pixels Drawn`をCull前後で比較。
9. Occupancy ratioを変え、Sparse Clear / Integrationが本当にscalingするか確認。
10. 3D UI / strict manual layering contentを別categoryとして検証。
11. 4K / 1080p / Gen8でMemoryとGPU msを別々に記録。

特に平均GPU msだけでなく、**Artifact conditionを意図的に作るFailure Test**が重要。

## 36. Decision Trail

```text
Manual Sortは速いがContent運用が重い
    ↓
Exact 9-layer A-BufferはMemory / Performance / Maintenanceが重すぎる
    ↓
MBOITはDepth Complexityで破綻
    ↓
WBOITはDepth Shiftで破綻
    ↓
Complexity / Shift invariantな局所表現が必要
    ↓
View-space VoxelへExtinctionをSplat
    ↓
Atomic Multiplyがない → Log-space Extinction + Atomic Add
    ↓
U32はMemory過多 → Packed 8bit
    ↓
Packed Overflowを正確にlockすると遅い
    ↓
最初のOverflow Depthだけ保存しIntegrationをEarly Stop
    ↓
BufferはSparse → Occupancy PrepassでClear / IntegrationをSkip
    ↓
Transmittance=0以降は描画不要 → Depth Cull
    ↓
Fixed sliceはsame-slice overlapに弱い
    ↓
OccupancyからDepth Warp LUTを作りAdaptiveにsliceを再配分
    ↓
ProductionでManual Sortを減らしつつRGB / Long-distanceを実用化
```

## 37. Knowledge Library向け持ち帰り

- OITの比較は「正確 / 不正確」だけでなく、Complexity invariance、Shift invariance、Memory、Content workflowで評価する。
- `-log(transmittance)`を使うとMultiplicativeなOpacity問題をAdditive Atomicへ変換できる。
- GPU algorithmではOverflowを完全修復するより、**最終結果に不要な領域を早期無効化**する方が速い場合がある。
- Sparse 3D Bufferはallocated sizeだけ見ると重くても、Occupancy-driven clear / integrate / cullでexecution costを実使用量へ近づけられる。
- Fixed resolutionのfailureを「Memoryを増やす」だけで直さず、Content occupancyへresolutionを再配分するAdaptive LUTは汎用的な発想。
- Production導入ではRendererだけでなく「Manual sortというContent contract」が変わる。VFX / UIの既存hackをmigration対象として見る必要がある。
- OITが生むTransmittance IntegralはColor resolve以外のDistortion / Motion Vector / DOFへ再利用できる。

## Knowledge Notes — 検証チェック

- [ ] Performance値にResolution / GPU / OIT Buffer resolution / RGB or Scalar条件を付けたか。
- [ ] Point / Linear SplatのaliasingをCamera motion込みで比較したか。
- [ ] Same-slice overlapを意図的に作ってFailureを確認したか。
- [ ] Packed AtomicのOverflow / CarryがIntegration結果へ漏れないことを確認したか。
- [ ] Occupancy PrepassのcostとClear / Integration削減量を両方計測したか。
- [ ] Zero-Transmittance DepthでTransparentだけでなくOpaque draw削減も確認したか。
- [ ] Manual Sort依存VFX / 3D UIをOIT migration対象として洗い出したか。
- [ ] RGB approximationをFull RGB OITと同一品質だと扱っていないか。
