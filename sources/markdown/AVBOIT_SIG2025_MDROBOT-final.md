# Adaptive Voxel-Based Order Independent Transparency（AVBOIT）

<!-- SOURCE_FAITHFUL_V1 -->
<!--
source: AVBOIT_SIG2025_MDROBOT-final.pdf
source_pages: 136
session: Advances in Real-Time Rendering in Games, SIGGRAPH 2025
speaker: Michal Drobot
organization: Activision Central Technology
language: ja (technical identifiers preserved in English)
preservation_map: ../../reports/source-faithful/legacy-001-avboit-preservation-map.md
status: QA_PASSED
-->

> 本文は原資料の説明順、数値、比較、失敗例、Code、Equation、Production contextを可能な限り維持したSource-faithful版。旧`Knowledge Note V2`から圧縮されていたSource Unitを復元し、136ページのPreservation MapとQA Reportで追跡する。

## 0. Session / Production Context（pp.1-8）

講演タイトルは **Adaptive Voxel-Based Order Independent Transparency**。SpeakerはMichal Drobot（Technology Fellow / Activision Central Technology）。OIT teamとしてPiotr Brendel（Expert Rendering Engineer / Infinity Ward Poland）とNicholas Jordan（Rendering Engineer / Raven Software）が紹介される。

Acknowledgementsでは以下のContributor groupが明示される。

- Engineering: Piotr Brendel, Nicholas Jordan, Brandon Whitley, Francois Durand, Felipe Gomez
- Art & Tech Art: Patrick Hagar, Gavin Lerner, Rober Kowalchuk, Daniel Stern
- Treyarch: Robert Moffat, Yale Miller, Kevin Myers
- Central Technology: Natasha Tatarchuk, Michael Vance, Paul Edelstein
- Production: David Guo, Neal Nikaido, Christopher Reimschussel

この技術が対象にするProduction条件は単一ではない。Call of Duty系タイトルでは、同じRendererが次のような大きく異なるScenarioを支える必要がある。

- Huge viewing distanceを持つlarge open world
- Highest possible framerateを要求するtight close-quarter combat
- Hundreds of NPCs、explosion、magicが同時に画面へ出るvisual mayhem
- Highest precision / qualityを要求するhigh-quality in-game cinematic

つまりAVBOITは「透明を綺麗にする研究機能」ではなく、**極端に異なる負荷・距離・品質要求へ同一Production rendererで対応するためのOIT**として導入される。

## 1. Transparency in Games（pp.9-10）

ゲームでTransparencyと言う場合、原資料では主に以下を挙げる。

- Glass
- VFX meshes
- VFX cards

Alpha blendはorder-dependentであるため、surfaceを任意順に描けば正しい結果にならない。さらにframeごとに順序が変わるとflicker / artifactになる。

Reference solutionはPainter's Algorithmで、各pixel上のN eventsをback-to-frontへ並べてcompositionする。

1 eventの場合:

```text
Cf = C1 + (1 - alpha1) C0
```

N eventsでは、各eventより後方にあるalphaの積がそのeventのTransmittance Integralになる。

```text
Cf = Cn
   + (1-alpha_n) C(n-1)
   + ...
   + product(j=i+1..n, 1-alpha_j) * Ci
   + ...
```

物理的には、各pixelについてcomposition equation、すなわち**transmittance integral**を解く問題と捉えられる。

## 2. OIT solution families（pp.11-20）

### 2.1 Exact solutions（p.11）

- CPU back-to-front sort（non-overlapping geometry向け）
- Capture all events and sort
  - Linked Lists
  - Depth Peel
  - Bounded A / K buffers
- Out-of-memory時にapproximateへfallbackする方式も存在

Pros:

- Exact

Cons:

- High bandwidth
- High complexity
- High memory usage
- Synchronization primitivesが必要

### 2.2 Stochastic solutions（p.12）

- Pixel transparencyに基づくstochastic dither
- Spatial supersampling
- Temporal supersampling
- 時間・sample数でreferenceへconverge
- Gamesで使われることがある

Pros: Cheap  
Cons: Situational

### 2.3 Weighted Blending（pp.13-16）

Approximate solutionでは、N eventsのcompositionをweighted componentsへ書き換え、sumをnormalizeしreferenceへ近似する。Weightはevent位置までのIntegrated Transmittanceを近似する。

概念式:

```text
Cf = Sum_i[ Ci * w(zi, alphai) ]
     * (1 - Product_i[1-alphai])
     / Sum_i[ alphai * w(zi, alphai) ]
     + C0 * Product_i[1-alphai]
```

原資料はalpha accumulationをvolumetric renderingと同じextinction notationへ移す。

```text
Product_i(1 - alphai)
= exp( - Sum_i( -log(1 - alphai) ) )
```

Transparency rendering setupでは全Transparent drawを次のMRTへ加算する。

| RT | Function | Format | Op |
|---|---|---|---|
| MRT0 RGB | `Ci * w(zi, alphai)` | 11R11G10B Float | Add |
| MRT1 R(GB) | `alphai * w(zi, alphai)` | 11R11G10B Float | Add |
| MRT2 R(GB) | `-log(1 - alphai)` | 11R11G10B Float | Add |

Full-screen resolveでは:

```text
Cf = MRT0 * (1 - exp(-MRT2)) / MRT1
   + Background * exp(-MRT2)
```

を使う。

Approximate Blend Solutionとして原資料は以下を列挙する。

- Weighted Sum [Mes07]
- Weighted Average [BM08]
- Weighted Blended OIT [MB13]
- Improvements [KIR18]
- Depth / luma basedなad-hoc arbitrary weights

Pros:

- Low complexity
- Low bandwidth
- Low memory usage

Cons:

- Frequency soup
- Hard to tune
- Hard to represent occlusion

Speaker noteでは、ambiguous tuning valuesが多く、Content間で結果を再現しにくいことが問題とされる。

### 2.4 Approximate Transmittance Integral（pp.17-20）

別系統では、Depth上のTransmittance function自体を近似する。

- Exponential
- Statistical
- DCT
- Piecewise

Transparent eventsをprepassでfunction basisへprojectしてcoefficientsを生成し、必要なら低解像度で保持する。Transparency draw時にsurface depth `z` でfunctionをreconstructし、`w(zi, alphai) = T(z, c0, c1, ..., cn)`として使う。

Compositionは2 passへ分割される。

1. Transmittance integral calculation
2. Pre-integrated transmittanceを参照しながらTransparencyを任意順で描画

原資料が挙げる方式:

- Transmittance Function Mapping [DEL11]
- Moment Based OIT [PMWK17]
- Wavelet Based OIT [ASM21]
- Voxel Based OIT

Pros:

- Medium complexity
- Low to Medium bandwidth
- Low to Medium memory usage
- Event rendering resolutionとtransmittance resolutionを分離可能

Cons:

- Approximate
- Smoothness / correctness over depthのtrade-offが方式ごとに異なる
- Occlusionが難しい

## 3. OIT Journey in Call of Duty（pp.21-26）

### 3.1 Current / manual sort path

- Manual sort orders
  - Emitters
  - Materials
  - Meshes
- CPU sort
- Inter-emitter sorting（CPU / GPU）
- Blend Add RGB mode
  - Hardware dual blend
- Flare culling用8-bit accumulated alpha buffer

Pros:

- Fast
- No memory overhead（flaring cull bufferを除く）

Cons:

- Labor intensive
- Sometimes doesn't work

### 3.2 Black Ops 4: 9-layer A-Buffer

Treyarch / Black Ops 4ではExact sortingとして9-layer A-Bufferを運用。

- Meshes raster with UAVs
- Overflow時はone layerへblend fallback
- VFXはsoftware CS raster
- A-Bufferでsort / resolve
- 他media composition用Adaptive Transparency OIT structureも生成
- Explicit sort orderは非対応

4K memory estimate:

| Variant | Sum bits / pixel | Memory @4K |
|---|---:|---:|
| Monochrome | 512 | ~530 MB |
| RGB | 728 | ~754 MB |

Bandwidth per pixel per event:

| Variant | Write | Read |
|---|---:|---:|
| Monochrome | 88 bits | 88-512 bits |
| RGB | 112 bits | 112-728 bits |

Pros:

- Shipped
- 当時のContentではoverflowが目立たなかった

Cons:

- Current non-OIT比で`>2.5x`のheavy performance hit
- Software raster pathのmaintenance cost
- Modern VFXがcamera-oriented cardsを減らしたことでoverflow増加
- Higher cost
- Multi-resolutionのsimple supportがない
- 4K / RGBではmemory / performanceがprohibitive

### 3.3 New solution requirements

- Occlusion: Smoke grenadeのvisibilityはGameplay feature
- Polychromic Transparency: Colored glassを大量に使用
- Long-distance robustness
- Memory & Performance

他Gameの例としてWeighted Blended OIT、Moment-Based OIT、Bounded A-Bufferが挙げられるが、この4条件を満たす必要がある。

## 4. MBOIT / WBOIT decision trail（pp.27-45）

### 4.1 MBOIT（p.27）

Moment-Based OITはpower / trigonometric momentsからTransmittanceを再構築する。

Potential issues:

- Step functionが表現しにくい
- Thin opaque featuresがsmooth outされる
- 1 eventのprojectionでもall coefficientsが変化する
- **Not depth complexity invariant**

### 4.2 WBOIT（p.28）

Wavelet-Based OITはHaar wavelet等を利用する。

Potential issues:

- Thin opaque feature projection
- Ringing
- Translation variance
- **Not shift invariant**

### 4.3 Visual comparison: simple emitter（pp.29-31）

No OITではparticle emitter自体をsortしても、実spriteがinterleaveするためvisual artifactが出る。MBOITではorder dependencyを正しくresolveし、stable imageになる。WBOITもこのsimple caseでは良好。

### 4.4 Smoke grenade production-like case（pp.32-34）

No OITではz-feathered effectとdistortion effectのback-to-front sortが完全ではなくminor artifactがある。またSmoke越しにcharacter silhouetteが少し見え、Gameplay上望ましくない。

MBOITへ切り替えるとsilhouette問題が悪化し、以前はSmokeに隠れていた別characterまで見える。これは本来100% occludedであるopaque geometry。さらに、depth discontinuityでfunction coefficientsがlinear filteringに適さずupsampling artifactも見える。

WBOITも同じ根本問題を持つが、waveletのimplicit depth partitioningによりlinear magnification時のsilhouette resolution preservationはMBOITより良い。

### 4.5 Why MBOIT fails: depth complexity（pp.35-38）

Test harnessでは、3枚のtransparent VFX cardを`0% transmittance`、すなわちopaque event相当として配置する。

- 1 surface: reconstructed transmittanceは十分steep。ただしinfinitely thin eventなら理想はvertical step。
- 2 overlapping surfaces: 以前のsteep lineがskewし、toe / shoulder smoothingが増える。Depth offsetも発生。
- 3 overlapping surfaces: transmittance function skewが非常に大きくなり、わずかなdepth差でも2nd spriteのblueがpierce throughする。

Event数が増えるだけでreconstructed functionの形が変わるため、MBOITはDepth Complexity invariantではない。

### 4.6 WBOIT is better at complexity, but not shift invariant（pp.39-44）

同じ3-card caseでWBOITはblue piercingを防ぎ、event追加でもcurve変化が小さい。Wavelet frequencyがimplicit depth rangesとして分離するため、この配置ではうまく機能する。

しかしcameraを後退させて同じ3-event overlapを見るとreconstructed transmittanceがshiftし、color mixingが始まる。さらにcameraを少し移動するとslope / offsetがdramatically変化し、motion中ではringingのようなvisual oscillationになる。

問題depth rangeを抜けるとcurveは正常へ戻るが、この挙動はunreliable。Frequency-domain ringing reductionはsmoothness / clippingとのtrade-offを持つため、既存経験から追求しない判断となる。

### 4.7 Required properties（p.45）

- Complexity invariant
- Shift invariant

比較パネルはMBOIT / WBOIT / No OIT / VBOIT。最後のVBOITが新方式。

## 5. Voxel-Based OIT fundamentals（pp.46-61）

### 5.1 Volumetric rendering analogy

Volumetric Fogと同様にair densityをfroxelsへvoxelizeし、Compute jobでeye ray方向へTransmittanceをintegrateして3D LUTを作る。Transparency surfaceはそのLUTをlinear / higher-order samplingできる。

関連FrameworkとしてVolumetric Fog [WRO14][DRO17]、Deep Shadow Maps [LOK00][NGU05][SIN08][BAV13]が挙げられる。

### 5.2 Basic algorithm

1. Depth上のslice distribution curveをfit
2. Volumetric extinction bufferをclear
3. Transparencyをlow-resolution extinction bufferへsplat
4. View rayに沿ってextinctionをsumし3D extinction-integral textureを作る
5. Opaque geometryをdraw
6. Transparencyを任意順でdraw
   - Surface位置でextinction integralをlookup
   - Surface opacityへtransmittance integralを乗算
7. Normalized accumulated transparency color / extinctionとopaque backgroundをresolve

### 5.3 Depth distribution

Parametric logarithmic curveを使用。

- Far plane
- Linearization factor
- Slice count
- Implicit near plane

128 / 1024 slicesの比較ではslice countとlinearization factorを同時に変え、near-cameraのspatial slice resolutionを概ね一定に保ちながら遠方coverageを伸ばす。

### 5.4 Raster voxelization limitations

[BAV13]の`SV_RenderTargetArrayIndex`方式はHWによってGS pathが必要。Fast pathには`VPAndRTArrayIndexFromAnyShaderFeedingRasterizer`が必要で、per-primitive basis。Camera-facing quads以外の一般Mesh voxelizationに制約がある。

### 5.5 Atomic voxelization: transmittance -> extinction

Atomic multiplyがないため、multiplicative transmittanceをlog-space extinctionへ変換し`InterlockedAdd`する。

```hlsl
float extinction = saturate(
    -log(1.0 - alpha) /
    -log(1.0 / ((float)VBT_EXTINCTION_BIT_MASK)));

uint depthSlice = depth * (float)VbtGetVoxelSliceCnt();
uint uintExtinction =
    ((float)VBT_EXTINCTION_BIT_MASK) * extinction + 0.5;

InterlockedAdd(vbt[uint3(coord, depthSlice)], uintExtinction);
```

17M overdraw pixels @1080p PS5:

| Splat | Time |
|---|---:|
| MRT MUL | 0.75 ms |
| U32 Atomic | 0.91 ms |

### 5.6 Packed 8-bit atomics

U32 / sliceはmemory過多なので4つの8-bit wordを1 DWORDへpackする。

問題:

- Overflow
- Carry over between words

U8 pathは0.89 ms級だがoverflow artifactが出る。`InterlockedAtomicCompareExchange`によるspinlock相当のsaturating operationはReferenceで2x-10x expensive。17M pixelsの例では1.95 ms。

### 5.7 Overflow-Min decision

Ray integration方向へwordを並べ、最初のoverflow depthを`InterlockedMin`で保存する。

- Overflowより後ろのdataはfinal integralへ不要
- Carry overを完全修復しなくてよい
- Integration時にoverflow min depthでsaturateしstop

```hlsl
InterlockedAdd(vbt[uint3(coord, sliceIdx)], uintExtinction, prevData);
bool isOverflow = (unpack(prevData, wordIdx) + extinction) > 1.0;
if (isOverflow)
{
    InterlockedMin(vbtOverflowDepth[uint3(coords, 0)], sliceIdx);
}
```

17M overdraw @1080p PS5:

| Method | Time |
|---|---:|
| MRT MUL | 0.75 ms |
| U32 | 0.91 ms |
| U8 | 0.89 ms |
| U8 Spinlock Overflow | 1.95 ms |
| U8 Overflow Min | 0.91 ms |

### 5.8 RGB extinction packing

RGBを32-bitへpackしsingle atomic updateを維持。8-bit valueを10-bit fieldへ入れ、2-bit分をoverflow / carry protectionへ使う。

- Less slice sharing -> atomic contention低減
- First OverflowはR/G/Bそれぞれ最初のsliceを保存
- 3x `InterlockedMin`の方がsingle-U32 spinlockより速い

| Splat Type | Time @1080p PS5 / 17M |
|---|---:|
| MRT 8UNORM MUL | 0.75 ms |
| MRT 10R10G10B MUL | 0.81 ms |
| U8 Overflow Min | 0.91 ms |
| 10/10/10 Overflow Min | 0.95 ms |

### 5.9 Integration CS

全sliceをfront-to-backへiterateしExtinction Integral 3D LUTを生成する。Integralがsaturate、またはoverflow detectionへ到達したrayは早期終了する。

## 6. Splat / Sample aliasing（pp.62-74）

最初のVBOIT結果は動作するが、明確なaliasing artifactが見える。

### 6.1 Aliasing at source

Splat時にcontinuous depthをdiscrete sliceへquantizeするため、event depthがslice boundaryを跨ぐと値がjumpする。

### 6.2 Linear splatting

Slice fractionを使ってZ / Z+1へextinctionを分配する。

- Monochrome: ZとZ+1へmerge、DWORD boundaryを跨ぐ場合はextra splat
- RGB: 2 splats
- RGB 2 splatsは同一cache line内かつindependentで、Sourceではperformance deltaが小さい

17M pixels @1080p PS5:

| Method | Time |
|---|---:|
| Monochrome Point Splat | 0.75 ms |
| Monochrome Linear Splat | 0.81 ms |
| RGB Point Splat | 0.91 ms |
| RGB Linear Splat | 0.95 ms |

実厚みのあるObjectならsliceとの交差volumeを正確に計算してextinction量をsplatする方がVFXのdimensionalityを改善できるが、これはOIT algorithm本体とはorthogonalとされる。

### 6.3 Aliasing at sampling / self occlusion

Integrated extinctionはHW linearでsample可能だが、splat pointとsampling pointが一致しないためself occlusionが起き得る。Depth bias / interpolation処理を用いるが、同一sliceへ複数Eventが入る問題は残る。

## 7. Occupancy-driven GPU optimization（pp.75-85）

Extinction volumeはScreen / Depthとも非常にSparseなので、Low-resolution occupancy bit volumeをprepassで作る。

- XYはextinction resolutionの1/8
- Zはvirtual sliceごと1 bit
- U32 packing
- Bounds / conservative quadをCSでvoxelize
- Scalar / RGB occupancyを分離

1440p target RGB OIT例:

- Scalar Extinction: `320 x 180 x 32 UINT32`
- RGB Extinction: `320 x 180 x 128 UINT32`
- Integrated Extinction: `320 x 180 x 128 RGBA8`
- Total: **66.5 MB**

Sparse clear / integrate:

| Pass | Full | Occupied only |
|---|---:|---:|
| Clear | 0.153 ms | 0.010 ms |
| Integrate | 0.200 ms | 0.040 ms |
| Total | 0.353 ms | **0.050 ms** |

### Zero-Transmittance Depth

Integralが0 transmittanceへsaturateしたdepthより後方はTransparentもOpaqueも描画不要。

Screen tileごとにconservative depth quadを生成しDepth Bufferへ`DrawIndirect`する。Fullscreen `SV_DEPTH` writeより速い。

4K depth / 480x270 ZeroTransmittance / PS5:

| Pass | Quad | Fullscreen SV_DEPTH |
|---|---:|---:|
| Spawn | 0.004 ms | N/A |
| Depth Draw | 0.010 ms | 0.200 ms |
| Total | **0.014 ms** | **0.200 ms** |

VRS 4K / RGB VBOIT 480x270 / PS5:

| Metric | VBOIT | +ZeroTrans | Alpha Blend |
|---|---:|---:|---:|
| Transparency Raster | 2.035 ms | 1.780 ms | 1.730 ms |
| Total | 1.980 ms | **1.742 ms** | 1.730 ms |
| Transparent Pixels Drawn | 21,276,176 | **18,922,855** | 21,276,176 |
| Opaque Pixels Drawn | 2,759,432 | **1,867,980** | 2,759,432 |

## 8. Fixed-slice failure -> Adaptive VBOIT（pp.86-97）

VBOITの本質的Failureは、異なるSurfaceが同じDepth sliceへ入るとEvent orderを区別できないこと。Linear splatはartifactを弱めるが完全解決しない。

必要なのは、**Eventが存在するDepthへ十分なslice resolutionを割り当てること**。

Occupancy prepassからDepth Warp LUTを生成する。

1. High virtual-Z resolutionでoccupancyを集計
2. Prefix sum / compactionでempty depth rangesを圧縮
3. Occupied range境界をfilterable pointとしてmark
4. Physical slice数に収まるようvirtual resolution / log curveを調整

これにより同じphysical memory poolをoccupied depthへ集中できる。

- LUT sample cost: Sourceではほぼ0追加
- Generate cost: ほぼ0追加
- Integration cost: occupied slicesへ比例

固定MemoryでScene contentに応じてDepth precisionを再配分するのがAdaptive VBOIT。

## 9. Shared-framework performance（pp.98-110）

MBOIT / WBOIT / AVBOITは同じTransparency rendering / Resolve frameworkで比較。

- Transmittance Prepass: 1/8 resolution
- Same depth bounds
- Same transparency draw / resolve

1/8 4K representation comparison:

| Method | Write bpp | Read bpp | Sampling | Size | Access |
|---|---:|---:|---|---:|---|
| MBOIT | 10 | 10 | 2x2D | 1.3 MB | dense |
| WBOIT | 8 | 8 | 3x2D | 2 MB | dense |
| AVBOIT | 1 | 1 | 1x3D | 16.8 MB | sparse |

4K PS5:

| Pass | MBOIT | WBOIT | AVBOIT | AVBOIT+Cull | No OIT |
|---|---:|---:|---:|---:|---:|
| Clear | 0.001 | 0.001 | 0.013 | 0.013 | N/A |
| Prepass | 0.196 | 0.199 | 0.204 | 0.204 | N/A |
| Cull | N/A | N/A | N/A | 0.006 | N/A |
| Integration | N/A | N/A | 0.025 | 0.025 | N/A |
| Draws | 5.4 | 5.6 | 5.2 | **4.5** | 4.4 |
| Resolve | 0.108 | 0.108 | 0.108 | 0.108 | N/A |
| Total | **5.705** | **5.908** | **5.667** | **4.967** | **4.4** |

MBOIT/WBOITはhardware accelerated clear / zero outputを前提としたbandwidth-favorable比較であることに注意。

Practical RGB scene @4K PS5:

| Mode | Total |
|---|---:|
| No OIT | **2.80 ms** |
| AVBOIT Monochrome | 2.95 ms |
| Total Extinction Only | 3.02 ms |
| RGB Transmittance | **3.11 ms** |

RGB sourceにのみRGB buffer costを払うことで、Full RGBでもこのSceneではNo OITとの差が約0.31 ms。

Long-distance（150 m）比較では、No OITはbuilding glass ordering、MBOIT/WBOITはbackground glass occlusionに問題が残り、AVBOITがSmoke / Glass両方を解く例が示される。

## 10. Production impact / content contract（pp.111-117）

### Environment Art

- No impact / no new bugsというfeedback
- Existing transparency problemsを解決
- Manual sorting不要
- Custom sort-order material不要
- Design時にTransparency orderを考える必要が減る

### VFX migration failure

Recurring bugとして:

- `VFX emitters don't sort according to manual sort`
- `UI doesn't sort correctly`

が報告される。

これはAVBOIT自体のbugではなく、旧Contentがincorrect / non-physical manual sortingを演出仕様として使っていたため。OIT導入はRenderer changeだけでなく**Content contract migration**になる。

### 3D UI

Strict layeringを要求する3D UIはclose-depth overlapでOITと相性が悪い。

選択肢:

1. Strict layering用sliceをdedicate
2. Vertex Shaderでmanual depth offset
3. 推奨: Offscreen 2D compositeして完成Textureを3Dへ貼る

### Gen8 / Low-spec

PS4 1080p:

| Case | MBOIT | WBOIT | AVBOIT | No OIT |
|---|---:|---:|---:|---:|
| Transparency | 3.31 | 3.04 | **2.11** | 1.80 |
| VFX | 3.34 | 3.12 | **2.91** | 2.72 |
| Total | 6.65 | 6.16 | **5.03** | 4.50 |

GTX 1060 Cinematic 1080p:

- AVBOIT RGB Transmittance: **12.2 ms**
- No OIT: **11.2 ms**

## 11. Conclusion / extensions / future work（pp.118-122）

Transmittance IntegralはColor resolveだけでなく、Transparencyに関係する別dataのweightとして再利用可能。

- Distortion
- Motion Vector
- Optical depth for DOF
- Refraction
- Scattering

Future WorkはSparse Voxel Texture。

- Target resolutionでsoftware bounds-depth prepass
- Occupancyからvirtual buffer chunksをallocate
- Physical memory overflow時はtarget resolutionを下げてreallocate
- Fail時はresolutionを下げretry

Adaptive Depth Warpよりさらに進め、occupied chunksだけへphysical memoryを割り当てる構想。

## 12. References / Q&A（pp.123-126）

原資料References:

- [KOH16] Practical Order Independent Transparency, Johan Köhler, Treyarch 2016
- [VAS20] A Survey of Multifragment Rendering, A. A. Vasilakis et al., Eurographics 2020
- [WYM16] Exploring and Expanding the Continuum of OIT Algorithms, Wyman C., HPG16
- [MB13] Weighted Blended Order-Independent Transparency, Morgan McGuire, Louis Bavoil
- [KIR18] Rendering Technology in Agents of Mayhem, Scott Kircher, GDC 2018
- [ASM21] Wavelet Transparency, Maksim Aizenshtein, Niklas Smal, Morgan McGuire, 2021
- [PMWK17] Improved moment shadow maps for translucent occluders, soft shadows and single scattering, Peters et al., JCGT 2017
- [BAV13] Particle Shadows & Cache-Efficient Post-Processing, Louis Bavoil, GDC 2013
- [WRO14] Volumetric Fog: Unified compute shader based solution to atmospheric scattering, Bart Wronski, SIGGRAPH 2014
- [DRO17] Rendering of Call of Duty: Infinite Warfare, Michal Drobot, Digital Dragons 2017
- [DRO17.2] Improved Culling for Tiled and Clustered Rendering in Call of Duty: Infinite Warfare, Michal Drobot, SIGGRAPH 2017
- [SAL11] Adaptive Transparency, Marco Salvi et al., SIGGRAPH 2011
- [SHA18] Moment Transparency, Brian Sharpe, HPG 2018
- [ESSL10] Stochastic Transparency, Enderton et al., I3DG 2010
- [WYM17] Hashed Alpha Testing, Chris Wyman, Morgan McGuire, I3DG 2017
- [DEL11] Transmittance Function Mapping, Delalandre et al., I3D 2011
- [LOK00] Deep Shadow Maps, Tom Lokovic, Eric Veach, SIGGRAPH 2000
- [NGU05] Real-time rendering and animation of realistic hair in Nalu, Nguyen / Donnelly, GPU Gems 2
- [SIN08] Real-time approximate sorting for self shadowing and transparency in hair rendering, Sintron / Assarsson, SIGGRAPH 2008

p.124はSIGGRAPH / Activision careers promotional slideでunique technical contentを持たないためPreservation Mapでは`omitted-with-reason`。

p.125はQ&A。原資料には`research.activision.com`、Michal Drobotへのcontact、`@MichalDrobot`が掲載される。

p.126はBonus section transition。

## 13. Bonus: RGB color approximation（pp.127-135）

### p.127 Monochrome

Monochrome transmittance OITはocclusion自体はvisual correctだが、当然colored transparencyを表現できない。

### p.128 Transparency-pass extinction only

Transparency draw中にcolor transmittanceをaccumulateするとopaque pixelは正しくcolor tintされるが、Transparent surface自身にcolor missが出る。例ではglass後方のopaque pixelはgreen tintされる一方、glass後方のsmokeはgreen hintを受けず不自然に浮く。

### p.129 Weighted chromaticity skew in resolve

Resolveでchromaticity skewを掛けるとincorrectly colored transparencyを部分的に改善できるが、depth-dependentな複雑さを解けずpartial incorrect color occlusionが残る。

### p.130 RGB extinction

RGB OIT extinction integralを使えばこの比較Sceneを正しくresolveできる。

### p.131 Hard fail: slice overlap

- VBOITはslice overlapで失敗
- Color skewが混ざる
- Normalization / extinctionの低precisionも悪化要因
- Car fixtureはback-to-backの2 glass surface
- Depth delta: **0.125 inch**
- Front: clear refractive plastic
- Back: red, close-to-opaque plastic

対策候補:

- Overlap sliceをdetectしてcolor skewをremove（overly conservative but shippable）
- Artistへこのsetupを避けてもらう
- RGB Transmittance
- More slices

### p.132 Memory-constrained platforms

Monochrome transmittance integralを維持しつつ、Transparency passでaccumulated RGB extinctionを取り、Resolveでfinal color / normalization factorをtransmittance chromaticityによりskewする。

```hlsl
// Resolve
if (OitEnableChromaTransSkew())
{
    float transmittanceLuma = GetLuma(transmittance);
    chromaSkew = transmittanceRGB * rcp(transmittanceLuma);
}

float3 cf = opaqueColor * transmittance
          + transColor * normFactor * chromaSkew;

// Transparency draw
float3 extinction = GetExtinctionFromTransmittance(1.0 - transparency);
if (OitEnableChromaTransSkew())
{
    extinctionRGB = lerp(
        extinction,
        extinctionRGB,
        transmittanceIntegral * FogTransmittanceIntegral);
}
```

### p.133 Fog fail

Fog scatteringまでcolor skewされる。Mitigationとしてchromaticityをtotal transmittance（volumetric fogを含む）でweightする。

### p.134 Self tint

Accumulated transmittance chromaticityがsurface自身へ適用されるため、reflection等がself tintする。Depth / surface separationなしでresolveする以上完全回避はできない。

### p.135 Self correction

Transparency rendering時にfuture skewを再構築し、inverse chroma skewを先に掛けてfirst eventのself tintを補正する。

```hlsl
float3 transmittanceRGB = float3(
    TransmittanceFromExtinctionIntegral(extinctionRGB.r),
    TransmittanceFromExtinctionIntegral(extinctionRGB.g),
    TransmittanceFromExtinctionIntegral(extinctionRGB.b));

float3 chromaSkew = 1.0;
float transmittanceRGBLuma = RGBToYUV(transmittanceRGB).x;
transmittanceRGBLuma = transmittanceRGBLuma > 0.0
    ? transmittanceRGBLuma
    : 1.0;

chromaSkew = transmittanceRGB * rcp(transmittanceRGBLuma);
fragment.color.rgb /= chromaSkew;
```

Speaker noteではsingle-layer problemはfixでき、他eventも部分的にcorrectできるが、結果はfrequency soupになり得ると説明する。

p.136はtechnical contentを持たないclosing boilerplateのため`omitted-with-reason`。

## 14. Visual Preservation Notes

Source-specificなvisual factをTextだけで失わないよう、以下を明示的に保持する。

- pp.29-31: 同一particle smokeのNo OIT / MBOIT / WBOIT比較
- pp.32-34: Smoke grenade越しのcharacter silhouette / upsampling artifact比較
- pp.35-44: Test harnessのcrosshair位置移動とreconstructed transmittance graphの変形過程
- p.45: MBOIT / WBOIT / No OIT / VBOITの4-panel smoke comparison
- pp.62-74: Slice boundaryによるsplat / sample aliasingのdiagram
- pp.86-97: Same-slice overlapとAdaptive depth warpのdiagram
- pp.98-110: Performance / long-distance visual comparison
- pp.127-135: Monochrome / approximate color / RGB extinction / fail-case比較

既存再構成図はSupplementalとして利用可能だが、原資料のVisual-only comparisonを置換したものとは扱わない。

## 15. Decision Trail

```text
Manual Sort
  -> fast, but labor intensive / sometimes wrong

Exact 9-layer A-Buffer
  -> shipped, but memory / performance / maintenance too high

MBOIT
  -> not depth-complexity invariant

WBOIT
  -> better complexity behavior, but not shift invariant

Need complexity + shift invariance
  -> local voxel representation

Atomic multiply unavailable
  -> -log(transmittance) = additive extinction

U32 per slice too large
  -> packed 8-bit

Exact saturating spinlock too slow
  -> record first overflow depth and terminate integration

Volume sparse
  -> occupancy-driven clear / integrate

T == 0 behind smoke
  -> zero-transmittance depth culling

Fixed slices fail on close overlap
  -> occupancy-driven Adaptive Depth Warp

Production deployment
  -> remove manual sort for most content, migrate VFX / 3D UI contracts
```

## 16. Source Boundary

- Performance値は原資料のPS5 / PS4 / GTX1060等の特定条件であり、別GPUへ一般化しない。
- MBOIT / WBOIT等の論文詳細は講演で説明された範囲のみ。
- Unity / Unreal固有のRenderPass設計は原資料外なので追加しない。
- BonusのMemory-constrained chromaticity skewはFull RGB extinctionと同等品質ではない。
- Supplemental figureはsource prose / source comparisonの代替にしない。
