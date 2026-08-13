# Visibility Buffer RenderingによるVariable Rate Shading

<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
source_format: PPTX
source_scope: full (slides 1-185, speaker notes included)
coverage_status: complete
language: ja
-->

## この資料で分かること

- Pixel Shaderの`2×2 quad`とHelper Laneが、約10-pixel Triangleでも平均約2×、1-pixel Triangleでは4×のShading costを生む理由。
- 2×2 Hardware VRSがLarge Triangleでは効く一方、Tiny TriangleではTriangleごとのquad生成を消せず、Software VRSが必要になる境界。
- Visibility BufferでTriangle visibility、Material evaluation、Lightingを分け、Geometry rateとShading rateを切り離すPipeline。
- Primitive IDの候補を比較し、全Platform向け初期経路としてLeading / Provoking Vertexを選んだDecision Trail。
- Triangle IDからAttributeを復元するMesh Pool、解析的Derivative、edge-aware reconstructionを実装するContract。
- GeForce RTX 3070・1080p・DX12の特定Testで得たPerformanceと、VBufferへ移行するTransition pointの考え方。
- 同じSparse sampling / reconstructionを、MemoryとCostがboundedなOrder Independent Transparencyへ展開するPrototype。

## 1. Pixelではなく知覚上のGradientを守る

この講演のVRSは「画面を粗く塗る」話から始まらない。出発点は、知覚上の優先度をGradientの強さで捉えることにある（slides 5–11）。

Geometry borderでは、一方のPixelがSunから直接照明され、もう一方はIndirect lightだけを受けることがあり、強いLuminance edgeになる。この境界は最優先で残す。一方、同一Surface内のTexture detailも必要だが、隣接Pixelの差が小さい領域ほどSampling rateを下げられる。

![Geometry borderとInterior detailの原資料比較](./images/visibility_vrs__perceptual_gradient_original.png)

*原資料slide 9に埋め込まれたOriginal Figureを無加工で保持。緑は最優先のGeometry border、黄は二次優先のTexture detail、赤は講演例でimperceptibleとされた差を示す。*

したがって目標は、次の3段階になる。

1. GeometryはNative resolutionで正確なVisibilityを得る。
2. 境界を横切らない範囲でMaterial / Lighting sampleを減らす。
3. `Instance ID`、Depth、Geometry Normalを使うedge-aware reconstructionで欠けたPixelを戻す。

ここで「Edgeを守る」は単なる画質標語ではない。後段のSampling pattern、Edge mask、Neighbor search、TAAのすべてを拘束する要件である。

## 2. Quad UtilizationがVRSの限界を決める

Pixel Shaderは1 Pixelずつ独立に実行されるように見えても、Hardware内部では常に4 lanesの`2×2 quad`で走る。Triangleに覆われないlaneもDerivative計算のためHelper LaneとしてShaderを実行し、結果だけが捨てられる（slides 16–20）。

講演では、このCostを covered pixel当たりのPS invocationとして概算している。

| Triangle size | Regular rasterization | 2×2 Hardware VRS | Software VRSの目標 |
|---|---:|---:|---:|
| Large | 約1× | 約0.25× | 0.25× |
| 約10 pixels | 平均約2× | 約1× | 0.25× |
| 1 pixel | 4× | 4× | 0.25× |

![Triangle size別のQuad cost比較](./images/visibility_vrs__quad_cost_ja.svg)

*原資料slides 16–37の概算値を基に日本語で再構成。Software VRSの0.25×は実測値ではなく設計目標。*

Hardware VRSはShading blockを大きくするが、Triangleがblock内の1 Pixelに触れればそのTriangle用quadは必要になる。Large Triangleでは4 Pixelを1 sampleへまとめる効果が出る一方、1-pixel TriangleではVRSの有無にかかわらず1 Triangleが最低1 quadを起動する。したがってTiny Triangleの問題を解くには、Material/LightingをTriangle rasterizationから外す必要がある。

## 3. Visibility BufferでGeometry rateとShading rateを分離する

Forward / Deferred / Visibility Bufferの違いは、Material evaluationをいつTriangle rasterizationから切り離すかにある（slides 39–48）。

| 方式 | Geometry時の処理 | 後段 | 1-pixel Triangleで増幅される範囲 |
|---|---|---|---|
| Forward | Material + Lighting | なし | Pass全体 |
| Deferred | MaterialをGBufferへ書く | Lighting | GBuffer write |
| Visibility Buffer | Triangle IDだけを書く | Interpolator復元 → Material/GBuffer → Lighting | ID pass以外はscreen sampleで実行可能 |

![Visibility BufferのRender Process](./images/visibility_vrs__pipeline_ja.svg)

*原資料slides 39–53の技術内容を基に日本語で再構成。*

Visibility Bufferの最初のPassはTriangle IDを出力するだけである。Material passはそのIDから3 verticesを読み、Interpolatorを復元し、Materialを評価してGBufferを書く。LightingはDeferredと同様にGBufferを読む。Software VRSでは、Material / Lightingを選択したscreen-space sampleだけで実行し、最後に欠損Pixelを再構成できる。

ただし、この分離でHardwareが暗黙に行っていた仕事がRenderer側へ移る。

- **Primitive ID**: Triangle IDをPlatform間で大きなPerformance cliffなく書く。
- **Mesh Pool**: IDから3 verticesとAttributesを引く。
- **Derivatives**: `Sample()`が使っていたquad derivativeを解析的に作る。
- **Reconstruction**: Sparse sampleを選び、Edgeを越えずに戻す。

Visibility Bufferが「GBufferへ1 Pass足しただけ」に見えて、実際は大幅に複雑になる理由はここにある（slides 49–53）。

## 4. Primitive IDは「全Platformで崖がない」経路から選ぶ

### 要件と候補

Primitive ID経路の要件は、最速Hardwareだけに合わせることではない。初期実装では「全Platformで使える一つの解」「大きなPerformance cliffがないこと」を優先し、後からPlatform固有最適化を追加する（slides 55–67）。

| 候補 | 利点 | 採用を妨げる条件 | 初期設計での位置づけ |
|---|---|---|---|
| `SV_PrimitiveID` / `gl_PrimitiveID` | 実装がほぼ1行 | 未対応Platformと一部HardwareのPenalty | Viableだが統一最良ではない |
| NonIndexed | 単純、広い互換性 | Triangle当たり3 unique VS invocations、Vertex reuseを失う | Viable fallback |
| Leading / Provoking Vertex | Vertex reuseを残し、約1 VS invocation/triangle | Offline reorderが必要 | **統一経路に採用** |
| Mesh Shader | Peak vertex performance、Memory効率 | Min spec全体では未対応 | 対応Hardwareの最適化 |
| Software Rasterizer | 一部Hardwareで最速 | 64-bit atomics、Large Triangle fallback、Mobile battery | Platform最適化候補 |
| Geometry Shader | Primitiveを生成できる | Vendor間Performanceが非常に不安定 | 統一経路から除外 |

### 引用測定の読み方

資料が引用するSebastian Aaltonenの3環境測定を各Baseline比へ丸めると次の通り（slides 68–72）。GPU modelが全て明記されるわけではなく、NVIDIAのBaseline値はTweetに欠けるため、絶対性能ではなく候補内の一貫性を見るEvidenceである。

| 方式 | NVIDIA | AMD RDNA1 | Intel Gen12 iGPU |
|---|---:|---:|---:|
| Leading Vertex | 1× | 1× | 1× |
| `SV_PrimitiveID` | 1.5× | 1.8× | 1× |
| NonIndexed | 2.0× | 2.6× | 1.6× |

Leading Vertexは3環境すべてでBaseline近辺に留まり、統一経路として最も予測しやすかった。ここでの採用理由は「常に最速」という一般化ではなく、講演が求めたPlatform横断のCost安定性にある。

## 5. Leading VertexをClusterへ組み込む

`flat` / `nointerpolate`ではTriangle全体が1 Vertexの値を使う。このVertexがProvoking Vertexであり、多くのAPIでは先頭、OpenGLでは末尾が使われる（slide 77）。Vertex Shaderは`SV_VertexID`をPrimitive IDとして出し、`g_reorderList[vertexId]`で実Vertexへindirectする。

一意なProvoking VertexをTriangleへ割り当てるAlgorithmは2段階である（slides 73–92）。

![Leading Vertex割当Algorithm](./images/visibility_vrs__leading_vertex_ja.svg)

*原資料slides 73–97の技術内容を基に日本語で再構成。*

1. 各Vertexに接するTriangle数、すなわちValenceを数える。
2. 各Triangleで、まだ使われていない最小ValenceのVertexを選ぶ。Border側や他Triangleが使いにくいVertexから確保するGreedy passである。
3. 3 verticesがすべて使用済みのTriangleだけ、近傍をDFSしてfree vertexへのPathを探す。
4. Path上のProvoking Vertexを順に回転し、対象Triangleへ1 Vertexを空ける。
5. 割り当て不能TriangleはClusterから外し、MeshOptimizerの次Cluster生成へ戻す。

講演実装は**64 triangles / 64 vertices**のClusterを使う。これは一般的な必須値ではなく、Sourceの実装条件である。64 source vertex indicesと、Triangle当たり先頭を除く2個の6-bit local indexを持つPacked representationでは、32-bit source indicesで**5.5 bytes/triangle**、16-bitで**3.5 bytes/triangle**となる（slides 93–97）。Diskにはこの圧縮表現だけを置き、Load時にMesh Shader、Leading Vertex、通常Index listへ展開する。

## 6. Mesh PoolとVertex Animation

Triangle IDから3 verticesを取得するには、個別Meshごとの小Bufferではなく、全Geometryを大きなManaged Mesh Poolへ置く必要がある（slides 99–100）。これはVisibility Buffer専用の負債だけではなく、Buffer switch API callを減らす利点もある。

問題はVertex animationである。各Shading sampleが3 verticesを読み、Model matrixを掛けるCostは比較的小さいが、Windなど複雑なAnimationまで再実行すると急増する。講演の解はCompute pre-passでAnimated positionを保存すること。ただしこれは明確なTrade-offであり、Animationを再計算するPerformance costか、Positionを保持するMemory costのどちらかを払う。

## 7. Derivativeを解析的に運ぶ

Texture `Sample()`は2×2 quadの4 lanesからUVの偏微分を暗黙に求める。Visibility Bufferの後段Material passでは、元TriangleのNeighbor laneが揃う保証がないため、`Sample()`ではなく`SampleGrad()`へ明示的な`dx/dy`を渡す（slides 104–109）。

実装Contractは次のようになる。

```hlsl
struct Derived_float2 {
    float2 val;
    float2 dx;
    float2 dy;
};

Derived_float2 DerivedMul(Derived_float2 lhs, Derived_float2 rhs) {
    Derived_float2 ret;
    ret.val = lhs.val * rhs.val;
    ret.dx  = lhs.val * rhs.dx + rhs.val * lhs.dx;
    ret.dy  = lhs.val * rhs.dy + rhs.val * lhs.dy;
    return ret;
}

Derived_float2 uv = DerivedMul(baseUV, scale);
float4 color = tex.SampleGrad(sampler, uv.val, uv.dx, uv.dy);
```

最初にScreen spaceでBarycentric coordinateの`ddx/ddy`を求め、3 Vertex attributesへ適用する。その後、Texture sampleへ到達する全Expressionでchain ruleを維持する。Material Graphを使う場合はGeneratorがDerived / non-Derived型変換と各NodeのDerivative版を管理しなければならない。

資料のPipeline選択例は`USD → MaterialX → MDL → HLSL`である（slides 110–112）。MDL / OSLはいずれもSurface descriptionとDerivativeを扱えるが、講演者はHLSL backendを持つMDLをtie-breakerとして選んだ。これはVBuffer一般の必須Toolchainではなく、Source内の採用例である。

## 8. Software VRSのSamplingとReconstruction

### Sample patternとEdge mask

資料は`2× diagonal`、`4× grid`、`25% noise-based`、`1× reference`を比較する（slides 114–117）。完全可変Samplingだけが答えではない。Patternが疎になるほど、どのEdgeを横切ってはいけないかを正確に知る必要がある。

Edge detectorは`Instance ID`、Depth、Geometry NormalからHorizontal / Vertical bitmaskを作る（slide 118）。

![Instance・Depth・Geometry Normalによる原資料Edge検出](./images/visibility_vrs__edge_reconstruction_original.png)

*原資料slide 118に埋め込まれた緑色のEdge mask可視化を無加工で保持。実Scene上の検出結果自体がEvidenceであり、SVGへ置換していない。*

### 4 region search

任意Pixelの周囲を4 regionに分け、各regionから距離優先で1 sampleを選ぶ。General flood fillは高価なので、資料は固定search pathを使い、候補が次をすべて満たすかをBoolean expressionで判定する（slides 119–131）。

- Path途中に別のValid sampleがない。
- Horizontal edgeを横切らない。
- Vertical edgeを横切らない。

Radius 4 pixelsならBooleanをbitmaskへ詰め、左右4-bit paddingを含む24 pixelsをまとめて検索できる。各方向のOffset`[-4, 4]`は4 bits、4方向は1個の`u32`へpackする。Edge detection + searchは**GeForce RTX 3070 / 1080pで約100 microseconds**だが、講演者は未最適化TODOと明記している。

### Invalid pixelとTAA failure

4 regionから有効Neighborを得られないPixelはinvalidにする。TAAはCurrent frameのinvalid sampleを履歴Clampingへ使わないよう変更が必要である（slides 132–136）。

Fully variable rateには別のFailureがある。Lightingが急変すると、Color clampに使うCurrent-frame neighborがFrameごとに変わり、Clampが不安定になってGhostingが出る。講演では固定の1× / 2× / 4× patternは安定する一方、完全可変方式は継続的TuningまたはHistory sample selectionが必要とする（slide 137）。

## 9. Performanceは条件付きで読む

### 2021 Synthetic test: Triangle densityへの感度

Large triangleと約1-pixel Triangleを使ったSynthetic testの比較（slides 139–144）。この範囲のslidesはGPU / resolutionを記していないため、同一Test内の相対比較としてだけ読む。

| 方式 | Large total | Tiny total | Tiny / BigのMaterial（またはcombined）比 |
|---|---:|---:|---:|
| Forward | 2.19 ms | 10.55 ms | 5.60× |
| Deferred | 2.41 ms | 7.01 ms | 4.35× |
| VBuffer | 2.95 ms | 4.72 ms | 1.52× |

Large Triangleでは追加Passを持つVBufferが遅い。Tiny TriangleではForwardのMaterial+Lighting、DeferredのMaterialがQuad overdrawで増え、VBufferはVertex bandwidth / cache miss分だけ比較的小さく増える。

Tiny Triangleで2×2 VRSを使ったTotalはForward **10.55 ms**、Deferred **7.43 ms**、VBuffer **3.72 ms**。Non-VRS比でForwardは1.00×、Deferred Materialは1.09×と改善せず、VBuffer Materialは0.42×、Lightingは0.32×へ下がる。ただし理想の0.25×には届かず、VRS管理の`Other` costが約1.14 ms増える。

### March of the Monkeys: 明示条件付き比較

次の結果は**NVIDIA GeForce RTX 3070、1080p、DirectX 12、March of the Monkeys、Dense geometry with LODs、trivial material**の条件である（slides 145–153）。Depth prepassはDBuffer decal用Normalのため常時有効。Sunは4 cascades、加えてSpot lightを使う。方式間で概ね共通のDepth prepass / VisibilityとShadow passは比較値から外している。

![March of the Monkeysの方式別GPU time](./images/visibility_vrs__performance_ja.svg)

*原資料slides 145–153の特定Test結果を基に日本語で再構成。*

| 方式 | Material + Lighting + 方式固有Overhead |
|---|---:|
| Forward | 2.47 ms |
| Deferred | 1.94 ms |
| VBuffer 1× | 1.67 ms |
| VBuffer 2× | 1.44 ms |
| VBuffer 4× | 1.35 ms |
| VBuffer 4× variable | 1.47 ms |

重要なのは、1× VBufferがこのTestではDeferredより速いことと、Sample rateを下げるほどMaterial / Lightingは下がるが、Reconstruction等のFixed costが支配し始めること。Variable 4×はPixel選択・Sortingの追加作業により、固定4×より遅い。

## 10. 採用境界は「いつ切り替えるか」

講演の結論はVBufferが無条件に優れるというものではない（slides 154–158）。

| VBufferが有利になりやすい | Forward / GBufferが有利になりやすい |
|---|---|
| High triangle density | Low triangle density |
| Complex material graph | Simple material |
| Powerful GPUでFixed overheadが相対的に小さい | Weak GPUでFixed overheadが支配的 |
| Software VRS / Sparse shadingを活用する | 追加Passを回収できない |

したがって採用判断は`if`ではなく`when`、すなわちTransition pointをMin specで測ることになる。新経路を導入してもLegacy Forward / GBufferを長期間維持する可能性が高い。講演者自身もVBuffer支持にBiasがあると明言し、実機で数値を取って判断するよう求めている。

## 11. Sparse OITへの展開

### Unbounded problemをHard budgetへ変える

正確なOrder Independent Transparencyで全LayerをPer-pixel linked listへ置くと、Bad camera angleでSample数、Memory、Performanceがすべてunboundedになる（slides 159–164）。提案はLayer数へHard limitを置くのではなく、Budget内でFull layerを保存できるPixelを選び、残りを類似Neighborから再構成すること。これでMemoryとCostをboundedにする代わりにApproximation qualityを払う。

![Bounded Sparse OIT Process](./images/visibility_vrs__sparse_oit_ja.svg)

*原資料slides 159–178のPrototypeを基に日本語で再構成。*

### Hashで異なるLayer構成を混ぜない

隣接Pixelが2 layersと6 layersなら、単純な補間では異なるVisibility構成を混ぜてしまう。各Meshに16-bit IDを付け、触れたSampleごとに`1 + (meshId << 8)`を加算して、同じHashを持つPixelだけをNeighbor候補にする（slides 165–169）。資料の32-bit layoutは次の通り。

| Bits | 内容 |
|---:|---|
| lower 8 | Layer count |
| middle 16 | Mesh-composition hash |
| upper 8 | Overflow protection |

このPrototypeでは有効Layer上限を255としているが、資料自身がProper checkingをTODOとしている。

### Pass sequence

1. Opaque depthを考慮してCount + HashをRasterizeする。
2. Hard cutoff内で保持できるSparse pixelsを選ぶ。
3. Selected pixelのVisibility ID、Depth、Source XYをGiant bufferへBump allocateする。
4. SampleをMaterial別にSortし、`ExecuteIndirect`でMaterial / GBufferを評価する。
5. Lightingを評価する。
6. Depth/Normal/Instanceの代わりにHashでEdgeを判定し、同Hash NeighborからReconstructする。
7. TAAを適用する。

固定OIT sample数をCamera screen resolutionの**0.25×**とした講演TestではForward **1.91 ms**、Sparse OIT **2.00 ms**（slides 174–176）。OIT側はCount / Write VisibilityのRasterization passesが0.49 ms、Material + Lightingが0.54 msで、残る多数の小Passが合計して大きなFixed overheadになる。資料はこれをProduction完成品ではなくPrototypeと位置づける。

一方、Depth layersを保持するSparse representationはMultiple refractionやTransparencyを含むDOFへの足場になり得る。Use caseはOffline/VFX向けOpenPBR assetをRealtime USD viewerで合理的近似として「just work」させることであり、Offline rendererとの完全一致を主張してはいない（slides 177–178）。

## Decision Trail

| 問題 | Requirements / Attempts | 採用 | Result / Constraint |
|---|---|---|---|
| Tiny TriangleでHelper Laneが増える | Hardware 2×2 VRSを検討 | Triangle IDとShadingを分離したSoftware VRS | Tiny TriangleでもMaterial/Lightingを低rate化。追加Passが必要 |
| Primitive IDのPlatform cliff | `SV_PrimitiveID`、NonIndexed、Mesh Shader、Software Rasterizer、Geometry Shaderを比較 | Leading / Provoking Vertex | 広い互換性と一貫Cost。Offline reorderが必要 |
| Provoking Vertexを全Triangleへ割り当てる | GreedyだけではTopologyにより失敗 | Lowest-valence greedy + DFS rotation | 大半を高速に解決。失敗Triangleは次Clusterへ戻す |
| Triangle IDからAttributesを復元 | 個別Bufferではlookupしにくい | Managed Mesh Pool | Buffer管理を統一。Vertex animationはMemory/Compute trade-off |
| Implicit derivativeを失う | 通常`Sample()`は使えない | Analytic barycentric derivative + `SampleGrad()` | Material graph / generator保守Costが増える |
| Sparse sampleをEdge越しに混ぜる | Flood fillは高価 | Fixed-path bitmask search | 約100 μs（RTX 3070, 1080p）の例。Invalid pixel/TAA対応が必要 |
| Fully variable patternのTAA ghosting | Color clamp近傍が毎Frame変化 | 固定1×/2×/4×、またはHistory sample selection | 完全可変方式は継続Tuningが必要 |
| OIT layerがunbounded | 全Pixelの全Layer保持を避ける | Hard budget + Hash-compatible sparse reconstruction | Resourceはbounded。多PassのFixed overheadと近似誤差が残る |

## 実装時の確認点

- Triangle size別にPS invocation、Material、Lighting、Reconstruction、Otherを分けてProfileする。
- Primitive ID経路をTarget platformごとに計測し、Leading Vertexを盲目的に固定しない。
- Packed clusterの64 triangles / 64 verticesを別Cluster sizeへ変える場合、Provoking Vertex割当とbit packingを再設計する。
- Vertex animationのPrecompute bufferをMemory budgetに含める。
- `SampleGrad()`へ至る全ExpressionでDerivativeを維持し、途中の通常型Conversionを検査する。
- Edge mask、Invalid pixel、急なLighting changeを含むTAA testを用意する。
- Performance表にはGPU、Resolution、API、Scene、Material complexity、含めたPass / 除外したPassを常に添える。
- Sparse OITはLayer overflow、Hash collision、Detailed geometry、Worst camera angleをPrototypeからProductionへ移す際のGateにする。

## 情報境界

- Primary SourceはSIGGRAPH 2024 Advances in Real-Time Rendering in Gamesで公開されたJohn HableのPPTX全185 slidesと全185 speaker notes。公式配布FileのSHA-256は`BD52A459996C35155FB66ACB2700D1D391A7FA5CB017813E6375266F334C7D59`、サイズは36,419,431 bytes。
- RepositoryのGoogle Drive record（file ID `1ERe4e4zE-U79lv8QPPV1VxbJXxDJOi37`）は同じFile名・PPTX MIME・同じbyte sizeを返したが、ConnectorからLocal checksumを得られなかった。そのためCryptographic hashと全slide抽出には公式Course配布URLを使用した。DriveへのWriteは行っていない。
- Slides 68–72のPrimitive ID数値は講演が引用する外部Tweetの値であり、本NoteはTweetを独立再実験していない。資料内で条件が欠ける箇所は欠けたまま明記した。
- Slides 139–144のSynthetic timingはGPU / resolutionが当該slidesにないため、同Test内比較だけに使う。Slides 145–153のMarch of the Monkeys値はRTX 3070 / 1080p / DX12等の明記条件に限定する。
- VBufferが「eventually better」という箇所は講演者がPersonal opinion / Biasとして提示する。一般的結論や製品保証へ昇格させていない。
- Sparse OIT、Multiple refraction、Transparent DOFはPrototype / future possibility。Production-ready、正確な全Layer再現、品質保証とは扱わない。
- 2点のOriginal Figureは埋め込み画像自体がEvidenceなのでRasterのまま保持した。5点のSVGだけをSource Factから再構成し、図数はRepresentation Decisionの結果である。
