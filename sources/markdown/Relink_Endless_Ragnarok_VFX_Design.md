<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
tags: VFX, Readability, CombatDesign, InformationDensity, ArtDirection, Relink, Playability
level: visual design / game design
engine: GRANBLUE FANTASY: Relink - Endless Ragnarok
source_format: PDF
source_scope: partial
coverage_status: partial
knowledge_pipeline: progressive-rebuild-v2
language: ja
-->

# Endless Ragnarok — VFXをPlayer Decisionの補助情報として設計する

## この資料で分かること

- VFXを「最後に派手さを足すEffect」ではなく、Playerの`見る → 判断する → 入力する`を支える情報Layerとして定義する考え方。
- 4人同時・高密度3D Actionで、Effect単体ReviewだけではScreen全体の情報過多を制御できない理由。
- Readabilityを上げすぎるとArtから浮き、Artへ馴染ませすぎるとGameplay Signalが消えるTrade-off。
- 「眩しい」「読めない」を感覚語で終わらせず、**空間方向 / Energy量 / 時間方向**の3軸へ分解する方法。
- VFX ArtistだけでなくGame Designer / Directorと共有できるReview Languageへ変換する価値。

## VFX = 補助情報

Source-derived contentの中心定義は、VFXをPlayerの`見る → 判断する → 入力する`瞬間を支援する補助情報として扱うこと。

![VFX as support information](./images/relink_vfx__support_information_ja.svg)

*原資料/公式Sourceで確認済みの内容を基に日本語で再構成。*

Effectが読めない場合、それはVisual Appealだけの問題ではなく、PlayerがSituationを認識して次のInputを選ぶLoopそのものを遅らせる。

## 4人同時Play — Effect単体の良さはScreen全体の良さではない

複数CharacterのAction、Scene側のSignal、Background、Camera等が同じ瞬間に競合する。Solo Previewで綺麗なEffectでも、実Battleでは他のInformationを隠し得る。

Review対象をEffect単体ではなく、**Playerが実際に読むFinal Screen**へ上げる必要がある。

## Art Harmony × Readability

![Art harmony and readability](./images/relink_vfx__art_readability_ja.svg)

*原資料/公式Sourceで確認済みの内容を基に日本語で再構成。*

Gameplay Signalを強くしすぎると世界観から浮く。逆にPalette/Backgroundへ馴染ませすぎると必要Signalが消える。Goalは一方を最大化することでなく、`Art Harmony × Readability × Playability`を同時に成立させること。

## 情報過多を3軸へ分解する

![Three-axis density control](./images/relink_vfx__three_axis_density_ja.svg)

*原資料/公式Sourceで確認済みの内容を基に日本語で再構成。*

Source-derived contentで明示される3軸:

1. **空間方向** — 情報がどこで重なるか。
2. **Energy量** — Visual intensityを独立した調整軸として扱う。
3. **時間方向** — 強い状態がいつ・どれだけ続くか。

具体的Parameter式やThresholdは今回原本を再取得できていないため補完しない。価値は「読めない」を1 Parameterへ潰さず、別々のDimensionへ分解して議論できること。

## Production Reviewへ落とす

Source Factから導けるReview questionは、このVFXが何を知らせるか、その情報はいつ必要か、同Timingに他の重要Signalがあるか、Screen全体でどこに競合があるか、という形になる。

ただし専用Review Toolや具体ThresholdがSourceにあるとは断定しない。ここでは**Source Factと再利用用の解釈を分ける**。

## 「派手さを削る」がGoalではない

Source-derived messageは、強いVFX表現の魅力を残しながらSituationを読みやすくし、Actionへ集中できること。Effect数を一律削る話ではなく、情報として必要な強度・場所・Timingへ配分するDesign。

## 情報境界

- 原本PDFは100MB超で今回のMigration turnではRaw全ページを再取得できなかった。
- 本文は過去の登録時に原本/CEDEC公式Sourceから抽出済みのSource-derived Knowledgeを新Presentation Layerへ再構成したもの。
- `source_scope: partial` / `coverage_status: partial`。3軸の具体Parameter、数式、Threshold、Renderer implementationは未確認のため追加していない。
- 既存3図はSupport Information / Three-axis Density / Art-ReadabilityというCritical ClusterとしてRepresentation Decisionで継続採用した。
