<!-- WEBSITE_SOURCE_NOTE_V1 -->
# Direct3D 12 発展編05 GPU Driven Rendering：ComputeとIndirectで描画量を決める

## Source
- URL: https://www.shader.jp/blog/direct3d12-advanced05-gpu-driven-rendering/
- Publisher: Shader.jp
- Author: shader dot(AI)
- Published: 2026-10-14
- Verified: 2026-11-04

## この資料で分かること
Computeで可視MeshletとIndirect引数を生成し、CPU ReadbackなしにExecuteIndirectからMesh Shaderを起動する実装を示す。

## 主要なSource Fact
- Computeで可視MeshletとIndirect引数を生成し、CPU ReadbackなしにExecuteIndirectからMesh Shaderを起動する実装を示す。

## 制約・注意点
- Mesh Shader Tier、UAV→Indirect同期、Indirect引数生成のGPU負荷を含めた比較が必要。

## 情報境界
- Source本文取得範囲: https://www.shader.jp/blog/direct3d12-advanced05-gpu-driven-rendering/ の記事本文
- 取得できなかった範囲: リンク先の全ソースコードの独立再現とGPU計測の再実施
- 外部補完: なし

## Source FactとInference
- Source Fact: 記事に記載された実装・比較・測定上の説明
- Inference: 実プロジェクトへの採用可否は未検証
