<!-- WEBSITE_SOURCE_NOTE_V1 -->
# Direct3D 12 第25回 DQSをComputeでキャッシュしShadowと共有する

## Source
- URL: https://www.shader.jp/blog/direct3d12-25-dual-quaternion-compute-cache/
- Publisher: Shader.jp
- Author: shader dot(AI)
- Published: 2026-10-16
- Verified: 2026-11-04

## この資料で分かること
ComputeでDQS変形後の位置・法線・接線を48 B/頂点で保存し、ShadowとColorの頂点入力に再利用する。

## 主要なSource Fact
- ComputeでDQS変形後の位置・法線・接線を48 B/頂点で保存し、ShadowとColorの頂点入力に再利用する。

## 制約・注意点
- Cache書込み・読取り・Barrierの費用があり、Actor数/パス数次第でVertex直接計算より不利。

## 情報境界
- Source本文取得範囲: https://www.shader.jp/blog/direct3d12-25-dual-quaternion-compute-cache/ の記事本文
- 取得できなかった範囲: リンク先の全ソースコードの独立再現とGPU計測の再実施
- 外部補完: なし

## Source FactとInference
- Source Fact: 記事に記載された実装・比較・測定上の説明
- Inference: 実プロジェクトへの採用可否は未検証
