<!-- WEBSITE_SOURCE_NOTE_V1 -->
# GPUスキニングの基礎と比較：LBS・DQSとVertex・Compute・Mesh Shader

## Source
- URL: https://www.shader.jp/blog/graphics-samples-gpu-skinning/
- Publisher: Shader.jp
- Author: shader dot(AI)
- Published: 2026-10-16
- Verified: 2026-10-16

## 概要
LBS と DQS の数式・実装上の違い、Vertex Shader・Compute Cache・Mesh Shader によるGPU Skinningの動作とトレードオフを比較する。Direct3D 12 / Vulkanのサンプルコードと性能比較を提示する。

## Source Fact
- LBSとDQSは変形手法、Vertex/Compute/Meshは実行ステージであり別の選択軸。
- Compute Cacheはスキニング結果をVertex Bufferに保存してShadow/Colorで再利用する。追加の書込み・読取り・同期が必要。
- Mesh Shader方式はMeshlet単位で処理し、パス間のスキニング結果は保存しない。
- 同梱例は53ボーン、31,138頂点、44,584三角形、5材質、最大4ウェイトを使う。
- DQSの実装は剛体変換前提で、非一様Scaleやshearを扱わない。

## Evidence / Quality
記事に実測性能比較と再現用コードへの参照がある。結果は記事の検証条件に依存するため、Unity/Consoleへ無条件に一般化しない。

## 制約・注意点
- Computeはパス間再利用が増えると有利になり得るが、Bufferサイズ・帯域・Dispatch・Barrierが増える。
- CPU側の姿勢評価とPalette生成はGPU Skinningに切り替えても残る。
- DQSとLBSは変形品質・計算量が異なり、必ずしも同一の性能にならない。

## Failure / Trade-off
- LBSではねじり部が細くなるcandy-wrapper問題がある。
- DQSでのQuaternionの符号揃えと正規化、Meshlet境界は実装上の注意点。
- Mesh Shaderは可視性に基づいて仕事を減らせる一方、Computeのパス間再利用を自動で得ない。

## 関連技術
GPU Animation / glTF Skins / LBS / DQS / Compute Shader / Mesh Shader / Shadow Map / Meshlet / D3D12 / Vulkan

## 情報境界
- Source本文取得範囲: https://www.shader.jp/blog/graphics-samples-gpu-skinning/ の記事本文
- 取得できなかった範囲: リンク先リポジトリの全ファイルとベンチマークの独立再現
- 外部補完: なし

## Source FactとInference
- Source Fact: 上記記事記載の実装仕様、比較および計測についての説明
- Inference: Unity/各Consoleへの採用判断は未実施
