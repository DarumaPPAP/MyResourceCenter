<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
tags: Transparency, OIT, AVBOIT, Voxel, Blending, GPUOptimization
level: algorithm / implementation
engine: General
source_format: PDF
source_scope: full
coverage_status: complete
knowledge_pipeline: progressive-rebuild-v2
language: ja
-->

# Adaptive Voxel-Based Order Independent Transparency — AVBOIT

## この資料で分かること

- Production向けOITで「Layer数が増えても挙動が変わりにくい」「Camera/Depth shiftでArtifactが揺れにくい」表現が必要になった理由。
- A-Buffer / MBOIT / WBOITのFailureを踏まえて、View-space VoxelへExtinctionを集約するVBOITへ到達したDecision Trail。
- Alpha multiplicationを`-log(1-alpha)`でExtinction additionへ変換し、`InterlockedAdd`でVoxelizeする実装。
- 8-bit packingのOverflow/Carryを完全Saturating Addで直すのではなく、最初のZero-Transmittance Depthを記録して後方を捨てる設計。
- Sparse Occupancy、Zero-Transmittance Cull、Adaptive Depth WarpでMemoryとDepth PrecisionをSceneに合わせて使う方法。
- Source上のPS5計測値を、条件付きのProduction Dataとして読むための境界。

## 何が問題だったのか — 「平均的に綺麗」では足りない

Transparencyを正確に並べるA-Buffer系はLayer storageとSort costが増えやすい。一方、Moment-Based OITは有限MomentでTransmittance curveを近似するため、薄いNear-Opaque SurfaceやDepth Complexityの増加でstep-likeな遮蔽を安定して表現しにくい。Wavelet-Based OITはDepth separationに強い場面を持つが、Wavelet basisがDepth shiftに対して不変ではなく、CameraやSurfaceの移動でfrequency boundaryを跨ぐとOcclusionが揺れる。

この比較からSourceが新方式へ要求した性質は、**Complexity invariance**と**Shift invariance**。ここがVBOITの出発点になる。

| 方式 | 得られるもの | Production上のFailure |
|---|---|---|
| A-Buffer | Layerを保持して高精度にresolve | Memory / Sort / Layer上限 |
| MBOIT | Compactな関数近似 | Depth ComplexityやNear-Opaque stepで不安定 |
| WBOIT | Depth separationを改善できるCase | Depth shiftでbasis boundaryを跨ぐとoscillation |
| VBOIT | View-space voxelへExtinctionを集約 | Depth slice解像度と同一slice重なりが新しい制約 |

## VBOIT — Surfaceを並べるのではなくExtinction Fieldを作る

Camera FrustumをDepth sliceへ分け、Transparent EventをLow-resolution VolumeへSplatする。基本Flowは次の通り。

1. Depth distributionを定義。
2. Extinction VolumeをClear。
3. Transparent EventをVoxelへAtomic Splat。
4. View ray方向へ積分してIntegrated Transmittance LUTを生成。
5. Opaqueを描画。
6. Transparencyを任意順序で描画。
7. Surface depthでIntegrated ExtinctionをSampleしてResolve。

![Adaptive voxel depth distribution](./images/avboit__049_ja.svg)

*原資料の技術内容を基に日本語で再構成（p.49周辺）。*

Depth distributionはParametric logarithmic curveを使い、Near側へ高いprecisionを配る。Far plane / Linearization factor / Slice countを組み合わせ、Far coverageを伸ばしながらNearの実空間slice幅を極端に悪化させない。

## AlphaをAtomic Add可能な量へ変換する

Transmittanceは本来multiplicationだが、整数Atomicにmultiplicationはない。そこでAlphaをLog-space Extinctionへ変換する。

```hlsl
float extinction = saturate(
    -log(1.0 - alpha) /
    -log(1.0 / ((float)VBT_EXTINCTION_BIT_MASK)));

uint uintExtinction =
    ((float)VBT_EXTINCTION_BIT_MASK) * extinction + 0.5;

InterlockedAdd(vbt[uint3(coord, depthSlice)], uintExtinction);
```

考え方は単純で、`Transmittance multiplication → -log → Extinction addition`へ変換する。1080p / PS5 / 17M overdraw pixelsのSource例ではMRT MUL 0.75msに対しU32 Atomic 0.91ms。少し高いが、Camera-facing quadに限定されない一般的なMesh/VFX voxelizationへ進める。

## Packing Failureを「完全修復」しない

U32 / sliceではVolume Memoryが大きいため、複数8-bit sliceを1 U32へpackする。しかし8-bit OverflowとCarryが隣fieldへ漏れる。正確なSaturating Addを`InterlockedCompareExchange` loopで実装すると、SourceのReferenceでは2〜10倍高くなる。

ここで採用した観察が重要。

> Ray integrationではTransmittanceが0まで飽和したDepthより後ろのExtinctionは最終画像へ寄与しない。

Overflow発生時に`InterlockedMin`で最初のOverflow Zを記録し、IntegrationをそのDepthで飽和・終了する。壊れた後方fieldを読む必要をなくすことで、Overflowそのものを高costに修正しない。

RGB Extinctionも10-bit fieldへ8-bit valueを配置し、single U32 atomicを維持する。Source例ではRGB 10/10/10 Overflow-Minが約0.95msで、Scalar pathとの差を小さく抑える。

![AVBOIT integration process](./images/avboit__061_ja.svg)

*原資料の技術内容を基に日本語で再構成（p.61周辺）。*

## Alias / Sparse Volume / Zero-Transmittance

Point SplatではEventがSlice boundaryを跨ぐ瞬間にExtinctionがjumpするため、ZとZ+1へFractional weightで分配するLinear Splattingを使う。Sampling側でもHW Linear samplingとDepth biasを組み合わせ、Self Occlusionを抑える。

一方、Extinction VolumeはXY/ZともSparse。そこでLow-resolution Occupancy Bit Bufferを先に作り、Clear / IntegrationをOccupied regionだけへ限定する。Sourceの1440p例ではClear+Integrateが0.353msから約0.050msへ下がる。

さらにIntegrated Transmittanceが0になった最初のDepthをTile単位でConservative Depthへ書き、後方Transparent/Opaque Drawを止める。4K Depth BufferのSource例ではFullscreen `SV_DEPTH` 0.200msに対しTile Quad approach合計0.014ms。VBOIT本体の追加costを、描かなくてよい後方Pixel削減で取り戻す。

## Adaptive VBOIT — Memory量ではなく「必要なDepth」へPrecisionを配る

固定Sliceの最大Failureは、複数Eventが同じSliceへ入ると順序を区別できないこと。Occupancy Prepassですでに空のDepth rangeが分かるため、Virtual Z occupancyをPrefix Sumでcompactし、空区間を圧縮したDepth Warp LUTを作る。

- Occupied rangeへPhysical Sliceを集中。
- Empty rangeは圧縮。
- Filterable boundaryをmarkし、空区間を跨ぐInterpolationを防止。
- Physical slice数へ入らなければVirtual resolution / Log curveを調整。

つまり同じMemory poolのまま、Scene contentに応じて**Memory ↔ Depth Precision**を動的に交換する。

![RGB AVBOIT performance results](./images/avboit__100_ja.svg)

*原資料の技術内容を基に日本語で再構成（p.100周辺）。*

## Performanceを読むときのポイント

SourceではPS5を中心にMBOIT / WBOIT / VBOITを同じTransparency Frameworkで比較している。代表例ではZero-Transmittance Cull込みVBOITがAlpha Blendに近いTotalへ寄り、Transparentだけでなく後方Opaque Pixelも削減する。

ただし数値を別Projectへ一般化してはいけない。Resolution、Overdraw、VRS、Volume resolution、Scene contentが結果を大きく左右する。この資料から再利用すべきなのは特定msではなく、**Representation Failureを特定し、そのFailureをSparse/AdaptiveなData Structureへ変換してBudgetを回収する設計手順**。

## 情報境界

- 原本PDF全体をSourceとして再確認し、既存Knowledge NoteのFactを原本と照合して再構成した。
- 外部SourceでTechniqueを補完していない。
- Source上のPerformance値は記載条件とセットで扱い、一般GPU性能としては扱わない。
- 既存3 SVGはRepresentation Decisionで再評価し、Depth mapping / Integration / Performance比較の理解をProse/Tableより速くするため継続採用した。Decision TrailはSourceにない矢印因果を増やさないためTableを選択した。
