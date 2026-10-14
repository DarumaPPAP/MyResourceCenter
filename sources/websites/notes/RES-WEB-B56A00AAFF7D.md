<!-- WEBSITE_SOURCE_NOTE_V1 -->

# 『PSO2ニュージェネシス』における雪原の跡付け表現について

## Source

- URL: https://techblog.sega.jp/entry/ngs_snowfield_techblog2024
- Publisher: SEGA TECH Blog
- Author: 釘田
- Published: 2024-03-28
- Verified: 2026-10-14

## この資料で分かること

『PSO2 ニュージェネシス』の雪原の足跡・オブジェクト痕を、地面下からの深度撮影、軌跡テクスチャ、フィルタ処理、テッセレーションによる変形で表現する制作事例。

## 主要なSource Fact

- 地面下からの深度撮影で地形とキャラクターの高さを得て軌跡テクスチャへ書く。
- 軌跡テクスチャをフィルタして縁の隆起と滑らかな凹みを作る。
- 雪面はテッセレーションで頂点変位させる。非対応時は法線・AOで疑似表現する。
- 配置物の表裏深度は設置時にキャッシュする。

## 制約・注意点

- テッセレーションが使えないプラットフォームではジオメトリ変形を省略する。

## 情報境界

- Source本文取得範囲: 公開Web本文（2026-10-14時点）
- 取得できなかった範囲: 掲載外の内部実装詳細、再現用ソースコード
- 外部補完: なし

## Source FactとInference

- Source Fact: 上記の主要なSource Fact
- Inference: なし
