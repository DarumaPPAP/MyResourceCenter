# Variable Rate Shading with Visibility Buffer Rendering

<!-- KNOWLEDGE_ENHANCED_V1 -->
<!--
tags: VisibilityBuffer, VRS, QuadUtilization, HelperLane, GPUOptimization
level: implementation / optimization
engine: General
source_format: PPTX
language: ja (technical identifiers preserved in English)
-->

> **Knowledge Note**: 原資料の技術内容を保持した日本語版です。API名、Shader/関数/変数名、アルゴリズム名、GPU用語は検索性を優先して英語表記を残しています。

## この資料で分かること
- Visibility Buffer renderingでshading workを後段へ移す利点
- VRSとquad utilization/helper laneの関係
- fragment shaderの無駄実行を減らすための実装上の工夫

## 実装・設計へ持ち帰るポイント
- pixel countだけでなくquad occupancyを測ることでfragment costの原因が見える
- visibility passとmaterial shadingを分離するとshading rate制御の自由度が上がる
- VRSはrate設定だけでなくderivative/texture LODへの影響も含めて評価する

## 読むときの注意点
- thin geometryやalpha testはquad utilizationが悪化しやすい
- material diversityが高いと後段shadingのindirection/cache costが増える

## 検索キーワード

`VisibilityBuffer`, `VRS`, `QuadUtilization`, `HelperLane`, `GPUOptimization`

---

> **図版方針**: GitHubでの可読性を優先し、主要図は原資料の技術内容・数値を保持した日本語SVGとして再構成しています。元のWebPは比較・出典確認用に残しています。


- **原資料**: `Advances_SIGGRAPH_2024_VisibilityVRS-SIGGRAPH_Advances_2024.pptx`
- **講演者**: John Hable / Visible Threshold, LLC
- **形式**: SIGGRAPH 2024 Advances in Real-Time Rendering in Games
- **変換方針**: 本文・speaker notesを日本語化。API名、HLSL識別子、論文名、`Visibility Buffer`、`VRS` 等の技術語は英語を維持。

## 1. 講演の主題

本講演の中心は、**Visibility Buffer（VBuffer）でジオメトリのラスタライズ率とシェーディング率を分離し、Software Variable Rate Shading を成立させる**ことにある。

人間の知覚では、全ピクセルを等しく精密に計算するよりも、ジオメトリ境界などの強い勾配を維持することが重要である。そこで、

1. ジオメトリ境界はフルレートで正確に保持する。
2. 境界内部ではサンプル数を減らす。
3. `Instance ID`、Depth、Geometry Normalを使ったedge-aware reconstructionで復元する。

という方針を採る。

![2×2 VRS mapping とQuad Utilization（slide/page 31）](./images/visibility_vrs__031_ja.svg)

*図: 2×2 VRS mapping とQuad Utilization（slide/page 31） — **原資料の技術内容を基に日本語で再構成***

## 2. Quad Utilization と Helper Lane

Pixel Shaderは内部的に2×2の**quad**単位で実行される。三角形がquadの一部しか覆わなくても、残りのlaneは`Helper Lane`としてシェーダーを実行し、結果だけが破棄される。

概算では次の傾向になる。

| 三角形サイズ | Quad Overdrawの目安 |
|---|---:|
| 大きい三角形 | 約1× |
| 約10 pixelの一般的なゲーム三角形 | 約2× |
| 1 pixel三角形 | 4× |

重要なのは、Quad Overdrawは「超高密度Nanite級メッシュだけの問題」ではない点である。10 pixel程度の三角形でも約2倍のPixel Shader workになるため、一般的なゲームでも十分大きなコストになる。

### Hardware VRSとの関係

2×2 VRSでは1 shading sampleが2×2 pixelを担当するが、quad生成そのものは三角形境界の影響を受ける。

| Triangle | 通常 | Hardware 2×2 VRS | 理想的Software VRS |
|---|---:|---:|---:|
| Large | 1× | 約0.25× | 0.25× |
| 約10 pixel | 約2× | 約1× | 0.25× |
| 1 pixel | 4× | 4× | 0.25× |

つまりHardware VRSは大きな三角形には効くが、tiny triangleではquad生成コストを消せない。VBuffer + Software VRSは、この制約からシェーディングを切り離すことを狙う。

![Visibility Buffer Rendering pipeline details（slide/page 45）](./images/visibility_vrs__045_ja.svg)

*図: Visibility Buffer Rendering pipeline details（slide/page 45） — **原資料の技術内容を基に日本語で再構成***

## 3. Forward / Deferred / Visibility Buffer

### Forward

Material EvaluationとLightingを同一Pixel Shaderで実行する。tiny triangleでは両方がquad overdrawの影響を受ける。

### Deferred

1. GBuffer Write
2. Lighting

に分離する。Lightingはfullscreen/compute側なのでquad overdrawの影響を受けにくいが、GBuffer material passは依然としてtiny triangleで高コストになる。

### Visibility Buffer

1. **Triangle / Primitive IDのみを出力**
2. Triangle IDからvertex/interpolatorを取得してMaterialを評価しGBufferへ書く
3. Lightingを評価

という3段構成になる。

1 pixel triangleの場合、Forwardは全体が約4×、DeferredはMaterial側が約4×なのに対し、VBufferでは重いMaterial/Lightingをscreen-space側へ移せるため、quad overdrawを大幅に回避できる。

## 4. Primitive IDの取得

候補は以下。

- `SV_PrimitiveID` / `gl_PrimitiveID`
- Non-Indexed Rendering
- Leading Vertex / Provoking Vertex
- Mesh Shaders
- Software Rasterizer
- Geometry Shader

### Leading Vertex / Provoking Vertex

`nointerpolate` / `flat` interpolationでは三角形全体が1つのprovoking vertexの値を使う。この性質を利用して、provoking vertexのIDをPrimitive IDとして使う。

利点:

- vertex reuse可能
- 約1 VS invocation / triangle
- 幅広いプラットフォームで実装可能

Sebastian Aaltonenによる比較を講演内で概算化すると次の通り。

| 方法 | NVIDIA | AMD RDNA1 | Intel Gen12 |
|---|---:|---:|---:|
| Leading Vertex | 1.0× | 1.0× | 1.0× |
| `SV_PrimitiveID` | 1.5× | 1.8× | 1.0× |
| Non-Indexed | 2.0× | 2.6× | 1.6× |

講演ではLeading Vertexを汎用パスとして最も有力と評価している。

### Cluster再配置アルゴリズム

64 tris / 64 verts程度のclusterを想定し、以下でprovoking vertexを割り当てる。

1. 各vertexのvalence（三角形接続数）を計算。
2. 各triangleについて、まだ使われていないvertexのうちvalenceが最も低いものを選ぶ。
3. 残ったtriangleはDFSでfree vertexまでの経路を探索。
4. 経路上のprovoking vertexを回転させ、未割当triangleへ空きを作る。

多くの場合、第1段階だけで解決できる。`meshoptimizer`のcluster生成に組み込み、割り当てに失敗したtriangleだけ次clusterへ残す方式を採る。

### Packed Cluster Data

cluster表現では先頭vertexを暗黙化し、残り2 indexを6 bitずつで格納できる。

- U32 source index: 約5.5 bytes/triangle（通常12 bytes）
- U16 source index: 約3.5 bytes/triangle（通常6 bytes）

ディスク上にはこの圧縮表現だけを保持し、起動時にMesh Shader / Leading Vertex / Regular GBuffer用indexへ展開することで、複数レンダリングパスのためにメッシュを重複保存せずに済む。

## 5. Mesh Pool

Triangle IDから3 vertexへアクセスするには、ジオメトリを多数の小Bufferではなく**大規模なmanaged mesh pool**へ集約するのが扱いやすい。

利点:

- Vertex/Index Buffer切替API call削減
- Triangle IDからglobal bufferへ直接アクセスしやすい
- mobileでもCPU overhead削減が期待できる

### Vertex Animation

VBuffer material evaluationでは各pixelが3 vertexをfetchする。Model Matrix程度なら軽いが、Wind、Skinningなど重いVertex Animationをその場で再実行するとコストが急増する。

そのため、複雑なvertex animationはcompute prepass等で事前計算してPositionを保存する必要がある。

> Memoryを払うか、再計算Performanceを払うかのトレードオフになる。

## 6. Derivatives

通常のPixel Shaderで`Texture.Sample()`が使えるのは、2×2 quadから`ddx`/`ddy`を暗黙計算できるためである。VBufferのMaterial評価をComputeへ移す場合、自動derivativeは使えない。

したがって、

```hlsl
Tex.Sample()
```

ではなく、解析的にderivativeを計算して

```hlsl
Tex.SampleGrad(samplerState, uv, dUVdx, dUVdy)
```

を使う。

### 実装方針

1. screen-space barycentric coordinateの偏微分を計算。
2. 3頂点attributeから各interpolatorのderivativeを求める。
3. `Derived_float2`のような「値 + dx + dy」を持つ型を用意。
4. multiply/divide/cos等、texture sampleへ至る演算にchain rule対応版を用意。
5. Material Graphのcode generator側でDerived型を伝播する。

Material Graphを使う場合、型変換とderivative-aware node生成のメンテナンス負担が大きい。

講演者は代替として、

```text
USD -> MaterialX -> MDL -> HLSL
```

というパイプラインも紹介している。MDLはderivative計算とHLSL backendを持つ点が実用上の利点になる。

## 7. Software VRSのサンプルパターン

候補:

- 1×: 全pixel
- 2×: checkerboard / diagonal
- 4×: half-resolution grid
- 25% stochastic / detail-biased sampling

1×、2×、4×の固定パターンは比較的安定する。一方、完全可変のstochastic rateでは、TAA color clampに使うneighbor集合がフレームごとに変化して、急激な照明変化でghostingが起きやすい。

## 8. Edge Detection と Reconstruction

境界判定には以下を使用する。

- `Instance ID`
- Depth
- Geometry Normal

Vertical / Horizontal edgeをbitmask化する。

任意pixelを復元する際は周囲を4 regionに分け、各領域から「境界を跨がない最良sample」を1つずつ探す。

Flood Fillは高価なので、探索pathを固定し、条件判定をboolean expressionとして評価する。さらにboolを`uint` bitmaskへpackingし、一度に多数pixelを処理する。

- search radius: 約4 pixel
- 4方向のoffsetは各4 bit程度で表現可能
- 4方向を1つのU32へpack
- GeForce RTX 3070 / 1080pでedge detect + searchが約100 µs級（講演時点、未最適化）

有効neighborが見つからなかったpixelはinvalidとして扱い、TAA側でも「現在フレームの無効sampleを履歴clampに使わない」処理が必要。

## 9. 性能: Synthetic Test

### Large triangles

| Path | Material | Lighting | Other | Total |
|---|---:|---:|---:|---:|
| Forward | 1.60 ms | - | 0.59 ms | 2.19 ms |
| Deferred | 1.07 ms | 0.75 ms | 0.59 ms | 2.41 ms |
| VBuffer | 1.12 ms | 0.79 ms | 1.04 ms | 2.95 ms |

大きなtriangleではVBuffer overheadが純増しやすい。

### Tiny triangles（約1 pixel）

| Path | Material | Lighting | Other | Total |
|---|---:|---:|---:|---:|
| Forward | 8.96 | - | 1.59 | 10.55 ms |
| Deferred | 4.65 | 0.77 | 1.59 | 7.01 ms |
| VBuffer | 1.70 | 0.84 | 2.18 | 4.72 ms |

Tiny / Bigの比率:

- Forward material: 5.60×
- Deferred material: 4.35×
- VBuffer material: 1.52×

VBufferでもvertex fetchのbandwidth/cache missで多少増えるが、quad overdrawの爆発を避けられる。

### Tiny triangles + 2×2 VRS

| Path | Total |
|---|---:|
| Forward | 10.55 ms |
| Deferred | 7.43 ms |
| VBuffer | 3.72 ms |

VBufferのMaterialはnon-VRS比0.42×、Lightingは0.32×まで低下した。

![March of the Monkeys performance test（slide/page 145）](./images/visibility_vrs__145_ja.svg)

*図: March of the Monkeys performance test（slide/page 145） — **原資料の技術内容を基に日本語で再構成***

## 10. March of the Monkeys 実シーン性能

条件:

- NVIDIA RTX 3070
- 1080p / DX12
- meshoptimizer LOD
- dense geometry
- trivial material
- Sun 4 cascades + Spot light
- Depth Prepassは全方式で共通として比較外

| Path | Combined Material + Lighting系 |
|---|---:|
| Forward | 2.47 ms |
| Deferred | 1.94 ms |
| VBuffer 1× | 1.67 ms |
| VBuffer 2× | 1.44 ms |
| VBuffer 4× | 1.35 ms |
| VBuffer 4× Variable | 1.47 ms |

4×ではMaterial/Lighting自体はよく縮む一方、Reconstruction等の固定費が支配的になっていく。

| Rate | Material | Lighting | Other |
|---|---:|---:|---:|
| 1× | 0.45 | 約0.70 | 0.38 ms |
| 2× | 0.29 | 0.36 | 0.79 ms |
| 4× | 0.20 | 0.20 | 0.95 ms |
| Variable | 0.21 | 0.21 | 1.05 ms |

## 11. VBufferが向く条件

### VBufferが有利になりやすい

- High Triangle Density
- Complex Material Graph
- Powerful GPU
- Material/Lighting costが高い
- software VRSを積極利用したい

### Forward/GBufferが有利になりやすい

- Low Triangle Density
- Simple Material
- Low-end GPU
- VBuffer management/reconstructionの固定費が相対的に大きい

講演の結論は「VBufferは最終的には有力だが、移行点はmin-spec実測で決めるべき」。またVBufferへ移行してもlegacy Forward/Deferredを長期間維持する現実的コストを考慮する必要がある。

## 12. Sparse OITへの応用

VBuffer + sparse reconstructionをOrder Independent Transparencyへ応用するプロトタイプも紹介された。

従来のPer-Pixel Linked List型OITはlayer数がunboundedで、memory/performanceもunboundedになる。

提案方式では:

1. 各pixelへ透明sampleのhash/countをラスタライズ。
2. 全sampleを保持せず、固定budget内で一部pixelだけfull layersを保存。
3. sample数やmesh構成を表すhashが同じneighborだけから補間。
4. 選択pixelのVisibility ID/Depth/Source XYをglobal bufferへbump allocate。
5. Material単位にsortして`ExecuteIndirect`。
6. Material / Lighting評価。
7. hashを使ったedge detection。
8. opaque VBufferと同様の4-region reconstruction。
9. TAA。

hashの一例は、下位8 bitにsample count、中位16 bitにmesh由来hash、上位8 bitをoverflow対策に使用する。

### OIT性能例

固定sample budgetをscreenの約0.25×相当に設定した例:

- Forward transparency: 1.91 ms
- Sparse OIT: 2.00 ms

OIT 2.00 ms内訳:

| Pass | Time |
|---|---:|
| Count | 0.22 ms |
| Choose Pixels | 0.23 ms |
| Prefix Sum | 0.08 ms |
| Write Vis | 0.25 ms |
| Evaluate Material | 0.24 ms |
| Evaluate Lighting | 0.30 ms |
| Sort | 0.12 ms |
| Merge | 0.15 ms |
| Find Neighbors | 0.13 ms |
| Blend Neighbors | 0.15 ms |
| Other | 0.14 ms |

長所:

- memory upper boundを保証
- material/lighting complexityに対してscalable
- depth layersを保持するため将来的にRefractionやTransparent DOFへ発展可能

短所:

- pass数が多く固定費が大きい
- detailed transparent geometryで補間品質が難しい

## 13. 主要な学び

- Tiny triangleではPixel ShaderのHelper Laneが非常に高価。
- Hardware VRSだけではtiny triangleのquad overdrawは消えない。
- VBufferはMaterial/Lightingをラスタライズから分離でき、Software VRSと相性が良い。
- ただしPrimitive ID、Mesh Pool、analytic derivatives、Material Graph生成、Reconstructionなど、実装複雑性は大きい。
- Sampling rateを下げるほどMaterial/Lightingは縮むが、Reconstruction等の固定費が支配的になる。
- 「VBufferにすべきか」ではなく、「どのmin-spec世代からVBufferの総コストが勝つか」をプロファイルで決めるべき。

## 参考資料

原資料で参照されている主な文献:

- Burns and Hunt, *The Visibility Buffer: A Cache-Friendly Approach to Deferred Shading*, JCGT 2013
- Schied and Dachsbacher, *Deferred Attribute Interpolation for Memory-Efficient Deferred Shading*, HPG 2015
- Karis, Stubbe, Wihlidal, *Nanite, A Deep Dive*, SIGGRAPH 2021
- McLaren, *Adventures with Deferred Texturing in Horizon Forbidden West*, 2022
- Drobot, *Software-based Variable Rate Shading in Call of Duty: Modern Warfare*, SIGGRAPH 2020
- Aaltonen, *HypeHype Mobile Rendering Architecture*, SIGGRAPH 2023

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
