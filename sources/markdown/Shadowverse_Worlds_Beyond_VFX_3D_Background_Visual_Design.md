# 派手さと見やすさは両立できる — Shadowverse: Worlds Beyond エフェクト・3D背景のVisual設計

<!-- KNOWLEDGE_ENHANCED_V1 -->
<!--
tags: ShadowverseWorldsBeyond, VFX, 3DBackground, Readability, Shader, PostEffect, VisualDesign, InteractionDesign
level: visual design / production
engine: Shadowverse: Worlds Beyond
source_format: PDF
language: ja (technical identifiers preserved in English)
-->

> **Knowledge Note**: Google Drive原本PDFは100MBを超え、現在のConnectorではraw本文を全取得できません。本稿は原本を正本として保持し、**CEDEC 2026公式セッション説明と講演者Messageで確認できる内容を詳細に整理した補完版**です。公式情報を越えるShader仕様・Parameter・背景制作工程は追加していません。

> **情報境界**: 「誰もが直感的に楽しめる視認性」「正統進化の続編」「超進化」「Cardごとの個性的Effect」「戦況に応じて変化する3D背景」「新規Shader / Post Effect」「立体感と緩急」「画面Areaごとの情報量Regulation」「多機能Shader / 複雑な色変化」はCEDEC公式説明で確認済みです。

- **原資料**: `派手さと見やすさは両立できるエフェクト_3D背景の超進化したビジュアル設計.pdf`
- **公式セッション**: CEDEC 2026
- **講演者**: 島田 遼治 / 畠 将広 / 吉冨 直隆
- **対象Platform**: Mobile / PC
- **Focus**: Battle Effect / Battle Stage（3D背景）

## この資料で分かること

- 続編でVisualを豪華にするだけではなく、新規PlayerにもBattle stateを読ませる必要があるというDesign Constraint。
- 「正統進化」を示す`超進化`等の強い演出と、Digital Card Gameに必要な視認性を同時に成立させる考え方。
- VFXをParticleSystem標準表現だけに限定せず、多機能Shader・複雑な色変化・Post Effectで差別化する方向性。
- 派手なEffectの中でも、立体感と**緩急**を使って画面を常時最大強度にしない考え方。
- 3D背景を静的Decorationではなく、戦況へ反応するRealtime Gimmickとして没入感へ使う一方、画面Areaごとに情報量を制御してBattle情報を守る方法。

---

# 1. Visual Designの2つのConcept

CEDEC公式説明ではCard Battle制作Conceptとして2点を明示する。

## 1.1 誰もが直感的に楽しめる視認性

前作経験者だけでなく、今作から始めるPlayerも:

- 何が起きたか
- どこを見るべきか
- Battleがどの状態か

を理解しやすいVisualが必要。

ここで「視認性」はGraphicを簡素にすることと同義ではない。

## 1.2 正統進化の続編

前作Fanへ「続編として明確に進化した」と感じてもらう必要がある。

その象徴として公式説明では:

- 新System `超進化`
- Card一枚一枚の個性的Effect
- Dynamicに変化する3D背景

が挙げられる。

![Design balance](./images/svwb_visual__design_balance_ja.svg)

*図: Visual Design Goal — **CEDEC公式説明で確認できる内容を基に日本語で再構成***

---

# 2. 最大のConflict — 情報を増やすほど読みにくくなる

「正統進化」を分かりやすく示すにはVisual情報を増やしたい。

一方、Card GameはPlayerが盤面・Card・Stateを判断するGameなので、演出が情報を隠すとGameplayを壊す。

概念的なConflict:

```text
続編らしい派手さ
超進化の迫力
Card固有の個性
Dynamic Background
        ↓
Screen information増加
        ↑
直感的に読めるBattle state
```

この資料は「豪華さか可読性か」の二者択一ではなく、両立方法をEffectとBackgroundの2 Layerから扱う。

---

# 3. Battle Effect — 前作の良さを残しつつ新しさを出す

講演者Messageでは、Battle Effect制作における課題を:

> 前作の良さを活かしつつ「新しさ」を提示する

ことと説明している。

そのため、既存Particle表現の延長だけではなく新しいRendering表現を導入する。

![Effects](./images/svwb_visual__effects_ja.svg)

*図: Battle Effect設計 — **CEDEC公式説明で確認できる内容を基に日本語で再構成***

---

# 4. Multi-function Shader

CEDEC公式では`多機能Shader`の活用が明示される。

またParticleSystemの標準機能にとどまらない**複雑な色変化**を行うと説明される。

ここから確認できる範囲は:

- Particle標準機能だけでは不足する表現要求があった
- Shader側へ表現機能を持たせた
- 複雑なColor changeを実現した

まで。

具体的なShader Property、Blend mode、Noise function、Texture channel利用等は公開説明では確認できないため、本稿では推測しない。

---

# 5. Post EffectをBattle演出へ利用

公式説明では新規Post Effectを導入し、RichなScreen Effectを作ったと説明される。

重要なのはPost Effectを単なる常時Color Gradingではなく、**Battle体験を進化させる演出要素**として使っている点。

ただし:

- Pass構成
- Render target
- Resolution
- Effect名

等の実装詳細は未確認。

---

# 6. 派手さと可読性をつなぐ「立体感」

CEDEC公式は視認性を高めるために**立体感**を意識したと説明する。

これは「Effectの量を減らす」以外の可読性改善手段があることを示す。

Screen上で全要素が同じPlane / 同じVisual intensityに見えると、Foreground / Action / Backgroundの優先順位が分かりにくくなる。

原資料の具体Techniqueは未確認なので、Depth FadeやLighting等を採用したとは断定しない。

Source Factとして残せるのは、**立体感そのものをReadability設計の要素として扱った**こと。

---

# 7. 「緩急」で常時Maximumを避ける

公式説明でEffect側のReadability策としてもう1つ明示されるのが**緩急**。

派手な演出を作るとき、常に最大強度だと:

- 重要な瞬間が相対的に目立たない
- Screenが高密度状態のままになる

という問題が起きる。

具体Timing Ruleは公開されていないが、設計思想として:

```text
弱い / 準備
  ↓
強い見せ場
  ↓
収束
```

のようにTime directionでVisual emphasisを作る考え方として理解できる。

上の3段構造は「緩急」を説明する一般化で、原資料の固有Timing仕様ではない。

---

# 8. 「超進化」をVisual evolutionの象徴にする

公式説明では新System`超進化`の迫力ある演出を大きな進化点として挙げる。

重要なのはSystem DesignとVFXを別々に作るのではなく、新Gameplay SystemをPlayerへ:

- 新しい
- 強い
- 特別

と感じさせるVisual languageが必要なこと。

ただし`超進化`固有のShader / Camera / Post構成は公開説明では確認できない。

---

# 9. Cardごとに個性的なEffectを持たせる

Digital Card GameではCard数が多いため、全て同一Template EffectだけではCard identityが弱くなる。

公式説明では**Card一枚一枚に個性的なEffect**を用意したとされる。

ここにはProduction上:

- Variationを大量に作る必要
- Art directionを統一する必要
- Readabilityを維持する必要

という同時Constraintがある。

具体Authoring ToolやPrefab structureは公開されていないため、Architectureは推測しない。

---

# 10. 3D BackgroundもBattle演出へ参加する

前作からの大きな進化点として、戦況に応じてDynamicに変化する3D背景が挙げられる。

![Background](./images/svwb_visual__background_readability_ja.svg)

*図: 3D Background情報量 — **CEDEC公式説明で確認できる内容を基に日本語で再構成***

Backgroundを静的な舞台装置として固定せず、Realtime GimmickによってBattleに反応させる。

目的は**没入感**の向上。

---

# 11. Dynamic Backgroundの副作用

Backgroundが動く・変化する・派手になるほど、Battle情報とAttentionを奪い合う。

Digital Card GameではPlayerが見るべき:

- Card
- Board
- State
- Effect

等が既に多い。

そのためBackgroundの進化は、そのまま情報量増加問題になる。

---

# 12. 画面Areaごとの情報量Regulation

CEDEC公式で最も具体的なBackground設計Concept。

**画面Areaごとの情報量Regulation**を策定してReadabilityを確保した。

つまりBackground全体へ同じDensityを許容しない。

概念として:

```text
Battle informationが集中するArea
  → Background情報量を抑える

Peripheral / 演出を見せたいArea
  → Background表現を許容
```

という設計が考えられるが、上記の具体Area割当は説明のための一般化であり、公式がそのRuleをそのまま公開したわけではない。

Source Factは「Screen areaごとの情報量Regulationを策定した」点。

---

# 13. 「背景を綺麗にする」から「Attentionを設計する」へ

3D Background制作ではObject densityやDetail量を増やせばQualityが上がるとは限らない。

Battle中に重要なのは、Playerが必要なGame informationへAttentionを向けられること。

この資料の公式説明からは、Background teamが:

- Immersion
- Visual evolution
- Readability

を同じ設計Problemとして扱ったことが読み取れる。

---

# 14. EffectとBackgroundを別最適化しない

Effect teamが「もっと派手に」、Background teamが「もっとDetailを」と個別最適化するとScreen全体が飽和する。

公式セッションはEffectとBattle Stageを同じ講演で扱い、両者を「Battle体験を支える要素」としてまとめている。

Knowledgeとして重要なのは、最終Review単位を:

```text
Effect asset
Background asset
```

だけでなく:

```text
Battle Screen
```

へ上げること。

これは公式ConceptをSourceにした一般化で、専用Review Toolの存在を示すものではない。

---

# 15. Production Designへ落とすときのSource Fact / Interpretation分離

## CEDEC公式で確認できるSource Fact

- 直感的視認性 + 正統進化
- 超進化
- Card固有Effect
- Dynamic 3D Background
- 新規Shader / Post Effect
- Multi-function Shader
- 複雑な色変化
- 立体感 / 緩急
- Realtime Gimmick
- Screen Area別Information Regulation

## Projectへ適用するときの解釈例

- Screen AreaごとにDetail Budgetを持つ
- High-priority Actionの前後でVisual intensityを変える
- Final Battle ScreenでEffect / Backgroundを一緒にReviewする

後者は本資料の概念を使った派生Ruleであり、原資料の固有実装として記録しない。

---

# 16. 実装・設計へ持ち帰るポイント

- 続編VisualはAsset polygon数だけでなく、**Playerが一目で「進化した」と感じるSystem-level演出**を設計する。
- Readabilityを守るために単純なEffect削減だけでなく、Depth感・Timingの緩急等を設計軸にする。
- Particle standard functionだけで表現要求を満たせない場合、Project共通のMulti-function Shaderを検討する。ただしVariant / Authoring complexityは別途評価する。
- Post Effectを常時画質機能と演出機能に分けて考える。
- Dynamic BackgroundはImmersionを上げるが、Screen Attention Costも増やす。
- Background DetailへScreen Area別Budgetを持つ考え方は、UI / Character / VFXとの競合回避にも応用できる。
- EffectとBackgroundを個別Asset単位だけでなく、最終Battle Screenで評価する。

---

# 17. 読むときの注意点

- 本稿はDrive原本全Slide未取得のため、CEDEC公式説明以上の具体Shader implementationは記載していない。
- `多機能Shader`の具体Feature listやKeyword構成は未確認。
- Post EffectのPass数・Render Pipeline・Performance Costは未確認。
- Screen AreaごとのRegulationの具体Grid / 数値 / Toolは未確認。
- 本文中で「一般化」と書いた部分はSource Factから導いた適用案であり、原資料仕様ではない。

---

## Knowledge Notes — 検証チェック

- [ ] Visual evolutionとReadabilityの両Requirementを書き出したか
- [ ] 常時最大強度のEffectになっていないか
- [ ] Battleの重要TimingにVisual emphasisを集中できているか
- [ ] BackgroundがGameplay informationと競合していないか
- [ ] Screen AreaごとのDetail / Motion densityをReviewしているか
- [ ] Effect / Background / UIをFinal Screenで同時評価しているか
- [ ] Source FactとProject向け派生Ruleを区別しているか

### Knowledge化するときに残すべき情報

- **Concept**: 誰もが直感的に楽しめる視認性 + 正統進化の続編
- **Evolution**: 超進化 / Card固有Effect / Dynamic 3D Background
- **Effect**: 新規Shader / Multi-function Shader / Post Effect / 立体感 / 緩急
- **Background**: Realtime Gimmick / Screen Area別Information Regulation
- **Goal**: 派手さと見やすさを同時成立
- **制約**: 原本全Slide未取得。具体Implementationは未確認
