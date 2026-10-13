<!-- WEBSITE_SOURCE_NOTE_V1 -->
# 『PSO2ニュージェネシス』における雪原の跡付け表現について

## Source
- URL: https://techblog.sega.jp/entry/ngs_snowfield_techblog2024
- Publisher: SEGA TECH Blog
- Author: 釘田
- Published: 2024-03-28
- Verified: 2026-10-13

## この資料で分かること
雪面のへこみと足跡を深度テクスチャから構築する手法。

## 主要なSource Fact
- 地形下方から上向きに深度撮影し、地面・キャラクターの高さ・雪の厚みから軌跡テクスチャを生成する。
- 跡の平滑化、縁の盛り上がり、距離による消去をフィルタで行い、プレイヤー周辺80m四方を記録する。
- テッセレーションで雪面を変形し、非対応環境では法線・AOで疑似表現する。
- ハウジングの設置物は表・裏面の深度をキャッシュし、設置時に撮影する。

## Failure / Trade-off
- 設置物の片面深度では完全に埋まった物体や回転配置で不自然な跡が発生し得る。上下両面の深度で判別する。

## 情報境界
- Source本文取得範囲: 足跡・軌跡生成・地形変形・ハウジングの設置物の節。
- 取得できなかった範囲: 内部ソースコード、GPU時間。
- 外部補完: なし。

## Source FactとInference
- Source Fact: 記事の手順と80m領域、キャッシュ利用。
- Inference: Unity環境での実装方法は未検証。
