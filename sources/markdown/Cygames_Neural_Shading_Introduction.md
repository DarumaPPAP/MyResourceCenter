# グラフィックスエンジニアのためのニューラルシェーディング入門

<!-- KNOWLEDGE_ENHANCED_V1 -->
<!--
tags: NeuralShading, Slang, SlangPy, CooperativeVector, MLP, NeuralTexture, NeuralGI
level: foundation / implementation
engine: GPU Shader / Slang / SlangPy / Cooperative Vector
source_format: PDF
language: ja (technical identifiers preserved in English)
-->

> **Knowledge Note**: 原資料を日本語で検索・再利用しやすい形へ再構成しています。API、class、function、variable、framework、algorithm等のtechnical identifierは検索性を優先して英語表記を残します。

> **図版方針**: 主要構造は原資料の技術内容を基に日本語SVGとして再構成しています。今回の新規9資料は元スライド画像そのものをGitHubへ複製せず、原本はGoogle Driveで保持します。

- **原資料**: `グラフィックスエンジニアのためのニューラルシェーディング入門.pdf`

## この資料で分かること
- Graphics Engineer向けにMLPの推論・学習をShader計算へ落とす基礎。
- Neural Texture Compression / Neural Material / Neural Baked GIの先行例。
- Slang / SlangPy / Cooperative Vectorを使う実装Pathと制約。

![Overview](./images/neural_shading__overview_ja.svg)
*図: Neural Shading overview — **原資料の技術内容を基に日本語で再構成***

Neural ShaderはNeural NetworkをGraphics/Compute Pipelineで実行し、学習可能な処理を相対的に軽い近似へ変換する。Data増大・Algorithm複雑化に対し、圧縮、近似、AI accelerator活用を狙う。

資料の先行例ではNeural Texture Compressionに30〜80%程度のData削減、約1.5倍程度のTexture sampling timeという概算が紹介される。Neural baked GI例には`<800 MB / 16 km² / Time of Day`、98.5%以上の削減、GTX1060で12,500 probesを50μsで解凍という引用値がある。いずれも元研究ごとに条件が異なるため横比較しない。

![Training](./images/neural_shading__training_ja.svg)
*図: Training Loop — **原資料の技術内容を基に日本語で再構成***

MLPは`z = W a + b`とActivationをLayerごとに繰り返す。TrainingではForward→Referenceとの差→Gradient→Gradient Descentを反復。Chain RuleによりWeight / Bias / NeuronへGradientを伝える。

![Slang CoopVec](./images/neural_shading__slang_coopvec_ja.svg)
*図: Slang / Cooperative Vector — **原資料の技術内容を基に日本語で再構成***

SlangはHLSL-likeなShader languageでModule / Generic / Interface / Automatic Differentiationを持ち、SlangPyからPython bindingできる。Cooperative Vectorでは`coopVecMatMulAdd`のような推論向けMatrix演算をHardwareへ寄せる。資料ではShader Model 6.10（予定）、`VK_NV_cooperative_vector`、Metal 4 Machine Learningを紹介。注意点としてSlang autodiffをCoopVec codeへそのまま適用できず、Backward pathは別途設計が必要。

## 実装・設計へ持ち帰るポイント
- Neural Shadingは「AIを使う」より、何をLatent表現へ圧縮し何をRuntime推論するかのBudget設計。
- Training ToolchainとRuntime ShaderのData layoutを同時に設計する。

---

## Knowledge Notes — 検証チェック
- [ ] Source由来の事実と、再構成・外部補完を区別したか
- [ ] 数値は条件・出典とセットで残したか
- [ ] 導入時の失敗条件・運用Cost・Human reviewを確認したか
- [ ] 自分の環境へ適用する際にAPI / Platform / Team process差を洗い出したか

### Knowledge化するときに残すべき情報
- **採用理由**: なぜその設計を選んだか
- **捨てた案**: 何が不安定・高Cost・保守困難だったか
- **観測指標**: Quality / Performance / Usage / Failureを何で測ったか
- **制約**: Sourceで確認できる範囲と、外部補完の範囲
