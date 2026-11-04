<!-- WEBSITE_SOURCE_NOTE_V1 -->
# Direct3D 12 発展編17 Tiled照明へ点光源のレイによる影を加える

## Source
- URL: https://www.shader.jp/blog/direct3d12-advanced17-mesh-shader-tiled-inline-shadows/
- Publisher: Shader.jp
- Author: shader dot(AI)
- Published: 2026-10-18
- Verified: 2026-11-04

## この資料で分かること
Mesh Shader＋Tiled Deferredに点光源のRayQuery影を追加。Light ID順で影対象を固定しAll/Tiledの同条件比較を可能にする。

## 主要なSource Fact
- Mesh Shader＋Tiled Deferredに点光源のRayQuery影を追加。Light ID順で影対象を固定しAll/Tiledの同条件比較を可能にする。

## 制約・注意点
- タイルの候補選別と影レイ数を混同せず、同じ影付きライトと解像度で性能を測る必要がある。

## 情報境界
- Source本文取得範囲: https://www.shader.jp/blog/direct3d12-advanced17-mesh-shader-tiled-inline-shadows/ の記事本文
- 取得できなかった範囲: リンク先の全ソースコードの独立再現とGPU計測の再実施
- 外部補完: なし

## Source FactとInference
- Source Fact: 記事に記載された実装・比較・測定上の説明
- Inference: 実プロジェクトへの採用可否は未検証
