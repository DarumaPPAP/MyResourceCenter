# Variable Rate Shading with Visibility Buffer Rendering

> **Source-faithful rebuild** of `Advances_SIGGRAPH_2024_VisibilityVRS-SIGGRAPH_Advances_2024.pptx`  
> SIGGRAPH 2024 — Advances in Real-Time Rendering in Games  
> Speaker: **John Hable** — Founder, Visible Threshold, LLC  
> Primary source coverage: **185 / 185 slides reviewed**  
> Speaker Notes: **185 / 185 reviewed**  
> Visual review: **185 / 185**

## 0. Source fidelity policy

このKnowledge Noteは旧Markdownではなく、Google Drive上の原PPTXを正本として再構築した。スライド本文、Speaker Notes、数値表、アルゴリズム、コード画像の意味、比較画像の役割、参考文献、後半のOIT prototypeまで原資料の順序で保持する。

原資料は「Visibility Buffer + Software VRS」だけを説明する資料ではない。講演の論理は次の順で進む。

1. 人間の知覚ではpixel差よりgradient / edgeが重要という動機。
2. Quad utilization / helper laneが通常rasterizationとHardware VRSを制限すること。
3. Visibility Bufferでgeometry rateとmaterial / lighting shading rateを分離すること。
4. Primitive ID、Mesh Pool、analytic derivatives、edge-aware reconstructionを実装すること。
5. 1x / 2x / 4x / fully-variable samplingを実測比較すること。
6. 「VBufferが常に勝つ」とはせず、min-specとscene/material complexityで移行点を判断すること。
7. 同じsparse reconstruction基盤をaccurate OIT prototypeへ拡張すること。

旧Catalogに存在した特定ゲーム/engineの紐付けは、今回のPrimary Source本文・Notesでは講演の実装対象として明示されないため、このNoteでは追加事実として扱わない。

---

## 1. Speaker / Visible Threshold context（slides 1–4）

John Hableは、Electronic Arts、Naughty Dog、Epic、Unityなどでconsole game / engine renderingに関わった経歴を紹介し、現在はVisible Thresholdを立ち上げている。

Visible Thresholdの文脈は **USD for the Web**。原資料ではUSD ecosystemの成熟、MaterialX、MDL、OpenPBR 1.0、WebGPUの普及、WebGL fallbackに触れ、USD sceneからstandalone web experienceへ変換するworkflowを目標としている。

この講演自体のテーマは **Visibility Buffer rendering + Variable Rate Shading**。

---

## 2. なぜVariable Rate Shadingか — pixelではなくgradientを見る（slides 5–13）

原資料のKey Ideaは「人間はpixelそのものではなくgradientを知覚する」という説明から始まる。

比較画像では次の優先順位を示す。

- geometry borderの強いluminance edgeは最優先で維持する。
- texture detailのgradientも重要だがgeometry borderより優先度は低い。
- pixel間差がimperceptibleな領域はsample rateを下げやすい。

したがって、単純なupsamplingで強いedgeまで失うのではなく、**geometry/visibility edgeをfull-rateで正確に持ち、内部shading sampleだけを減らして再構築する**。

![Visibility + VRS pipeline](images/visibility_vrs__pipeline_reconstructed_ja.svg)

原資料が目標にするsample patternは固定の1xだけではない。

- 1x
- 2x diagonal / checkerboard
- 4x grid
- stochastic / variable sampling

Visibility Bufferを使ってgeometry rateとshading rateをdecoupleし、edge-aware reconstructionでdetailとperformanceを交換する。

slides 12–13ではVisibility Buffer / deferred attribute interpolation / Nanite / deferred texturing / VRS / software VRSなどの先行研究を列挙する。Reference一覧は末尾に保持する。

---

## 3. Quad Utilization — helper laneが本当のコストになる（slides 14–37）

### 3.1 Pixel shaderは2×2 quadで動く

Pixel shader invocationは4 lanesの**2×2 quad**として実行される。triangleがquadの一部しかcoverしなくても、残りlaneはhelper laneとしてshaderを実行し、結果だけdiscardされる。

複数triangleが同じ2×2 areaをcoverすると、triangleごとに別quadが生じる。このためquad utilizationはoverdrawに近いコストとして理解できる。

原資料の典型例：

| Triangle size / shape | Active | Helper | Utilization | Approx. cost |
|---|---:|---:|---:|---:|
| large triangles | — | marginal | high | ~1x |
| ~10 pixel, favorable example | 10 | 2 | 83% | 1.2x |
| ~10 pixel, 4×4-ish average | 10 | 9 | 53% | 1.9x |
| ~10 pixel, 8×2 L-shape | 10 | 11 | 48% | 2.1x |
| ~10 pixel, thin diagonal worst-case example | 10 | 21 | 32% | slide body 3.1x |
| 1-pixel triangle | 1 | 3 | 25% | 4x |

Speaker Notesのworst-case説明では「3.2x overdraw」と表現する一方、slide bodyは**3.1x**。この差は原資料のまま保持し、統一しない。

講演が強調するsimplified mental modelは：

- large triangles: **1x**
- typical ~10-pixel triangles: **~2x**
- 1-pixel triangles: **4x**

「quad overdrawはultra-dense meshだけの問題」ではなく、typical game triangleでも2x前後のcostになり得るという主張。

### 3.2 Hardware VRSでもquad generationは消えない

2×2 VRSでは1 shaded sampleが2×2 pixelsを代表するため、PS invocation gridは実質4×4 pixel block単位になる。しかしtriangleがblock内の1 pixelに触れればquadは生成される。

原資料のrough comparison：

| Triangle scale | Regular | Hardware 2×2 VRS | Desired software rate |
|---|---:|---:|---:|
| Large | 1x | 0.25x | 0.25x |
| ~10 pixels | 2x | 1x | 0.25x |
| 1 pixel | 4x | 4x | 0.25x |

つまりHardware VRSはlarge triangleでは4x benefitを得られるが、medium triangleでは約2x benefit、tiny triangleではhelper-lane問題を解決しない。

講演の問いは、**Software VRSならtriangle sizeに依存せず0.25x shading rateへ近づけられないか**、というもの。

![Quad utilization](images/visibility_vrs__quad_utilization_reconstructed_ja.svg)

---

## 4. Visibility Bufferの基本構造（slides 38–53）

### 4.1 Forward → Deferred → Visibility Buffer

Forward:

```text
Raster
  → Material Evaluation
  → Lighting
```

Deferred:

```text
Raster
  → GBuffer Write
  → Lighting
```

Visibility Buffer:

```text
Raster
  → Triangle / Primitive ID
  → Interpolator fetch + Material Evaluation + GBuffer Write
  → Lighting
```

VBufferは「GBufferに1 pass追加しただけ」に見えるが、実装上は大きく4問題がある。

1. Primitive IDをどう高速に生成するか。
2. Primitive IDから3 vertices / interpolatorsをどうfetchするか。
3. Hardware implicit derivativeが使えないmaterial evaluationでmip derivativeをどう作るか。
4. Sparse VRS samplesをどう選び、edgeを跨がずreconstructするか。

### 4.2 1-pixel triangleでの考え方

原資料の概念比較：

- Forward: material + lightingのcombined pass全体がquad overdrawを受ける。
- Deferred: GBuffer material writeがquad overdrawを受けるが、lightingはscreen-space 1x。
- VBuffer: expensive material/lightingをcompute/deferred側で**1 pixelにつき1回**へ分離できる。
- 代償はextra passes / ID fetch / interpolation / reconstructionなどのoverhead。

---

## 5. Primitive ID — unified pathをどう作るか（slides 54–97）

原資料は、最高速のplatform-specific pathより、まず**all-platformでmajor performance cliffのない“good enough everywhere” path**を探す。

候補：

- `SV_PrimitiveID` / `gl_PrimitiveID`
- Non-Indexed
- Leading / Provoking Vertex
- Mesh Shaders
- Software Rasterizer
- Geometry Shader

### 5.1 各方式のtrade-off

**SV_PrimitiveID**
- 実装は非常に簡単。
- 一部platformでunsupported。
- hardwareによってperformance penaltyがある。

**Non-Indexed**
- triangleごとに3 unique verticesを用意でき、IDをvertex color的に持たせられる。
- vertex reuseを失い、**3 VS invocations / triangle**。

**Leading / Provoking Vertex**
- `flat` / `nointerpolate`ではtriangle全体が1 provoking vertexの値を使う。
- triangleごとに別provoking vertexを割り当てるようindex orderを作る。
- **1 VS invocation / triangle**程度まで改善。
- sourceはtheoretical idealを約0.5 vertex / triangleと説明する。
- OpenGLはlast vertex、それ以外の多くではfirst vertexという差を明示。

**Mesh Shaders**
- min-specが対応するならpeak vertex performance / memory面で有力。
- 全platform共通pathにはまだできない。

**Software Rasterizer**
- 一部hardwareでは最速候補。
- **64-bit atomics**が全platformで使えるわけではない。
- large triangle fallbackやmobile battery costも問題。

**Geometry Shader**
- vendor間のperformanceが非常に不安定。

### 5.2 Primitive ID performance — Aaltonen measurements

sourceが引用するSebastian Aaltonenの実測：

| GPU | Baseline | Leading Vertex | SV_PrimitiveID | Non-Indexed |
|---|---:|---:|---:|---:|
| NVIDIA | baseline value not in tweet | 0.883 | 1.367 | 1.750 |
| AMD RDNA1 | 2.06 | 2.16 | 3.78 | 5.45 |
| Intel iGPU Gen12 | 12.63 | 12.83 | 12.87 | 20.17 |

source自身のrounded ratio：

| | NVIDIA | AMD | Intel |
|---|---:|---:|---:|
| Leading Vertex | 1x | 1x | 1x |
| SV_PrimitiveID | 1.5x | 1.8x | 1x |
| Non-Indexed | 2.0x | 2.6x | 1.6x |

この比較から講演では**Leading Vertex**をunified baselineとして選ぶ。

### 5.3 Leading Vertex cluster reorder

アルゴリズムは2段階。

**Step 1 — greedy**
1. 各vertexのvalence（接続triangle数）を数える。
2. triangleごとに、未使用かつvalenceが最小のvertexをprovoking vertexとして選ぶ。
3. 選べなければ次段階へ回す。

**Step 2 — rotate**
1. 未解決triangleの周囲をdepth-first search。
2. free vertexへ到達するpathを探す。
3. path上のtriangleのprovoking vertexを順にrotateし、新triangleへfree slotを作る。

sourceのcluster条件は**64 triangles / 64 vertices**。triangle数がvertex数を上回るケースでは必要数をduplicateする。逆にprovoking vertexへ割り当て不能なvertexが出る場合はtriangleをclusterから落として次clusterへ送る。

MeshOptimizer forkでは、cluster emit直前にreorderし、失敗triangleをbufferへ戻して次clusterへ回す。

![Leading vertex cluster](images/visibility_vrs__leading_vertex_reconstructed_ja.svg)

### 5.4 Packed cluster data

Sourceのdisk representation：

- 64 reorder indices。
- triangleごとに残り2 indexだけを保持（first/provoking vertexはimplied）。
- 各local indexを**6 bits**でpack。

| Source index width | Packed | Conventional reference |
|---|---:|---:|
| 32-bit | **5.5 bytes / triangle** | 12 bytes = 3×U32 |
| 16-bit | **3.5 bytes / triangle** | 6 bytes = 3×U16 |

Disk上ではcompressed representationだけを保持し、load時にMesh Shader / Leading Vertex / Regular index listへ展開できる。

---

## 6. Mesh Pool / Vertex Animation（slides 98–102）

Primitive IDからtriangleの3 verticesを引くため、geometryを多数のsmall vertex buffersではなく**managed large mesh pool**へまとめる。

sourceはHypeHype rendererを例に、vertex/index buffer switch API call削減のCPU benefitにも触れる。

VBuffer material passはpixelごとに3 verticesへaccessするため、複雑なvertex animationをそこで再実行するとcostが爆発する。対策は：

- compute pre-passでvertex animationを事前計算。
- animated positionをbufferへ保存。
- performanceとmemoryのどちらかを支払う必要がある。

---

## 7. Analytic Derivatives（slides 103–112）

Pixel shaderの2×2 quadは、`Tex.Sample()`がimplicit `ddx/ddy`を作れる理由でもある。VBuffer material evaluationをcompute-likeに分離すると、同じimplicit derivativeをそのまま使えない。

対策：

```text
Tex.Sample()
    ↓
Tex.SampleGrad(uv, dUVdx, dUVdy)
```

まずscreen-spaceに対する**barycentric coordinate derivative**を求め、そこからvertex attributeのderivativeへ変換する。

slide 106のコード画像では次のdata structureが明示される。

```cpp
struct BarycentricDeriv
{
    float3 m_lambda;
    float3 m_ddx;
    float3 m_ddy;
};
```

同じ画像は、clip/NDC positionからinverse-Wと2D determinantを使ってbarycentricと`ddx/ddy`を求める`CalcFullBary(...)`実装を示す。原画像上でfunction signature右端の一部が見切れているため、見えない部分を推測して補完しない。

Material graphでは、texture sampleへ至るpath上のmultiply/divide/cosine等にもchain rule対応のderived type/functionを通す必要がある。`Derived_float2`のような型を用意し、最後に`SampleGrad`へ渡す。

sourceはalternativeとして：

- MaterialX
- MDL
- OSL

を挙げる。Hableのpipelineは：

```text
USD → MaterialX → MDL → HLSL
```

MDLを選ぶ理由としてHLSL backend、およびuniform/texture baking機能を挙げる。

---

## 8. Sparse Sampling / Reconstruction（slides 113–137）

### 8.1 Sampling patterns

- 2x diagonal/checkerboard
- 4x half-resolution grid
- 25% noise-based stochastic
- 1x reference

### 8.2 Edge detection

reconstructionがcrossしてはいけないedgeを、主に以下から検出する。

- Instance ID
- Depth
- Geometry Normal

Horizontal / Vertical edgeをbitmaskとして保持する。

### 8.3 4-region neighbor selection

各target pixel周囲を4 regionsに分け、各regionから最良のsampleを1つ選び、最大4 hitsで補間する。search時はgeometry borderを跨がない。

Naive flood fillは高価なので、sourceは**hardcoded search path**を使う。完全探索ではないためvalid pathを見逃す可能性はあるが、何度も90° turnが必要な遠いsampleはcandidateとして価値が低い、という判断。

valid path条件：

1. path途中により近いvalid hitがない。
2. horizontal edgeを違法にcrossしない。
3. vertical edgeを違法にcrossしない。

これをloopではなくboolean expressionとして評価する。

### 8.4 Bit packing

search radiusは**4 pixels**。bitmask化により**24 pixels at a time**を扱い、左右に4-bit paddingを置く。

各search directionのresultは`[-4, 4]`。1 axisが4 bitsに収まり、4 directionsを**single U32**へpackする。

source実測：
- edge detection + searching: **about 100 microseconds**
- GeForce 3070
- 1080p
- source自身が`TODO: Optimize`と明示。

### 8.5 Reconstruction + TAA

sparse samples → vertical/horizontal edge → 4-region reconstruction → TAA。

neighborが見つからないpixelはinvalidとして扱い、TAA側もcurrent frameのinvalid sampleを無視できるよう変更する必要がある。

fully-variable samplingではlight change時にTAA color clampのneighbor集合がframeごとに変わり、ghostingが出る。sourceは：

- fully variableはconstant tweakingが必要。
- **1x / 2x / 4x fixed patternsはreliable**。
- alternativeとしてDrobot 2020のhistory sample selectionを参照。

---

## 9. Performance（slides 138–153）

### 9.1 2021 synthetic test

**Large triangles**

| Path | Material | Lighting | Other | Total |
|---|---:|---:|---:|---:|
| Forward | 1.60 | — | 0.59 | **2.19 ms** |
| Deferred | 1.07 | 0.75 | 0.59 | **2.41 ms** |
| VBuffer | 1.12 | 0.79 | 1.04 | **2.95 ms** |

quad utilizationが問題にならないlarge-triangle sceneではVBufferはextra overheadにより遅い。

**Tiny triangles (~1 pixel)**

| Path | Material | Lighting | Other | Total |
|---|---:|---:|---:|---:|
| Forward | 8.96 | — | 1.59 | **10.55 ms** |
| Deferred | 4.65 | 0.77 | 1.59 | **7.01 ms** |
| VBuffer | 1.70 | 0.84 | 2.18 | **4.72 ms** |

Tiny / big ratio：Forward material **5.60x**、Deferred material **4.35x**、VBuffer material **1.52x**。LightingはDeferred 1.03x、VBuffer 1.06x。

**Tiny triangles + 2×2 VRS**

| Path | Material | Lighting | Other | Total |
|---|---:|---:|---:|---:|
| Forward | 8.98 | — | 1.57 | **10.55 ms** |
| Deferred | 5.08 | 0.76 | 1.59 | **7.43 ms** |
| VBuffer software VRS | 0.72 | 0.27 | 2.73 | **3.72 ms** |

VRS/non-VRS ratioはForward material 1.00x、Deferred material 1.09x、Deferred lighting 0.99x、VBuffer material 0.42x、VBuffer lighting 0.32x。VBufferもideal 0.25xには届かないがtiny triangleでは大きなbenefitを得る。

### 9.2 “March of the Monkeys” test

条件：dense geometry + LODs。source Notesではbase monkey meshは約**1M triangles**、6 instancesがLOD1の**500k triangles**。trivial material shader、depth prepass always enabled、sun + 4 cascades + spot light、**NVIDIA GeForce 3070 / 1080p / DX12**。

![Performance](images/visibility_vrs__performance_reconstructed_ja.svg)

| Path | Combined |
|---|---:|
| Forward | **2.47 ms** |
| Deferred | **1.94 ms** |
| VBuffer 1x | **1.67 ms** |
| VBuffer 2x | **1.44 ms** |
| VBuffer 4x | **1.35 ms** |
| VBuffer 4x variable | **1.47 ms** |

Breakdown：

- VBuffer 1x: GBuffer Write 0.45 ms、Lighting slide 148 = 0.84 ms、Reconstruction 0.38 ms、Combined 1.67 ms。
- 2x: Edge Detect 0.11、GBuffer 0.29、Lighting 0.36、Reconstruction 0.68、Combined 1.44 ms。
- 4x: Edge Detect 0.11、GBuffer 0.20、Lighting 0.20、Reconstruction 0.84、Combined 1.35 ms。
- Variable: Edge Detect 0.11、GBuffer 0.21、Lighting 0.21、Reconstruction 0.94、Combined 1.47 ms。

slide 153では1x Lightingを**0.70 ms***へadjustしたtableもある。注記は「actual marker-to-marker was 0.84, but adjusting to 0.70 because NSIGHT showed a gap」。この2値はsource-authored discrepancyとして両方保持する。

lower shading rateでmaterial/lighting自体はscaleする一方、reconstruction/management overheadが割合として大きくなり、4xではGPUを十分埋めるworkがなくなる。

---

## 10. Conclusion — VBufferは「いつ」移行するか（slides 154–158）

sourceはVBufferを無条件に推奨していない。

VBufferが有利になりやすい：high triangle density、high material graph complexity、powerful GPUs。GBuffer / Forwardが有利になりやすい：low triangle density、low material complexity、weak GPUs。

speaker自身は「VBuffer is the better approach…eventually」と**personal opinion**として述べ、min specで計測するよう促す。transitionは`if`ではなく`when`という見方を提示する一方、legacy Forward/GBufferを非常に長く維持する必要があるとも説明する。slide 158の表現は `“Long Time” = “Forever”.`

---

## 11. Sparse Order Independent Transparency prototype（slides 159–178）

後半は完成品ではなく、speaker自身が**prototype / experiment**と位置づけるOIT案。

Accurate OITでper-pixel linked listなどを使うとbad camera angleでsample数がunboundedになり、memory/performanceもunboundedになる。そこでsample数にhard limitを設け、budget内でfull layer dataを保存できるpixelsを選び、残りをneighborからinterpolateする。

各meshへunique IDを与え、sampleがpixelへ触れるごとにhashへ加算。slide 168の式は `1 + (meshId << 8)`。slide 169のpacked layoutはlow **8 bits = count**、middle **16 bits = hash**、high **8 bits = overflow protection**、max valid layers **255**。source自身が`TODO: Proper checking`と記載する。

![Sparse OIT](images/visibility_vrs__sparse_oit_reconstructed_ja.svg)

Pass sequence：Rasterize hash → choose sparse pixels under fixed budget → count/write Visibility ID + depth + source XY → sort by material → ExecuteIndirect per material → GBuffer → lighting → hash edge detection → 4-region reconstruction → TAA。

source条件はfixed number of OIT samples、**0.25× camera screen resolution**。比較はForward **1.91 ms**、Sparse OIT **2.00 ms**。

OIT 2.00 ms breakdown：Count 0.22、Choose Pixels 0.23、Prefix Sum 0.08、Write Vis 0.25、Evaluate Material 0.24、Evaluate Lighting 0.30、Sort 0.12、Merge 0.15、Find Neighbors 0.13、Blend Neighbors 0.15、Other 0.14 ms。

sourceのProsはguaranteed memory size、material/lighting complexityへのscaling。Consはmany extra passesのfixed cost、detailed geometryでのreconstruction難度。future possibilityとしてmultiple refractionやtransparent DOFを挙げる。

---

## 12. Acknowledgements / References / Contact（slides 179–185）

sourceはSebastien Aaltonen、Scott Anderson、Simon Brown、Antoine Cohade、Kathia Contreras、Kleber Garcia、Soufiane Khiat、Kristin Lague、Sebastien Lagarde、Timothy Lottes、Alix Michel、Greg Mitrano、Masayoshi Miyamoto、Daniel Suttor、Natasha Tatarchuk、Rinaldo Tjan、Habib Zargarpour、Weta Realtime team at Unity、Michal Drobot、Stephen Hill、James McLarenらへ謝辞を示す。

ReferencesはBurns/Hunt Visibility Buffer、Schied/Dachsbacher deferred attribute interpolation、Engel Triangle Visibility Buffer、Nanite、Hable Visibility Buffer/material graphs、Drobot Geometry Pipeline/VRS、McLaren Deferred Texturing、Mallet/Yuksel adaptive shading、Hardware VRS資料、meshoptimizer、Aaltonen primitive-ID measurements/HypeHype、Cass OIT、Thibieroz PPLL、Moment-Based OIT、Pharr et al. stochastic texture filteringなどをsource slides 181–183のgroupingに沿って保持する。

Contact: `www.visiblethreshold.com` / `jhable@visiblethreshold.com`。

Slide 185は`QUESTIONS / Questions?`のみで新しい技術情報がないため、Preservation Mapでは`omitted-with-reason`とする。ContactとQ&A context自体はslide 184およびこの節に保持する。

---

## 13. Source-faithful takeaways

この資料の中心は単にshade回数を減らすことではない。

- **geometry visibilityをfull fidelityで確定し、expensive shading rateだけを分離する**。
- quad/helper-lane costをtriangle sizeと結びつける。
- Primitive IDのportable pathとしてLeading Vertexを設計しcluster compressionまでつなげる。
- implicit derivativeをanalytic derivativeへ置き換える。
- edge bitmask + constrained 4-region searchでgeometry borderを壊さずsparse samplesを再構築する。
- lower shading rateとsorting/reconstruction/management overheadの交点を測る。
- min-specではForward/GBufferの方が合理的な場合を残す。
- 同じsparse infrastructureをbounded-memory OITへ応用する可能性を示す。

したがってsourceのproduction lessonは、VBuffer/VRSを機能単体で採用することではなく、**triangle density・material complexity・GPU class・reconstruction overheadを同じperformance modelで測り、移行点を決めること**にある。
