# グラフィックスエンジニアのためのニューラルシェーディング入門

<!-- KNOWLEDGE_ENHANCED_V1 -->
<!--
tags: NeuralShading, Slang, SlangPy, CooperativeVector, MLP, NeuralTexture, NeuralGI
level: foundation / implementation
engine: GPU Shader / Slang / SlangPy / Cooperative Vector
source_format: PDF
language: ja (technical identifiers preserved in English)
-->

> **Knowledge Note**: 原資料95ページの「概念 → 先行事例 → MLP推論 → 画像近似 → 学習 → Slang実装 → Cooperative Vector」の順序を保持した詳細版です。数式・API名・Shader identifierは英語表記を維持します。

> **図版方針**: 主要構造は原資料の技術内容を基に日本語SVGとして再構成しています。原本はGoogle Driveを正本として保持します。

- **原資料**: `グラフィックスエンジニアのためのニューラルシェーディング入門.pdf`
- **登壇**: 株式会社Cygames Cyllista Game Engine / 林 秀一
- **ページ数**: 95
- **背景**: SIGGRAPH 2025 Course *An Introduction to Neural Shading* のエッセンスに、Graphics Engineer向けの直感的説明と実装解説を加えた内容

## この資料で分かること

- Neural Shaderを「AI Feature」ではなく、Shader内で動く**学習可能な関数近似器**として理解するための基礎。
- MLPのForward Propagationを`W * a + b`とActivationへ分解し、Shader codeと対応づける方法。
- Latent Textureを使った画像近似で、「Network parameterとLatent valueが何を学習するか」を直感的に理解する方法。
- TrainingでForward → Loss → Gradient → Gradient Descentがどう循環するか。
- Slang / SlangPyのAutomatic Differentiationを使ってShader codeとTraining codeを近づける方法。
- Cooperative VectorでMatrix-Vector演算をAI向けHardwareへ寄せる方向性と、Automatic Differentiationとの制約。

---

# 1. Neural Shadingとは

原資料の定義ではNeural Shaderは:

- Neural NetworkをShaderとして実行する
- Graphics / Compute Pipelineで動作する
- Training可能な処理なら適用可能
- 相対的に軽量な近似を実現できる
- GPUのAI向けAcceleratorを利用できる

もの。

![Overview](./images/neural_shading__overview_ja.svg)

*図: Neural Shading overview — **原資料の技術内容を基に日本語で再構成***

## 1.1 なぜ今Neural Shadingなのか

Renderingでは:

- Data量が増える
- Algorithmが複雑になる
- Hardware性能も伸びるが、要求に対して常に不足気味
- 1 Frameへ使える時間は固定

という構造がある。

Neural Shadingはその中で:

- Dataをより効率的に圧縮する
- 高Cost Algorithmを近似する
- AI acceleratorを使う

という新しい選択肢を追加する。

---

# 2. 先行事例

資料ではNeural Shadingの代表用途を3系統で紹介する。

## 2.1 Neural Texture Compression

複数のPBR Textureを、そのまま全Pixel保存する代わりに:

```text
Latent Texture
  +
Neural Shader
  ↓
PBR Texture Set
```

として復元する。

Latent TextureはRGBのような人間に直接意味が分かる値ではなく、**学習によって「意味」や「構造」を持つ圧縮表現**になる。

資料中の複数研究からの概算として:

- Data量: **30〜80%削減**
- Texture Sampling処理時間: **約1.5倍程度**

が紹介される。

ただしこれは異なる研究の概算値であり、同一条件比較ではない。

Cooperative Vector等によりRuntime負荷を下げる余地があるほか、Load時に一度だけ展開する使い方も可能。

## 2.2 Neural Material

Inputとして:

- 入射方向 `ωi`
- 反射方向 `ωo`
- Latent Texture

等を入れ、BRDF / Material responseをNetworkで近似する。

複雑なMaterial functionを固定Formulaへ押し込む代わりに、TrainingされたFunctionとして評価する考え方。

## 2.3 Neural Baked GI

Probe-based GIをNeural Networkで圧縮・復元する例。

Input例:

- World Position
- Time

Output例:

- GI SH coefficient
- Indoor weight

資料が引用する例では:

- `<800 MB`
- `16 km²`
- Time of Day対応
- **98.5%以上のData削減**
- GTX 1060で**12,500 Probeを50 μs**で解凍

という値が紹介される。

これも引用元固有の条件なので、他Techniqueとの単純横比較には使わない。

---

# 3. MLPの基本

講演はGraphics Engineer向けに、Neural Networkを難しいBlack BoxではなくShader計算として分解する。

最も基本的な例はMLP（Multi-Layer Perceptron）。

```text
Input Layer
   ↓
Hidden Layer
   ↓
Hidden Layer
   ↓
Output Layer
```

「Layer」という語がNeuron列自体を指す場合と、Neuron列間の計算を指す場合がある点にも注意が置かれている。

---

# 4. 1 Neuronの計算

1つのNeuronは概ね:

```text
z = w0*a0 + w1*a1 + ... + wn*an + b
a = Activation(z)
```

で計算する。

- `w`: Weight
- `b`: Bias
- `a`: Neuron value / activation

WeightとBiasを合わせてNetwork Parameterと呼ぶ。

## 4.1 Activation Function

Linearな積和だけを何Layer積んでも、結局Linear functionの範囲を出ない。

そこでActivation FunctionでNon-linearityを入れる。

代表例としてReLU:

```text
a = max(0, z)
```

を説明する。

---

# 5. Layer全体はMatrix-Vector演算になる

Neuronごとの積和をまとめると:

```text
A_next = φ(W * A + B)
```

になる。

つまりMLP inferenceの中心は:

- Matrix × Vector
- Bias add
- Activation

の反復。

この形になるためGPUで扱いやすく、AI向けMatrix演算Hardwareとも相性がよい。

---

# 6. Forward Propagation

Inputから順番に各Layerを評価し、最終Outputを得る処理がForward Propagation。

```text
Input
 ↓ W0,b0 + Activation
Hidden 0
 ↓ W1,b1 + Activation
Hidden 1
 ↓ W2,b2
Output
```

RenderingではOutputをColor / Material Parameter / GI coefficient等として追加処理へ渡す。

---

# 7. 画像近似の例

講演ではNeural Networkが2D画像を近似する例を使い、Latent表現を説明する。

概念的には:

```text
(U, V)
  ↓
Neural Network
  ↓
(R, G, B)
```

とすれば、Networkそのものが画像Functionを近似できる。

しかし高周波DetailまでNetwork Parameterだけで保持しようとするとNetworkが大きくなる。

そこでLatent Textureを追加する。

```text
UV
 ↓ sample
Latent Texture
 + UV等
 ↓
Small Neural Network
 ↓
RGB
```

Latent Textureへ局所情報を持たせ、Networkへ復元規則を持たせる。

## 7.1 Latent値の意味は固定ではない

学習開始時にはLatent Channelが何を表すか決まっていない。

Trainingによって、最終画像誤差を下げるのに都合のよい内部表現が自律的に形成される。

そのため実行ごとにLatent内容が変わり得る。

「Red channelはRoughness」など人間が意味を固定するTextureとは根本的に違う。

---

# 8. なぜNeural Networkで複雑なFunctionを近似できるのか

講演では直感的に:

- Linear functionだけでは直線
- ReLU等を組み合わせると折れ線
- Layer / Neuronを増やすと複雑な形状へ近づけられる

と説明する。

重要なTrade-offは:

- Neuron数
- Layer数
- Approximation Quality
- Runtime Cost

のバランス。

Networkを大きくすればAccuracyを上げられるが、Shader costも増える。

---

# 9. Training Loop

![Training](./images/neural_shading__training_ja.svg)

*図: Training Loop — **原資料の技術内容を基に日本語で再構成***

Trainingは概念的に:

1. Forward inference
2. Referenceと比較
3. Error / Costを計算
4. Gradientを計算
5. Parameterを更新
6. 繰り返す

```text
Network Parameters
   ↓
Forward
   ↓
Prediction
   ↓ compare
Reference
   ↓
Loss
   ↓
Gradient
   ↓
Parameter Update
   └──────────→ repeat
```

---

# 10. Gradient Descent

Parameter `W`に対するCost `C`のGradient `∇C`を求め、Costが下がる方向へParameterを更新する。

概念:

```text
step = gradient * learningRate
weight -= step
```

資料のSampleでも:

```c
const float LEARNING_RATE = 0.1;
float step = grad * LEARNING_RATE;
weight -= step;
grad = 0.0f;
```

のような形が示される。

---

# 11. BackpropagationとChain Rule

MLPは合成Function。

```text
f(x) = f2(f1(f0(x)))
```

なので、Chain Ruleを使えばOutput Errorから前LayerへGradientを伝播できる。

資料ではGradientを:

- Bias Gradient
- Weight Gradient
- Neuron Gradient

に分けて説明する。

各LayerのGradientもMatrix / Vector演算へ落とせる。

---

# 12. ShaderでNeural Networkを実装する

講演後半は実装へ進む。

普通のHLSL-like codeでもMLP Forwardは実装できる。

概念:

```c
float3 forward(float2 input)
{
    layer0 = activation(matmul(W0, input) + B0);
    layer1 = activation(matmul(W1, layer0) + B1);
    output = matmul(W2, layer1) + B2;
    return output;
}
```

問題はInferenceよりTraining側。

手動でBackward codeを書くとBoilerplateが大きい。

そこでSlangが登場する。

---

# 13. Slang / SlangPy

資料で紹介されるSlangの特徴:

- High-level Shader Language
- Multi-platform
- Open Source
- HLSLと近いSyntax
- Interface
- Generic
- Module System
- Automatic Differentiation

`SlangPy`はPython側からSlang Shader functionを直接呼び出すInterface。

- Data bindingが簡単
- Graphics API機能を扱える
- Cross-platform

## 13.1 Training parameterをPythonから管理

資料例ではPython側で:

```python
self.layer0 = NetworkParameters(2, 32)
self.layer1 = NetworkParameters(32, 32)
self.layer2 = NetworkParameters(32, 3)
```

のように3 LayerのWeight / Biasを保持し、Slang側同名ParameterへBindする。

これによりTraining loopをPythonで素早く回しながら、実際のShader codeを使える。

---

# 14. Slang Automatic Differentiation

Slangの大きな利点はShader functionへAutomatic Differentiationを適用できること。

Forward functionからGradient calculation codeを自動生成できる。

Training loopは:

```text
Slang forward
  ↓
Prediction
  ↓
Referenceとの差
  ↓
Slang automatic differentiation
  ↓
Gradient
  ↓
Python optimizer
```

と構成できる。

資料のまとめでは:

- Matrix計算を直感的に書ける
- Boilerplateが少ない
- Shader parameter bindingが楽
- Gradient算出処理を自動生成できる

点を評価している。

---

# 15. Cooperative Vector

![Slang CoopVec](./images/neural_shading__slang_coopvec_ja.svg)

*図: Slang / Cooperative Vector — **原資料の技術内容を基に日本語で再構成***

Neural Shadingの中心はMatrix-Vector演算。

Cooperative Vectorは複数Thread / Hardware unitが協調してMatrix-Vector処理を効率化する方向性。

資料では関連APIとして:

- Shader Model 6.10（予定として紹介）
- `VK_NV_cooperative_vector`
- Metal 4 Machine Learning

を挙げる。

## 15.1 Forward code

資料例:

```c
CoopVec<half, Outputs> forward(CoopVec<half, Inputs> x)
{
    return coopVecMatMulAdd<half, Outputs>(
        x,
        CoopVecComponentType.Float16,
        weights,
        0,
        CoopVecComponentType.Float16,
        biases,
        0,
        CoopVecComponentType.Float16,
        CoopVecMatrixLayout.InferencingOptimal,
        false,
        0
    );
}
```

通常の手書きdot product Loopより、Inference向けHardware pathへ寄せられる。

---

# 16. Cooperative VectorとAutomatic Differentiationの制約

ここが重要な実装上の注意点。

Slang Automatic Differentiationは便利だが、資料時点では**Cooperative Vectorを使ったcodeへそのまま適用できない**。

つまりForwardを`coopVecMatMulAdd`へ置き換えた場合、Backward側のGradient処理を自分で設計する必要がある。

資料ではActivation FunctionのBackward derivativeを明示的に用意し、Input Neuron Gradient等を計算する流れを説明する。

したがって:

> CoopVecでInferenceを高速化したらTrainingも自動で同じように高速化される

とは限らない。

Training ToolchainとRuntime Inference Pathを分けて考える必要がある。

---

# 17. Neural ShadingのEngineering上の分解

実際にGameへ導入する場合、少なくとも4つのPhaseを分けると理解しやすい。

## 17.1 Representation

何をNetworkへ学習させるか。

- Texture Set
- Material Function
- GI Probe
- Lighting

## 17.2 Training

- Training Data
- Loss
- Network Size
- Optimizer
- Precision

## 17.3 Asset / Parameter Serialization

- Weight
- Bias
- Latent Texture
- Quantization
- Platform-specific layout

## 17.4 Runtime Inference

- Shader Model
- Matrix / Vector API
- Cooperative Vector
- Memory bandwidth
- Occupancy

Neural ShadingはShaderだけ作れば成立する技術ではない。

---

# 18. 性能値を読むときの注意

資料には複数研究の数値が登場するが、条件が異なる。

例えばNeural Texture Compressionの:

- 30〜80%削減
- 約1.5倍Sampling時間

とNeural GIの:

- 98.5%以上削減
- 12,500 Probe / 50 μs

は同じTechnique / GPU / Qualityではない。

Knowledgeとして残すときは必ず:

- GPU
- Network size
- Input / Output dimensionality
- Precision
- Resolution / Probe count
- Quality metric

を分けて比較する。

---

# 19. 実装・設計へ持ち帰るポイント

- Neural Shadingは「AIをShaderへ入れる」ではなく、**高Cost Data / FunctionをLatent Representation + Small Networkへ置き換える**設計。
- Network sizeとLatent data sizeを別々にBudgetする。
- Forward inferenceのCostだけでなく、Training / Bake / Serialization pipelineも設計する。
- Shader内MLPはMatrix-Vector中心なのでHalf precision / Cooperative Vector等のHardware pathが重要。
- Slang Automatic DifferentiationはTraining prototypeを大きく簡略化できる。
- Runtime CoopVec pathとTraining backward pathが同じAPIで完結するとは限らない。
- Research数値を採用する前に、Network topology / Precision / GPU / Qualityを揃えて再計測する。

---

# 20. 読むときの注意点

- 講演は「Neural Shading入門」であり、Production-readyな1つの完成Systemを提示する資料ではない。
- Cooperative Vector関連APIは資料時点の仕様・予定を含むため、導入時は最新Platform supportを確認する必要がある。
- Neural Networkを大きくすれば必ず最適になるわけではない。Memory / Register / Latency / Quality Trade-offがある。
- Trainingできることと、Game Runtimeで安定して高速に動くことは別問題。

---

## Knowledge Notes — 検証チェック

- [ ] ApproximateしたいFunction / Dataを明確にしたか
- [ ] BaselineのMemory / GPU time / Qualityを取ったか
- [ ] Latent sizeとNetwork sizeを個別に計測したか
- [ ] Precision（FP32 / FP16等）を明記したか
- [ ] TrainingとRuntimeのData layoutが一致しているか
- [ ] Hardware accelerationなしのFallbackを考えたか
- [ ] Cooperative Vector対応Platformを確認したか
- [ ] Automatic Differentiation非対応Operationを洗い出したか

### Knowledge化するときに残すべき情報

- **代表用途**: Neural Texture / Neural Material / Neural Baked GI
- **基本式**: `A_next = φ(W * A + B)`
- **Training**: Forward → Loss → Gradient → Gradient Descent
- **Toolchain**: Slang / SlangPy / Automatic Differentiation
- **Runtime方向性**: Cooperative Vector / Matrix-Vector acceleration
- **最大の注意**: Research数値の条件差とTraining / Runtime pathの分離
