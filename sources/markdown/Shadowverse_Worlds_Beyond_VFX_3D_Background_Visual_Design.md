<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
tags: ShadowverseWorldsBeyond, VFX, 3DBackground, Readability, Shader, PostEffect, VisualDesign
level: visual design / production
engine: Shadowverse: Worlds Beyond
source_format: PDF
source_scope: partial
coverage_status: partial
knowledge_pipeline: progressive-rebuild-v2
language: ja
-->

# Shadowverse: Worlds Beyond — 派手さと見やすさを同じScreenで成立させるVisual設計

## この資料で分かること

- 続編としての「正統進化」と、初見PlayerにもBattle Stateを読ませる視認性を同時に要求したDesign Conflict。
- `超進化`やCard固有Effectで派手さを上げながら、Multi-function Shader / Post Effectだけを目的化しない考え方。
- Effectの**立体感**と**緩急**をReadabilityの調整軸として扱うこと。
- 3D背景を静的DecorationではなくBattleへ反応するRealtime Gimmickとして使う一方、Screen Areaごとに情報量をRegulateする方法。
- Effect/Background単体ではなく、最終的なBattle Screen全体をAttention Designの単位として見る考え方。

## 2つのGoal — 「進化」と「読める」を同時に守る

Source-derived materialで明示されるConceptは、`誰もが直感的に楽しめる視認性`と`正統進化の続編`。派手さを足すほど情報量は増えるため、両者は自然には両立しない。

![Visual design balance](./images/svwb_visual__design_balance_ja.svg)

*原資料/公式Sourceで確認済みのConceptを基に日本語で再構成。*

`超進化`、Cardごとの個性的Effect、Dynamic 3D Backgroundは進化を伝える手段だが、PlayerがBattle情報を見失えばGameplay Qualityは下がる。したがってVisual Fidelityではなく**Attention allocation**が中心問題になる。

## Battle Effect — 新しさをShader/Postだけで語らない

![Battle effects](./images/svwb_visual__effects_ja.svg)

*原資料/公式Sourceで確認済みの内容を基に日本語で再構成。*

Source-derived contentではMulti-function Shader、複雑なColor change、新規Post Effect等が新規表現として確認できる。ただし具体Shader Property、Blend、Texture channel等は今回原本を再取得できていないため補完しない。

重要なのはEffect強度を常時最大にしないこと。`立体感`と`緩急`を使い、重要な瞬間と収束を作る。Readabilityを「Effectを弱くする」だけで解かず、**Depth/Time上の優先順位を作る**。

## 3D Background — DecorationからBattle Layerへ

3D Backgroundは戦況に応じて変化するRealtime Gimmickを持ち、Immersionを上げる。一方、Backgroundが動くほどCard/Board/Effect等とAttentionを奪い合う。

![Background readability](./images/svwb_visual__background_readability_ja.svg)

*原資料/公式Sourceで確認済みの内容を基に日本語で再構成。*

対策としてSource-derived contentでは**画面Areaごとの情報量Regulation**が明示される。Battle情報が集中するAreaと背景表現を許容するAreaを同じDensityにしない。

## Review単位をBattle Screenへ上げる

Effectだけ、BackgroundだけをSoloで良くしても、組み合わせるとScreen全体が飽和する。したがってReview対象はAsset単体より、`Effect + Background + Character + Board + Camera`が競合する最終画面。

この資料から再利用すべきなのは特定Shader Techniqueではなく、**Visual要素ごとの局所最適を止め、Player Attentionを共有Budgetとして扱う**設計思想。

## 情報境界

- 原本PDFは100MB超かつDrive ConnectorのText Layerが空で、今回のMigration turnではRaw全ページを再取得できなかった。
- 本文は、過去の登録時に原本/公式Sourceから抽出済みのSource-derived Knowledgeと保存済みSource-backed Figureを再構成したもの。
- したがって`source_scope: partial` / `coverage_status: partial`。未確認のShader Parameter、Pass構成、具体Threshold等を推測で追加していない。
- 既存3図はDesign Balance / Effect / Background Readabilityという独立ClusterとしてRepresentation Decisionで継続採用した。
