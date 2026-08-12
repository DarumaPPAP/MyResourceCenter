<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
tags: VisibilityBuffer, VRS, QuadUtilization, HelperLane, GPUOptimization
level: implementation / optimization
engine: General
source_format: PPTX
source_scope: full
coverage_status: complete
knowledge_pipeline: progressive-rebuild-v2
language: ja
-->

# Variable Rate Shading with Visibility Buffer Rendering

## この資料で分かること

- VRSを「Pixel数を減らす機能」ではなく、**人が強く知覚するEdgeを守りながらShading sampleを減らす**問題として捉える考え方。
- Pixel Shaderが2×2 Quadで動くため、Tiny TriangleほどHelper Lane Costが支配的になる理由。
- Hardware 2×2 VRSがLarge Triangleには効く一方、1-pixel Triangleでは4× costが残る理由。
- Visibility BufferでGeometry rateとShading rateを分離し、Software側で約0.25× sample rateをTriangle sizeに依存せず狙うArchitecture。
- Stochastic sampling / ReconstructionでDetailとPerformanceを交換しつつGeometry Borderを優先する方針。

## Perceptual Goal — PixelではなくGradientを守る

講演のKey Ideaは「人はPixelそのものではなくGradient / Edgeを強く知覚する」。Geometry Borderの強いLuminance edgeは最優先、Texture Detailは次点、差が知覚できない領域はSample rateを下げやすい。

したがってGoalはUniformなUpscaleではなく、**強いGeometry Edgeを壊さずInterior shadingだけを間引く**こと。

## Quad Utilization — Tiny TriangleはPixel数以上に高い

Pixel Shaderは必ず2×2 Quadで実行され、Triangleが覆わないLaneもHelper Laneとして同時実行され結果だけ捨てられる。

![Quad utilization](./images/visibility_vrs__031_ja.svg)

*原資料のQuad説明を基に日本語で再構成。*

SourceのSimplified mental model:

| Triangle size | Regular Raster cost目安 |
|---|---:|
| Large | 約1× |
| 約10 pixels | 約2× |
| 1 pixel | 約4× |

Typical game triangleでもHelper Lane costは無視できず、Ultra-dense Geometryだけの問題ではない。

## Hardware VRSの限界

2×2 VRSでは1 Shading resultをより広いPixel blockへ使えるが、TriangleがBlockに1 pixelでも触れればQuadを起動する必要がある。

Sourceの比較:

| Triangle | Regular | HW 2×2 VRS |
|---|---:|---:|
| Large | 1× | 約0.25× |
| 約10 pixels | 約2× | 約1× |
| 1 pixel | 約4× | 約4× |

つまりTiny TriangleではGeometry coverageがShading invocationを縛るため、Hardware VRSだけでは期待する0.25×へ届かない。

## Visibility BufferでGeometry RateとShading Rateを分離する

![Visibility buffer separation](./images/visibility_vrs__045_ja.svg)

*原資料の技術内容を基に日本語で再構成。*

Visibility PassではGeometryをFull rateで正しくRasterし、後段ShadingではVisibility/Attributeを参照して任意のSampling patternを選ぶ。これにより「Triangleが何Pixelか」と「Materialを何回評価するか」を切り離す。

Forward RenderingのようにRaster invocationとMaterial/Lighting evaluationが同じPassだと、この自由度は得られない。

## Software VRS — 目標はTriangle sizeに依存しない0.25×

Software側ではLarge / Medium / Tinyのどれでも2×2相当なら約0.25× shading rateを狙う。ただし単純にSampleを抜くだけではEdgeが壊れるため、Visibility/Geometry情報を使ってSample placementとReconstructionをEdge-awareにする。

- Geometry Borderは高優先度。
- Interior DetailはStochasticにSample。
- Missing sampleをReconstruct。
- Detail lossとPerformanceをTrade-offする。

![Software VRS / reconstruction result](./images/visibility_vrs__145_ja.svg)

*原資料の後半結果を基に日本語で再構成。*

## 情報境界

- Google Drive原本PPTXのSlide text / Speaker Notesを直接再取得して再構成した。
- Quad costはSourceの簡略化された説明値で、全GPU/全Primitive形状へ厳密に固定される式ではない。
- 既存3図はQuad utilization / Visibility separation / Final software-VRS resultという独立Clusterを表すため継続採用した。
