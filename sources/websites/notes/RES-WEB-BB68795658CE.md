<!-- WEBSITE_SOURCE_NOTE_V1 -->

# 大量の音声データの中から音声認識で“聞くべき音声”を見つける、音声検収ツールの開発

## Source

- URL: https://techblog.sega.jp/entry/sound-20261013
- Publisher: SEGA TECH Blog
- Author: 塚越 晋
- Published: 2026-10-13
- Verified: 2026-10-14

## この資料で分かること

ゲーム向けの大量の収録音声に対する検収のうち、人が優先して聞くべきファイルを特定するための音声認識と台本照合の組み合わせ。

## 問題設定

数千から数万件の音声は、全件を耳で確認するには負担が大きい。ファイルの欠落、セリフ違い、別テイク、形式やファイル名の問題を検出したい。

## 主要なSource Fact

- Excel台本からファイル名とセリフを読み込み、対象フォルダの音声を認識・文字起こしし、台本と比較する。
- 類似度が閾値を下回る音声を優先確認候補として画面表示・CSV出力する。
- 日本語は読み仮名変換、中国語はPinyinを用いて表記ゆれを緩和する。
- 文字列類似度にはレーベンシュタイン距離ベースの方法を用いている。

## 技術構造 / Implementation Detail

Excel / Audio files → speech-to-text → script normalization → similarity scoring → threshold-based review list / CSV。類似度だけでは捉えにくい欠落・挿入・置換の可視化も検討されている。

## 制約・注意点 / Failure / Trade-off

- 短い叫び声・感情表現・固有名詞では音声認識が誤ることがある。
- 長いセリフの一部分に重要語句の欠落があっても文全体の類似度が高くなることがある。
- 音声の正誤・ニュアンスは最終的に人間が判断する。

## 情報境界

- Source本文取得範囲: 記事の音声検収処理・画面・類似度の説明。外部のツールコードと業務KPIは未取得。定量的な工数改善は検証されていない。
- 外部補完: なし

## Source FactとInference

- Source Fact: 上記の公開記事に明記された技術構成と制約。
- Inference: 記事にない実装方式、パフォーマンス値、Unity・他Engineへの移植容易性は推定しない。
