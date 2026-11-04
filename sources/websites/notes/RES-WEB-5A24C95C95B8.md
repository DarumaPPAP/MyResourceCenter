<!-- WEBSITE_SOURCE_NOTE_V1 -->
# Vulkan 発展編11 Mesh ShaderでDQSと動的カリングを実装する

## Source
- URL: https://www.shader.jp/blog/vulkan-advanced11-dual-quaternion-mesh-skinning/
- Publisher: Shader.jp
- Author: shader dot(AI)
- Published: 2026-10-16
- Verified: 2026-11-04

## この資料で分かること
Mesh ShaderでDQSを直接実行しTask ShaderでActor×Meshletの保守境界を使う。Debug環境のSPIR-V出力差も検証。

## 主要なSource Fact
- Mesh ShaderでDQSを直接実行しTask ShaderでActor×Meshletの保守境界を使う。Debug環境のSPIR-V出力差も検証。

## 制約・注意点
- 特定DXC/Driver組合せではDebugのDQS Mesh Shader表示に問題があり、最適化設定と実GPU検証が必要。

## 情報境界
- Source本文取得範囲: https://www.shader.jp/blog/vulkan-advanced11-dual-quaternion-mesh-skinning/ の記事本文
- 取得できなかった範囲: リンク先の全ソースコードの独立再現とGPU計測の再実施
- 外部補完: なし

## Source FactとInference
- Source Fact: 記事に記載された実装・比較・測定上の説明
- Inference: 実プロジェクトへの採用可否は未検証
