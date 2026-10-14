<!-- WEBSITE_SOURCE_NOTE_V1 -->

# 『PSO2 ニュージェネシス』におけるトゥーン表示対応について

## Source

- URL: https://techblog.sega.jp/entry/ngs_toon_techblog2023
- Publisher: SEGA TECH Blog
- Author: 西濱 高志
- Published: 2023-08-10
- Verified: 2026-10-14

## この資料で分かること

既存のフォトリアル表示向けコンテンツに後付けでトゥーン表現を追加する描画・データ制作の事例。

## 問題設定

既存のモデルにはランプテクスチャがなく、GBufferの容量も限られ、モデルの顔法線や半透明パーツはトゥーン表現を想定していない。

## 主要なSource Fact

- NGSは不透明をDeferredで、半透明とカットインをForwardで描画する。
- Lambert BRDFの内積値から拡散反射を3段階に分け、GBuffer内ShaderID等で髪とその他の調整を分ける。
- スペキュラも3段階に分け、肌・髪・その他の見た目を調整する。
- トゥーン用に顔法線・ラフネス・瞼影を調整した顔モデルを切り替える。
- 半透明部分に不自然なOutlineを描かないためAlpha Maskを追加する。

## 技術構造 / Implementation Detail

DeferredのGBufferなどを活用した陰影段階化と輪郭抽出。カットインのForward経路にはNormalやMaterial情報の出力を追加。製品向けには影の濃度と輪郭の強調をユーザー調整パラメータとして公開。

## 制約・注意点 / Failure / Trade-off

- データの改造範囲、ShaderID、GBuffer容量、特定の描画経路はNGS内部システムに依存する。
- 記事の説明は当時の開発構成。Unity URPで同じ方式を直接採用できる証拠ではない。

## 情報境界

- Source本文取得範囲: 公開された記事本文（描画経路、Diffuse、Specular、Outline、顔データ、半透明対応）。内部実装ソースやProfiler結果は未取得。
- 外部補完: なし

## Source FactとInference

- Source Fact: 上記の公開記事に明記された技術構成と制約。
- Inference: 記事にない実装方式、パフォーマンス値、Unity・他Engineへの移植容易性は推定しない。
