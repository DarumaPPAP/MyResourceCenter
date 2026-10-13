<!-- WEBSITE_SOURCE_NOTE_V1 -->
# 『PSO2 ニュージェネシス』におけるトゥーン表示対応について

## Source
- URL: https://techblog.sega.jp/entry/ngs_toon_techblog2023
- Publisher: SEGA TECH Blog
- Author: 西濱 高志
- Published: 2023-08-10
- Verified: 2026-10-13

## この資料で分かること
既存アセットを保持しながらトゥーン表示に対応したNGSの実装上の判断。

## 問題設定
モデルがトゥーン向けに制作されておらず、GBufferにランプテクスチャの格納余地がない。

## 主要なSource Fact
- 不透明はDeferred、半透明とカットインはForward。
- DiffuseとSpecularをそれぞれ三段階に調整する。
- GBufferの深度・法線・マテリアル情報から輪郭を抽出し、ShaderIDでカテゴリ別に条件を変える。
- 顔の法線とラフネスなどを調整したトゥーン用モデルを切り替える。

## Failure / Trade-off
- 背面法ではハードエッジなどによる輪郭線の割れ、多数のキャラクター描画負荷、半透明の輪郭対応に問題があるため採用しなかった。

## 制約・注意点
- NGS固有のGBuffer設計であり、Unity URP Forwardへの移植方法は示されていない。

## 情報境界
- Source本文取得範囲: 表現の仕様・レンダリングパイプライン・輪郭抽出・顔データ調整。
- 取得できなかった範囲: 実ゲームのソースコード、定量的なGPUコスト。
- 外部補完: なし。

## Source FactとInference
- Source Fact: 記事の開発者が解説する技術構成と採否理由。
- Inference: URPへの実用性は未検証。
