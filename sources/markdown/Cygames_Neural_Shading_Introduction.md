# グラフィックスエンジニアのためのニューラルシェーディング入門

<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
source_format: PDF
source_scope: full_pdf_text_review_95_pages
coverage_status: complete
language: ja
source_id: 1mqFbheaRYRkKpu6hkipHc7hffWyH--La
document_id: DOC-0B6DF850F0FB
-->

## この資料で分かること

- Neural NetworkをGraphics / Compute Pipeline内で「Shader」として実行するNeural Shadingの基本的な位置づけ。
- MLPの推論が、実際には`Matrix × Vector + Bias + Activation`の反復へ分解できること。
- Neural Texture CompressionやNeural Baked GIのように、Data量とRuntime計算を学習可能な表現へ置き換える考え方。
- Forward → Loss → Gradient → Updateで学習し、Backpropagationを通じてWeight / Biasを更新する流れ。
- Slang / SlangPyの自動微分と、Cooperative VectorによるMatrix演算のHardware accelerationがNeural Shader実装をどう支えるか。

## 情報境界

本NoteはCygamesの講演資料95ページをSourceとする。紹介される圧縮率・処理時間・GIの性能値は、複数社の先行事例を講演者が整理したReferenceであり、任意のGame / GPU / Network構造で再現される保証値ではない。またSourceはCooperative Vector / Shader Model 6.10について「予定」「期待」を含む説明をしているため、本Noteでは将来性と確定済みProduction要件を混同しない。

## 1. Neural Shading — Shaderを学習可能なFunction Approximatorへ広げる

![Neural Shading Overview](./images/neural_shading__overview_ja.svg)

Sourceが置く問題は単純で、1 Frameに使える時間は大きく増えない一方、扱うData量とRendering Algorithmの複雑さは増え続けるというものだ。Neural Shadingはここへ、**Training可能な処理を比較的軽量な近似へ置き換える**という選択肢を追加する。

Neural ShaderはGraphics / Compute PipelineでNeural Networkを実行する。従来のShaderが人間の書いた固定Algorithmを評価するのに対し、Network ParameterをTrainingで獲得し、Runtimeではその近似Functionを評価する。

重要なのは「AIを使うこと」自体ではなく、次の3点を同時に扱えることにある。

- 大きなDataをLatent representationへ圧縮する。
- 高価なFunctionをSmall Networkで近似する。
- Matrix演算をAI向けHardwareへ寄せる余地を作る。

## 2. 先行事例 — 何をNetworkへ置き換えるのか

![Neural Shading Applications and Trade-off](./images/neural_shading__applications_tradeoff_ja.svg)

講演ではNeural Texture Compression、Neural Material、Neural Baked GIが先行例として整理される。

Neural Texture Compressionでは、複数のPBR TextureをLatent Textureへ圧縮し、Neural ShaderがRuntimeでPBR値を復元する。Sourceの概算ReferenceではData量を**30〜80%削減**する一方、Texture sample処理時間は**約1.5倍**とされる。したがって「圧縮したら必ず速い」のではなく、Memory / Bandwidth / Decode Computeの置換として考える必要がある。

Sourceはロード時に一度だけ展開する選択肢にも触れる。つまりNetworkは必ずPixelごとに永続実行するものではなく、Assetの保存形式とRuntime形式の境界へ使うこともできる。

## 3. MLP Inference — Shaderで実行する計算の正体

![MLP Inference Pipeline](./images/neural_shading__mlp_inference_pipeline_ja.svg)

MLPのNeuronは、入力`a`にWeight`w`を掛け、Bias`b`を加え、Activationを適用する。

```text
z = W a + b
a_next = Activation(z)
```

Neuronを列としてまとめると、Layer間の処理はMatrix-Vector演算になる。ReLUなら非線形性は`max(0, z)`として加わる。複数Layerを順に評価すればForward Propagationとなり、最終OutputがShaderの復元値や近似結果として使われる。

ここがGraphics Engineerにとって重要で、Neural NetworkはRuntime上では未知の「AI箱」ではなく、**大量の小さなLinear Algebra + Activation**として理解できる。

## 4. Latent Representation — DataとFunctionを分ける

Neural Textureの例では、全PBR値を直接保存する代わりにLatent Textureへ情報を詰め、Small Networkが必要値をDecodeする。保存Dataと復元Logicの境界そのものをTrainingで決めるため、従来の固定Codecとは設計自由度が異なる。

一方で、Latentを小さくすれば自動的に品質が保たれるわけではない。Network容量・Latent容量・Output quality・Decode costのTrade-offを、対象AssetとHardwareに合わせて決める必要があるというのがSourceの立場である。

## 5. Training — 近似対象をLossへ変換する

![Training Loop](./images/neural_shading__training_ja.svg)

Trainingでは、Networkへ入力を与えてForwardし、Targetとの差をLossとして評価する。Lossが「どの誤差を小さくしたいか」を定義し、そのGradientを使ってParameterを更新する。

```text
Input
  ↓
Forward
  ↓
Prediction ── compare ── Target
  ↓
Loss
  ↓
Gradient
  ↓
Weight / Bias Update
```

Renderingで重要なのは、Lossが単なる機械学習用の数字ではなく、**近似したいRendering FunctionのError Definition**になることだ。

## 6. Backpropagation — GradientをShader Parameterへ戻す

BackpropagationではOutput側の誤差から逆向きにGradientを伝播し、各LayerのWeight / Biasへ「どちらへどれだけ動かすか」を求める。SourceはBias Gradient、Weight Gradient、Neuron Gradientを区別し、いずれもMatrix / Vector演算へ落とせることを説明する。

更新は概念的には次の形になる。

```text
step = gradient * learning_rate
weight -= step
```

Networkが大きくなるほど、人手でForwardとBackwardの双方を維持するのは現実的でなくなる。そこでSource後半のSlang自動微分が重要になる。

## 7. Slang / SlangPy — TrainingとShader実装の距離を縮める

SourceではSlang / SlangPyの利点として、Neural NetworkのMatrix計算を直感的に記述できること、Shader Parameter BindingのBoilerplateを減らせること、そして**Gradient算出処理を自動生成できること**を挙げる。

Graphics側のForward実装からAutomatic DifferentiationでBackwardを生成できれば、Training用CodeとRuntime Shader Codeの乖離を減らしやすい。これはNeural Shadingを研究PrototypeだけでなくGraphics Toolchainへ接続する上で大きい。

## 8. Cooperative Vector — Matrix演算をAI向けHardwareへ寄せる

![Slang / Cooperative Vector](./images/neural_shading__slang_coopvec_ja.svg)

Cooperative Vectorは大きなVectorとMatrixの乗算をShaderから扱い、Hardware accelerationを利用するための仕組みとして紹介される。Sourceは「どのShader Stageでも利用可能」と説明し、Neural ShadingのMatrix-heavy workloadをGPUのAI向け演算能力へ近づける技術として位置づける。

ただし講演内のShader Model 6.10表記には「予定」が付く。本Noteでは、この資料時点の方向性を記録するに留め、現在のAPI availabilityやPlatform対応をSource Factとして上書きしない。

## 9. 実装判断として読む

この講演の実装上の要点は、Neural Shadingを「既存Shaderを全部Networkへ置換する技術」と捉えないことにある。

1. まず圧縮・近似したいFunctionまたはDataを決める。
2. Runtime CostだけでなくMemory / Bandwidthも含めて置換価値を測る。
3. MLP inferenceを通常のGPU演算として理解する。
4. Loss / Trainingで近似品質の定義を固定する。
5. SlangのAutodiff等でTraining/Runtime codeの二重管理を減らす。
6. Cooperative Vector等のHardware pathが使える場合にMatrix workloadを載せる。

Sourceが示すのは「Neuralなら必ず高速」という結論ではなく、**Data・Function・Hardwareの分担をTraining可能にする新しいShader設計空間**である。
