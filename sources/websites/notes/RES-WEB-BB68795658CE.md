<!-- WEBSITE_SOURCE_NOTE_V1 -->

# 大量の音声データの中から音声認識で“聞くべき音声”を見つける、音声検収ツールの開発

## Source

- URL: https://techblog.sega.jp/entry/sound-20261013
- Publisher: SEGA TECH Blog
- Author: 塚越
- Published: 2026-10-13
- Verified: 2026-10-14

## この資料で分かること

セガの収録音声検収ツール。Excelの台本と収録音声を音声認識・表記正規化・文字列類似度で比較し、人が優先的に聴くべきファイルを抽出する。

## 主要なSource Fact

- Excel台本と音声フォルダを指定し、音声認識から台本との類似度計算へ進む。
- 日本語の読み仮名変換と中国語のPinyin変換によって表記差分を低減する。
- 閾値未満の音声を検収候補として出力する。

## 制約・注意点

- 音声認識の誤りを正誤判定とみなさない。
- 長文セリフの一部欠落などは全体類似度で隠れる場合がある。

## 情報境界

- Source本文取得範囲: 公開Web本文（2026-10-14時点）
- 取得できなかった範囲: 掲載外の内部実装詳細、再現用ソースコード
- 外部補完: なし

## Source FactとInference

- Source Fact: 上記の主要なSource Fact
- Inference: なし
