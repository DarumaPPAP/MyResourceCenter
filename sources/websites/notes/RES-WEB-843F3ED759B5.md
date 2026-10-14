<!-- WEBSITE_SOURCE_NOTE_V1 -->

# 『PSO2 ニュージェネシス』におけるトゥーン表示対応について

## Source

- URL: https://techblog.sega.jp/entry/ngs_toon_techblog2023
- Publisher: SEGA TECH Blog
- Author: 西濱 高志
- Published: 2023-08-10
- Verified: 2026-10-14

## この資料で分かること

『PSO2 ニュージェネシス』の既存モデルとGBufferを利用したトゥーン表示対応。拡散反射・鏡面反射の段階化、アウトライン、顔データ調整、半透明対応を解説。

## 主要なSource Fact

- NGSは不透明にDeferred、半透明にForwardを使う。
- 既存のモデルデータとGBufferを活用してトゥーン表現を追加する。
- 拡散反射と鏡面反射に3段階の陰影パラメータを用意する。

## 制約・注意点

- 既存レンダラとGBuffer構造に依存する。
- 記事内ゲーム画面は開発時のもの。

## 情報境界

- Source本文取得範囲: 公開Web本文（2026-10-14時点）
- 取得できなかった範囲: 掲載外の内部実装詳細、再現用ソースコード
- 外部補完: なし

## Source FactとInference

- Source Fact: 上記の主要なSource Fact
- Inference: なし
