<!-- WEBSITE_SOURCE_NOTE_V1 -->

# 『PSO2ニュージェネシス』における雪原の跡付け表現について

## Source

- URL: https://techblog.sega.jp/entry/ngs_snowfield_techblog2024
- Publisher: SEGA TECH Blog
- Author: 釘田
- Published: 2024-03-28
- Verified: 2026-10-14

## この資料で分かること

ゲーム内の雪原でキャラクターの足跡とユーザー配置オブジェクトの変形跡を描画するプロダクション事例。

## 問題設定

雪面の変形深さを追跡しながら、起伏のある地形やオブジェクトの回転・地中埋設を扱う必要がある。

## 主要なSource Fact

- 地面の下から上方へ向けて地形・キャラクターの深度を撮影する。
- 雪のへこみ割合を(地面高さ+雪厚-キャラクター高さ)/雪厚に基づき軌跡テクスチャへ記録する。
- 足跡の平滑化と周辺の盛り上がりにフィルタ処理を使い、テッセレーションで雪面頂点を変形する。
- フィールドの軌跡テクスチャはプレイヤー中心の80m四方を記録する。
- ハウジングでは256m四方・高さ100mの範囲のオブジェクト両面深度をキャッシュし、オブジェクト配置時のみ深度撮影する。

## 技術構造 / Implementation Detail

Bottom-up depth capture → trace texture → smoothing and raised edge filtering → tessellation deformation。地中に埋め込んだオブジェクトの足跡誤表示を防ぐため、表面と背面の深度を使い上面が地面より高い領域を確認する。

## 制約・注意点 / Failure / Trade-off

- テッセレーション非対応時は法線調整とAOによる擬似的なへこみ表現に切り替える。
- 描画負荷やテクスチャの具体的フォーマットなど、記事に記載のない性能仕様は未確認。

## 情報境界

- Source本文取得範囲: 記事本文の深度撮影、軌跡テクスチャ、フィルタ、変形、ハウジングでのCache説明。内部Shaderコードや実機Profiler結果は未取得。
- 外部補完: なし

## Source FactとInference

- Source Fact: 上記の公開記事に明記された技術構成と制約。
- Inference: 記事にない実装方式、パフォーマンス値、Unity・他Engineへの移植容易性は推定しない。
