# Alan Wake 2 — Visibility Buffer + Software Variable Rate Shading

**結論:** Alan Wake 2のVisibility Buffer RenderingとSoftware VRSは、Geometryの可視性情報を最小限のBufferへ記録し、Material / LightingをCompute側で再構築することで、**Shading RateをMaterial単位でSoftware制御できる余地を作った**実装である。Hardware VRSの単純な置き換えではなく、Wave内のLaneを再配置して4×4 Tile内のQuadを効率よく処理するGPU Algorithmとして理解するのが重要。

資料から得られる核心は、Visibility Bufferそのものよりも、**Geometry Identification、Attribute Reconstruction、Wave Compaction、per-material Shading Rateを1本のCompute Pipelineとして繋いだこと**にある。

## 適用範囲

この資料が特に有効なのは次の用途。

- Visibility Buffer / Deferred Material Evaluationの設計
- Compute Shader中心のMaterial Shading Pipeline
- Software Variable Rate Shading
- Wave Intrinsics / Quad Intrinsicsの実践的利用
- MaterialごとにShading Rateを変えたい場合
- Ray Traced Reflection等の高価なShadingを粗く評価する最適化
- Hardware VRSのAPI制約より細かい制御を必要とする場合

この手法はURP / HDRPの標準機能をそのまま置換するものではない。Render Pipeline全体のMaterial Evaluation方式を変えるため、既存Pipelineへの導入コストは高い。

## 1. Visibility Bufferの基本発想

Traditional G-BufferではRaster Pass時にNormal、Base Color、Roughnessなど多くのMaterial Attributeを書き出す。

Visibility BufferではRaster段階で保持する情報を極力減らす。

```text
Rasterization
    ↓
Visibility Buffer
├─ Model / Instance ID
├─ Triangle ID
├─ Barycentric information
└─ Depth
    ↓
Compute Shading
    ↓
Reconstruct triangle attributes
    ↓
Material + Lighting
```

![Visibility Buffer Architecture](images/visibility_vrs__031_ja.svg)

RasterとMaterial Shadingを分離すると、後段Computeで「どのPixelを、どのRateで、どのMaterial Logicで処理するか」をSoftware側で組み替えやすくなる。

## 2. 資料で使われるVisibility情報

資料では実装上、Model IDとTriangle IDを中心にGeometryを特定する。

代表的なPackingは次のように示される。

```text
16 bit : Model ID
16 bit : Triangle ID
 8 bit : Material Index (additional information)
```

実際の必要情報はAsset PipelineとMesh Formatによって変わる。Static GeometryではLightmap UVやIrradiance関連Dataが必要になる場合もある。

重要なのは「G-Bufferを全部消せば速い」ではない。後段でAttributeを復元するCostと、Raster時のBandwidth削減を交換している。

## 3. Barycentric / Attribute Reconstruction

Compute ShadingではPixelが属するTriangleを特定し、Vertex Attributeを再構築する。

概念的には、

\[
A(P)=b_0A_0+b_1A_1+b_2A_2
\]

- `A_i`: Triangle VertexのAttribute
- `b_i`: Barycentric Weight

となる。

資料では`EvaluateAttributeAtSample`などを利用し、Sample Positionに対応したAttributeを扱う構成が示される。

ここでPosition、Normal、UV、Tangentなどを必要以上に毎Pixel再構築するとALU / Memory Loadが増えるため、Materialごとに本当に必要なAttributeを絞ることが重要になる。

## 4. なぜSoftware VRSなのか

Variable Rate Shadingの目的は、すべてのPixelを必ず1回ずつFull Shadingするのではなく、視覚的に差が出にくい領域では複数Pixelへ1回のShading結果を共有すること。

```text
1×1 : 1 pixelごとにshade
2×2 : 4 pixelsで1 shade
4×4 : 16 pixelsで1 shade
```

ただしHardware VRS / Consumer APIだけでは、Remedyが求めるMaterial単位の柔軟な制御やIteration速度を十分に得られなかった。

そこでVisibility Buffer後段のCompute ShadingにSoftware VRSを組み込む。

## 5. Material単位でShading Rateを決める

Visibility BufferからMaterialを判定できるため、Pixel / Quadが所属するMaterialに応じてRateを選べる。

例えば概念的には、

```pseudo
rate = GetMaterialShadingRate(materialId)

switch rate:
    case Rate1x1:
        ShadeEachQuad()
    case Rate2x2:
        ShadeOneFor2x2Region()
    case Rate4x4:
        ShadeOneFor4x4Region()
```

実際の資料の工夫は、このRate判定そのものより、**Wave内で余ったLaneを別QuadのShadingへ再利用すること**にある。

## 6. 4×4 TileをWaveで処理する

資料では16 laneのWaveを4×4 Pixel Tileに対応させる考え方が示される。

通常の1×1 Shadingでは各Laneが担当Pixel / Quadを処理する。

Coarse Rateでは必要なShading数が減るため、そのままだとWave内にIdle Laneが発生する。

```text
4×4 Tile

A A B B
A A B B
C C D D
C C D D

2×2 rateなら
A/B/C/Dの代表だけShadeすればよい
```

ここでActiveなQuadをWave先頭へCompactし、空いたLaneへ別Quadを詰める。

![Software VRS Wave Compaction](images/visibility_vrs__045_ja.svg)

## 7. Wave Compaction

概念Algorithmは次のように整理できる。

```pseudo
isActive = IsRepresentativeLane(shadingRate)
activeMask = WaveActiveBallot(isActive)
activeCount = CountBits(activeMask)

if isActive:
    compactIndex = PrefixCount(activeMask, laneIndex)
    compactedWork[compactIndex] = currentQuad

WaveBarrier()

if laneIndex < activeCount:
    work = compactedWork[laneIndex]
    result = Shade(work)
    StoreSharedResult(work.outputIndex, result)

WaveBarrier()

ReconstructPerPixelOutput()
```

資料ではWave / Quad IntrinsicsとGroupshared Memoryを使い、Shader Resultを必要なPixelへ戻す。

## 8. Groupshared Memoryと同期

実装例では16個の`float4`相当をGroupshared Memoryへ置き、Shading Resultを一時保存する。

```hlsl
// conceptual shape
groupshared float4 shadingResults[16];
```

あるLaneが書いた結果を別Laneが読むため、Read / Write順序を保証するBarrierが必要になる。

Wave Intrinsicsがあるから同期不要、とは限らない。Groupsharedへ結果を書き、後段で異なるLaneが読む場合はPipeline上のMemory Orderingを明示する。

## 9. Quad Intrinsics

2×2 Pixel関係の値共有には`QuadReadAcrossX` / `QuadReadAcrossY`系の操作が使える。

Quad内のNeighbor値を読むことで、代表Laneで計算した値を隣接Pixelへ伝搬できる。

Hardware / Shader ModelによってIntrinsicsのSupportやWave Size前提が異なるため、Production実装ではTarget GPUとAPIを固定して検証する必要がある。

資料では整数Bit Operationで同等のIndex Manipulationを行う考え方も扱われる。

## 10. Morton Orderを使ったIndexing

4×4 Tile内のPixel / Quadを扱う際、2D座標とLane Indexの変換が頻繁に発生する。

Morton / Z-orderのようなIndexingを使うと、隣接PixelをBit Operationで扱いやすくなる。

```text
2D tile coordinate
      ↓
Morton-sorted lane/index
      ↓
Wave / Quad neighbor operation
      ↓
output pixel coordinate
```

ここは単なるデータ整列ではなく、Lane再配置を安価に実装するための一部になっている。

## 11. 2×2と4×4で差が小さくなる理由

直感では4×4は2×2よりShading回数がさらに1/4になるので、大幅に速くなりそうに見える。

しかし資料の実測では、2×2→4×4の差はそれほど大きくないCaseがある。

理由は、

- どちらも最終的にはWaveを起動する
- Outputは最終Pixelごとに必要
- Visibility / Reconstruction / Write Costは残る
- Rateを粗くしても全Pipeline Costが1/4になるわけではない

から。

**Shading Costだけを削っても、固定Costが支配的になるとScalingが止まる**という典型例である。

## 12. Performance — RTX 3070 / 1920×1080

資料内の代表値を整理する。

| Case | Screen / total-like cost | Compute shading-like cost |
|---|---:|---:|
| Visibility + Material + Lighting sample | 約2.55 ms | — |
| Feature OFF / full 1×1 baseline | 約2.17 ms | — |
| Title screen / mostly 1×1 | 約2.01 ms | 約1.89 ms |
| 2×2 everywhere | 約1.36 ms | 約1.25 ms |
| 4×4 everywhere | 約1.23 ms | 約1.05 ms |
| Realistic world / dynamic rate | 約1.54 ms | 約1.33 ms |
| Reflections / dynamic rate | 約1.19 ms | 約1.04 ms |
| Reflections feature OFF | 約1.77 ms | — |

![Visibility VRS Performance](images/visibility_vrs__145_ja.svg)

数値は資料内のRTX 3070 / 1080p測定例。別GPU、別Scene、別Material構成へそのまま外挿しない。

## 13. Title Screenで遅くなるCase

Software VRSは常に速いわけではない。

Title Screenのようにほとんどが1×1 Rateで、Coarse Shadingによる削減が少ない場合、Compaction / ReconstructionなどSoftware VRSのOverheadだけが残る。

資料ではFeature OFFより数%遅くなるCaseが示される。

これは非常に重要な採用条件。

```text
Benefit = Reduced Expensive Shading
          - Compaction Cost
          - Reconstruction Cost
          - Synchronization Cost
          - Extra Indexing / Memory Cost
```

高価なMaterialが多くCoarse Rateを使えるSceneほど利益が出やすい。

## 14. Reflectionで効果が大きい理由

Reflection Shadingのように1 SampleあたりのMaterial / Lighting Costが高い領域では、Shading回数を減らす価値が大きい。

逆に非常に軽いUnlit Materialでは、Software VRS Infrastructureの固定費が相対的に大きくなる。

そのためShading Rateは画面位置だけでなくMaterial Costと結びつけるのが合理的。

```pseudo
if material.IsVeryExpensive:
    rate = 2x2 or 4x4
else if material.RequiresSharpDetail:
    rate = 1x1
```

実際にはTemporal Stability、Edge、Alpha Test、Normal Detail等もRate決定へ含める必要がある。

## 15. G-Buffer削減とのTrade-off

Visibility Bufferを使えばG-Bufferを完全に不要にできる、と単純化しない。

資料でもBuffer削減をさらに進める案は、複雑性とのTrade-offで採用価値が薄いと判断されている。

Optimizationでは、

```text
Memory / Bandwidth saving
        vs
Attribute reconstruction
Material indirection
Debug complexity
Pipeline complexity
```

を比較する。

「Render Targetを1枚減らせる」だけではArchitecture変更の十分な理由にならない。

## 16. 実装順序

同様のPipelineを研究する場合は、最初からSoftware VRSまで入れない方がよい。

### Step 1 — Visibility Buffer

- Geometry IDを安定して書く
- Triangle / Instance lookupを成立させる
- DepthとBarycentric Reconstructionを検証する

### Step 2 — Compute Material Shading

- Full 1×1でReference Imageと一致させる
- Material Attribute Reconstructionを検証する
- G-Buffer方式とのGPU Costを比較する

### Step 3 — Fixed 2×2 Rate

- Quad共有だけ入れる
- Image QualityとSpeedupを測る

### Step 4 — Dynamic Rate

- Material / passごとにRate選択
- Wave Compaction
- Groupshared Result Reconstruction

### Step 5 — Production QA

- Motion
- Thin geometry
- Alpha test
- Specular highlight
- Reflection
- Transparency境界
- Temporal effectとの相互作用

を確認する。

## 17. 失敗しやすい実装

### Wave Sizeを暗黙に決め打ちする

Target GPU / APIのWave特性を確認せずLane Mappingを書くと破綻する。

### Barrier不足

Groupsharedへ書いた結果を別Laneが読む場合、正しい同期が必要。

### 1×1が多いSceneでも常時有効

Coarse Rateがほぼ使えないならOverheadだけ増える可能性がある。

### Material Edgeを無視する

異なるMaterialを同じCoarse Shading Resultで共有するとVisual Errorが出る。Rate SelectionとWork Groupingで境界を保護する。

### Pixel Countだけで性能予測する

2×2=1/4、4×4=1/16のFrame Costになるわけではない。固定Costを計測する。

### Temporal Pipelineとの整合を無視する

Motion Vector、TAA / Upscaler、Specular Aliasなど他のTemporal / Spatial処理と組み合わせたときのVisual Stabilityを別途検証する。

## 18. Unity / URPへ応用する場合

以下は資料から導く応用案で、Alan Wake 2の実装をUnityへそのまま移植する手順ではない。

URP標準Forwardへ局所的に足すだけでは成立しにくい。Visibility Buffer方式はGeometry PassとMaterial Evaluationの責務を再編するため、Custom Renderer / RendererFeature群 / Compute Material Pipelineなど大きめの設計になる。

研究用なら、

```text
Custom Visibility Pass
      ↓
ID + Barycentric-compatible data
      ↓
Compute Material Reconstruction
      ↓
Fixed 2×2 Software Rate
      ↓
Dynamic Material Rate
```

の順でPoCするのが安全。

まず1×1 Referenceが正しく描けない状態でVRSを入れると、Geometry Reconstruction ErrorとRate Errorを区別できなくなる。

## 19. Representation Decision

この資料では3 Figureを残す。

1. **Visibility Buffer Architecture** — RasterからCompute Material ShadingへのData Flow
2. **Wave Compaction** — 4×4 TileでActive QuadをLaneへ再配置する仕組み
3. **Performance** — 1×1 / 2×2 / 4×4 / Dynamic RateのCost比較

これらはSlide Screenshotではなく、SourceのAlgorithm Semanticsを実装判断向けに再構成する。

## 20. 実装チェックリスト

- [ ] Visibility Bufferへ何をPackするかBit Budgetを固定した
- [ ] Triangle / Model IDからVertex Attributeを再構築できる
- [ ] Full 1×1 Compute ShadingをReferenceとして確立した
- [ ] Material境界を跨いでCoarse Resultを共有しない
- [ ] Wave Size / Quad IntrinsicsのTarget Supportを確認した
- [ ] Groupshared Read / Writeへ必要なBarrierを入れた
- [ ] Morton / Lane MappingをUnit TestまたはDebug Viewで検証した
- [ ] 1×1主体SceneでOverheadを計測した
- [ ] Expensive Material / ReflectionでSpeedupを計測した
- [ ] 2×2→4×4で固定Costが支配していないか確認した
- [ ] Motion / Specular / Thin GeometryでVisual QAした
- [ ] Hardware VRSとの比較理由を記録した

## 21. Evidence Quality

- Source: `Advances_SIGGRAPH_2024_VisibilityVRS-SIGGRAPH_Advances_2024.pptx`
- Document ID: `DOC-951E68AE9350`
- Talk: `A Visibility Buffer Rendering Pipeline and Software-Based Variable Rate Shading in Alan Wake 2`
- Authors: Matti Hietala / Henrik Eurén, Remedy
- Evidence use: Visibility Buffer structure、Wave/Quad based Software VRS、RTX 3070 performance examples
- Figure policy: source semanticsを保持した再構成図

Performance値は資料内Case Studyとして保持し、一般GPUの保証値とはしない。

## 参考資料

- `Advances_SIGGRAPH_2024_VisibilityVRS-SIGGRAPH_Advances_2024.pptx`
- MyResourceCenter Evidence Workspace: `sources/evidence/DOC-951E68AE9350/`
