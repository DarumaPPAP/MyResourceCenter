<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
tags: NeuralShading, Slang, SlangPy, CooperativeVector, MLP, NeuralTexture, NeuralGI
level: foundation / implementation
engine: GPU Shader / Slang / SlangPy / Cooperative Vector
source_format: PDF
source_scope: full
coverage_status: complete
knowledge_pipeline: progressive-rebuild-v2
language: ja
-->

# グラフィックスエンジニアのためのニューラルシェーディング入門

## この資料で分かること

- Neural ShaderをAI Featureではなく**学習可能なFunction ApproximatorをShader Pipelineへ置く技術**として理解する基礎。
- MLP inferenceをMatrix×Vector + Bias + ActivationとしてShader計算へ対応付ける方法。
- Latent Texture + Small Networkで高周波DataをParameter/Texture間へ分担する考え方。
- Forward → Loss → Gradient → Parameter updateというTraining Loop。
- Slang / SlangPyのAutomatic DifferentiationでTraining codeとShader implementationを近づける方法。
- Cooperative VectorでMatrix-VectorをAI向けHardwareへ寄せる方向性と制約。

## Neural Shading — Rendering Algorithmを学習対象にする

Neural ShaderはGraphics/Compute Pipeline内でNeural Networkを実行し、CompressionやExpensive Function approximationへ使う。Frame timeが固定の中でData量/Algorithm complexityが増えるため、AI Acceleratorを新しいCompute resourceとして利用する。

![Neural shading overview](./images/neural_shading__overview_ja.svg)

*原資料の技術内容を基に日本語で再構成。*

Sourceが紹介するUse caseはNeural Texture Compression、Neural Material、Neural Baked GI等。重要なのは「AIを使う」ことではなく、**何をParameterとして学習しRuntimeで何をDecodeするか**を設計すること。

## MLPをShader演算へ分解する

1 Neuronは概ね:

`z = W·a + b` → `a = Activation(z)`

Layer全体では`A_next = φ(W*A + B)`。Inferenceの中心がMatrix-Vector演算になるためGPU/AI Matrix Hardwareと相性がよい。

Networkを大きくすれば近似力は増えるがRuntime costも増える。Layer/Width/Latent sizeはQuality parameterであると同時にPerformance budget。

## Latent Texture — DataとFunctionの境界を学習させる

UV→Network→RGBだけで高周波画像を持つとNetworkが大きくなる。そこで局所情報をLatent Textureへ置き、Small Networkが復元規則を学ぶ。

Latent channelはRoughness等の人間定義Semanticを持たず、TrainingがLossを下げるために内部表現を決める。**Texture contentとDecoder functionを同時Optimizeする**のが通常Texture圧縮との違い。

## Training Loop

![Training flow](./images/neural_shading__training_ja.svg)

*原資料の技術内容を基に日本語で再構成。*

ForwardでPrediction、Referenceとの差からLoss、Automatic DifferentiationでGradient、OptimizerでWeight/Latentを更新する。Graphics Engineerにとっては「Shader parameterを手で調整する」のではなく、Lossから自動的にParameter updateを得るPipeline。

## Slang / SlangPy — ShaderとTrainingの距離を縮める

SlangのDifferentiable Programming / SlangPyを使い、GPU向けFunctionをTraining側でも再利用する。Reference implementationとShipping shaderが別Language/別Code pathへ分裂すると、TrainingとRuntimeの挙動差がDebug costになる。

## Cooperative Vector — AI HardwareへMatrix演算を載せる

![Slang / Cooperative Vector](./images/neural_shading__slang_coopvec_ja.svg)

*原資料の技術内容を基に日本語で再構成。*

Cooperative VectorはShader内Matrix-Vector演算をVendorのAI/Matrix accelerationへMappingする方向性。Neural ShaderのMain computeへHardware specializationを効かせられる一方、Data type/Layout、Supported operation、Automatic DifferentiationとのCompatibility等が設計境界になる。

## Productionで見るべきTrade-off

- Neural Texture等はMemoryを削れてもDecode costが増える。
- Network/Latentが大きいほどQualityは上がるがBandwidth/ALU/Matrix costが増える。
- Training qualityとRuntime implementationが一致する必要がある。
- 引用研究のCompression率/μs値は別条件同士で、単純な横比較に使わない。

## 情報境界

- 原本PDFは103 physical pages（資料内Slide numberingは約95）をRaw取得し、Text Layerと全ページRenderで再確認した。
- Sourceが引用する研究数値は引用元固有条件として保持し、Technique一般性能へ変換していない。
- 既存3図はOverview / Training / Slang-Cooperative VectorというCritical Clusterとして継続採用した。
