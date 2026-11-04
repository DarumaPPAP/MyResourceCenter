<!-- WEBSITE_SOURCE_NOTE_V1 -->
# Vulkan 発展編10 Mesh ShaderでスキニングとShadowを描画する

## Source
- URL: https://www.shader.jp/blog/vulkan-advanced10-mesh-shader-skinning/
- Publisher: Shader.jp
- Author: shader dot(AI)
- Published: 2026-10-15
- Verified: 2026-11-04

## この資料で分かること
Meshlet単位でボーン変形を実行し、Task Shaderでカメラとライトの可視性を別判定。動く手足に対応した境界を更新する。

## 主要なSource Fact
- Meshlet単位でボーン変形を実行し、Task Shaderでカメラとライトの可視性を別判定。動く手足に対応した境界を更新する。

## 制約・注意点
- Compute Cacheのパス間再利用は得られず、Mesh Shader対応GPUと実装・同期費用を考慮する。

## 情報境界
- Source本文取得範囲: https://www.shader.jp/blog/vulkan-advanced10-mesh-shader-skinning/ の記事本文
- 取得できなかった範囲: リンク先の全ソースコードの独立再現とGPU計測の再実施
- 外部補完: なし

## Source FactとInference
- Source Fact: 記事に記載された実装・比較・測定上の説明
- Inference: 実プロジェクトへの採用可否は未検証
