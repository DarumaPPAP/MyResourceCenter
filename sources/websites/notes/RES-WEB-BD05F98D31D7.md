<!-- WEBSITE_SOURCE_NOTE_V1 -->
# glTFローダーをスキニングへ拡張する：ノード・ボーン・ウェイト・アニメーション

## Source
- URL: https://www.shader.jp/blog/graphics-samples-gltf-skinning-loader/
- Publisher: Shader.jp
- Author: shader dot(AI)
- Published: 2026-10-15
- Verified: 2026-11-04

## この資料で分かること
LoadGltfSkinnedを追加し、Accessorのstride・Node/SkinのIndex・TRS補間・逆バインド・CPU検証からGPU転送まで実装。

## 主要なSource Fact
- LoadGltfSkinnedを追加し、Accessorのstride・Node/SkinのIndex・TRS補間・逆バインド・CPU検証からGPU転送まで実装。

## 制約・注意点
- JOINTS_0はNode IndexではなくSkin.joints配列のIndex。右手系/左手系・行列方向を揃える必要がある。

## 情報境界
- Source本文取得範囲: https://www.shader.jp/blog/graphics-samples-gltf-skinning-loader/ の記事本文
- 取得できなかった範囲: リンク先の全ソースコードの独立再現とGPU計測の再実施
- 外部補完: なし

## Source FactとInference
- Source Fact: 記事に記載された実装・比較・測定上の説明
- Inference: 実プロジェクトへの採用可否は未検証
