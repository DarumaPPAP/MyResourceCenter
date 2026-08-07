# Adaptive Voxel-Based Order Independent Transparency（AVBOIT）

<!-- KNOWLEDGE_ENHANCED_V1 -->
<!--
tags: Transparency, OIT, AVBOIT, Voxel, Blending
level: algorithm / implementation
engine: General
source_format: PDF
language: ja (technical identifiers preserved in English)
-->

> **Knowledge Note**: 原資料の技術内容を保持した日本語版です。API名、Shader/関数/変数名、アルゴリズム名、GPU用語は検索性を優先して英語表記を残しています。

## この資料で分かること
- Exact/Stochastic/Approximate OITの分類とコスト差
- Adaptive Voxel-Based OITが透明fragmentをどう集約するか
- 大量transparent geometryを安定して合成するためのtrade-off

## 実装・設計へ持ち帰るポイント
- transparent問題はsortingだけでなく、memory bandwidthとfragment overdrawの問題として扱う
- 画質要求に応じてexactnessを選び、全surfaceへ高コストOITを適用しない
- particle/hair/glassなどcontent種別ごとにOIT適用範囲を切る

## 読むときの注意点
- OITはVRAMと帯域を食いやすいので、4Kやmobileでは特に注意
- 既存のdepth-based effect、fog、post processとの合成順を必ず検証する

## 検索キーワード

`Transparency`, `OIT`, `AVBOIT`, `Voxel`, `Blending`

---

> **図版方針**: GitHubでの可読性を優先し、主要図は原資料の技術内容・数値を保持した日本語SVGとして再構成しています。元の抽出／再構成WebPは比較・出典確認用に残しています。


- **原資料**: `AVBOIT_SIG2025_MDROBOT-final.pdf`
- **イベント**: SIGGRAPH 2025 Advances in Real-Time Rendering in Games
- **発表**: Michal Drobot / Activision Central Technology
- **言語**: 日本語訳。OIT、MBOIT、WBOIT、VBOIT、transmittance / extinction等は英語併記。

## 問題設定

GameのtransparencyはGlass、VFX Mesh、VFX Cardなどで大量に使われる。通常のalpha blendはorder-dependentなので、正しい結果にはback-to-front orderが必要。

Painter's Algorithmは正確だが、pixelごとに全eventの順序を解く必要がある。

## 既存OITの分類

### Exact

- Linked List
- Depth Peel
- Bounded A/K Buffer

長所: exact。短所: bandwidth / memory / synchronization costが大きい。

### Stochastic

Ditherしてspatial / temporal supersamplingで収束。Cheapだがsituational。

### Approximate Weighted Blend

Weighted Sum / Weighted Average / Weighted Blended OITなど。ゲームでは一般的で低costだが、weight tuningがad-hocでocclusionを正確に表しにくい。

## Transmittance Integralとして考える

透明eventを「colorを並べ替える問題」ではなく、depth方向の **transmittance function** を近似する問題として捉える。

代表的なapproach:

- Transmittance Function Mapping
- Moment-Based OIT（MBOIT）
- Wavelet-Based OIT（WBOIT）
- Voxel-Based OIT（VBOIT）

まずlow-resolution prepassでtransmittance/extinction functionを構築し、その後full-resolution transparency renderingで任意順序から参照する。

## Call of Dutyでの過去方式

従来はmanual sort order + CPU sortを中心に運用。Black Ops 4系では9-layer A-bufferも使用。

9-layer A-bufferは4K RGB時に約 **754 MB**規模まで膨らみ、modern VFXではoverflow頻度・maintenance cost・multi-resolution対応も問題になった。現行非OIT比で **2.5x超**のperformance hitになるケースもあった。

Call of Dutyで特に重要な要件:

- Smoke grenadeのocclusionはgameplay feature
- Colored glass（polychromic transparency）
- Long-distanceでのrobustness
- Memory / performance

## MBOIT / WBOITの弱点

MBOITはmomentからtransmittanceを復元するが、thin opaque featureのstep functionを表現しにくく、depth complexity増加でcurveが崩れる。つまり **depth-complexity invariantではない**。

WBOITはwaveletによるdepth分離でMBOITより良い場面がある一方、camera/depth shiftに対して **shift invariantではない**。Wavelet frequencyの境界を跨ぐとringingのようなocclusion oscillationが発生する。

新方式には:

- Complexity invariant
- Shift invariant

が必要と判断。

## VBOITの発想

Volumetric Fogと同様、camera frustumをdepth sliceへ分割し、transparent eventのextinctionをvoxel/froxelへsplatする。

基本algorithm:

1. Depth slice distributionを作る
2. Volumetric extinction bufferをclear
3. Transparencyをlower-resolution extinction volumeへsplat
4. View ray方向にextinctionを積分して3D LUTを作る
5. Opaque geometryをrender
6. Transparencyを任意順序でrenderし、surface depthでintegrated extinctionをsample
7. Backgroundとresolve

![Adaptive voxel depth distribution（page 49）](./images/avboit__049_ja.svg)

*図: Adaptive voxel depth distribution（page 49） — **原資料の技術内容を基に日本語で再構成***

## Depth distribution

Parametric logarithmic curveを使用。

調整可能:

- Far plane
- Linearization factor
- Slice count

128 slices / 1024 slices等で、near-camera precisionをほぼ一定に保ちつつfar rangeを伸ばす。

## Extinction voxelization

Alphaを直接multiplyする代わりにextinction（log space）へ変換し、`InterlockedAdd` を使う。

```hlsl
float extinction = saturate(-log(1.0 - alpha) /
    -log(1.0 / ((float)VBT_EXTINCTION_BIT_MASK)));
uint depthSlice = depth * (float)VbtGetVoxelSliceCnt();
uint uintExtinction = ((float)VBT_EXTINCTION_BIT_MASK) * extinction + 0.5;
InterlockedAdd(vbt[uint3(coord, depthSlice)], uintExtinction);
```

1080p PS5・17M overdraw pixelsの例:

| Splat | Time |
|---|---:|
| MRT MUL | 0.75 ms |
| U32 atomic | 0.91 ms |
| Packed U8 | 0.89 ms |

## 8-bit packingとoverflow

U32/voxelはmemory過多なので4つの8-bit sliceをU32へpack。ただし通常のinteger addではbyte carryとoverflowが問題になる。

CompareExchange spinlockでsaturating addを実装できるが **1.95 ms**まで上がり、2〜10倍costになるケースがある。

### Overflow-Min Depth trick

重要な観察:

> View ray積分では、一度extinctionが飽和したdepthより後ろの値は最終結果に影響しない。

そこでoverflow発生時に `InterlockedMin` で最初のoverflow depthを記録し、integration時にそこからsaturate / stopする。

これによりpacked U8の軽さを維持しながらoverflow artifactを抑える。

- U8 + spinlock: 1.95 ms
- U8 + overflow-min: **0.91 ms**

## RGB extinction

RGBを10-bit field等へpackして単一atomicで更新。Monochromeより少しcache効率は落ちるが、single U32 updateを維持できる。

例:

| Method | Time |
|---|---:|
| MRT 8UNORM MUL | 0.75 ms |
| MRT RGB10 MUL | 0.81 ms |
| U8 Overflow Min | 0.91 ms |
| RGB 10|10|10 Overflow Min | 0.95 ms |

![AVBOIT integration process（page 61）](./images/avboit__061_ja.svg)

*図: AVBOIT integration process（page 61） — **原資料の技術内容を基に日本語で再構成***

## Integration

Compute Shaderで全sliceをfront-to-backに走査しextinction integral LUTを生成。Saturationまたはoverflow depthへ到達したrayはearly stopできる。

## Splat aliasing

Point splatではsurface depthがslice境界を跨ぐとextinctionの配置が急変しaliasingする。

対策は **Linear Splatting**。

- slice fractionに応じZ / Z+1へ分配
- RGBは2 splats
- cache line内で独立するためcost増は小さい

1080p PS5 / 17M overdraw:

| Method | Time |
|---|---:|
| Mono Point | 0.75 ms |
| Mono Linear | 0.81 ms |
| RGB Point | 0.91 ms |
| RGB Linear | 0.95 ms |

## 設計上の意味

VBOITはeventを直接sortするのではなく、**occlusion functionをview-space voxel gridへ集約**する。Depth complexityが増えても「同じvoxel内のextinctionが増える」だけなので、Moment/Waveletのglobal coefficient変形よりbehaviorが局所的で安定しやすい。

![RGB AVBOIT performance results（page 100）](./images/avboit__100_ja.svg)

*図: RGB AVBOIT performance results（page 100） — **原資料の技術内容を基に日本語で再構成***

## Knowledge Library 向け要点

- Transparency OITを「sort問題」ではなく「transmittance integral approximation」として見る。
- MBOITはdepth complexity、WBOITはdepth shiftに弱いケースがある。
- Voxelizationはmemoryを使うが、spatial/depth localityが強くrobust。
- Alphaではなく `extinction = -log(1-alpha)` に変換するとadditive atomicへ落とせる。
- Packed byte overflowはspinlockで正確に直すより、**最初の飽和depthだけ保存して積分を止める**方が速い。
- Linear splattingでdepth quantization aliasingを低costに低減できる。
- Smokeの「完全に隠す」などgameplay-critical occlusionでは、単なる見た目以上にOITのrobustnessが重要。

---

## Knowledge Notes — 検証チェック

- [ ] 原資料の数値を採用する前に、対象GPU / 解像度 / quality preset / frame conditionを確認したか
- [ ] 自分のengineへ移植する際、API・rendering architecture・memory modelの差を洗い出したか
- [ ] 平均ケースだけでなくworst case、camera cut、dynamic object増加、overdraw増加などを計測したか
- [ ] GPU timeだけでなくVRAM、bandwidth、CPU setup、shader occupancy / register pressureも確認したか
- [ ] 画質改善とperformance改善を同時に変更せず、A/B比較できる状態にしたか

### Knowledge化するときに残すべき情報

- **採用理由**: なぜ他方式ではなくこの方式を選んだか
- **捨てた案**: 何が遅かった／壊れた／運用しづらかったか
- **性能値**: GPU・resolution・quality・scene条件をセットで記録
- **制約**: 対応surface、platform、temporal dependency、memory上限
- **再現方法**: debug view、capture point、test scene、比較基準
