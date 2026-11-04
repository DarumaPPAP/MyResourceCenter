<!-- WEBSITE_SOURCE_NOTE_V1 -->
# Embedding Gemma 2 を C# から使用してマルチモーダル対応の検索アプリを作る

## Source
- URL: https://zenn.dev/sora_kumo/articles/embedding-gemma-2-onnx
- Publisher: Zenn
- Author: sora_kumo
- Published: 2026-10-17
- Verified: 2026-11-04

## この資料で分かること
C#＋ONNX Runtime/DirectMLで画像・PDF・動画・テキスト横断検索。967画像のIndexを822→155秒に短縮した実測付き。

## 主要なSource Fact
- C#＋ONNX Runtime/DirectMLで画像・PDF・動画・テキスト横断検索。967画像のIndexを822→155秒に短縮した実測付き。

## 制約・注意点
- RTX 4070 Ti・ONNX Runtime 1.24.4での単機測定。検索精度とGPU/CPU処理の内訳は個別検証が必要。

## 情報境界
- Source本文取得範囲: https://zenn.dev/sora_kumo/articles/embedding-gemma-2-onnx の記事本文
- 取得できなかった範囲: リンク先全コード・計測結果の独立再現
- 外部補完: なし

## Source FactとInference
- Source Fact: 記事に記載の実装・制作・計測結果
- Inference: 開発環境への採用判断は別途実機検証が必要
