# GRANBLUE FANTASY: Relink - Endless Ragnarok のBattle制作事例 — 最高のCharacter Gameを目指して

<!-- KNOWLEDGE_ENHANCED_V1 -->
<!--
tags: CombatDesign, CompanionAI, BehaviorTree, FSM, AssistMode, Iteration, Relink, Camera, LinkAttack, OugiChain
level: game design / production
engine: GRANBLUE FANTASY: Relink - Endless Ragnarok
source_format: PDF
language: ja (technical identifiers preserved in English)
-->

> **Knowledge Note**: raw PDF全100ページをPage Imageで確認し、Battle Design、28 Character × 3 Master Style、4人Party連携、Companion AI、Assist Modeまで原資料の章構成を保った詳細版です。

> **図版方針**: 主要構造は原資料の技術内容を基に日本語SVGとして再構成しています。原本はGoogle Driveを正本として保持します。

- **原資料**: `GRANBLUE FANTASY Relink_Endless Ragnarokのバトル制作事例.pdf`
- **ページ数**: 100
- **対象**: 『GRANBLUE FANTASY: Relink』および大型拡張『Endless Ragnarok』
- **主題**: 「最高のCharacter Game」をBattle Design、開発Flow、Party連携、AI、Assistの5軸から実現する

## この資料で分かること

- 「最高のCharacter Game」という抽象ConceptをBattle Pillarへ分解し、具体的なAction Ruleへ落とす方法。
- 28操作Characterそれぞれへ3種のMaster Styleを追加し、**84種類の遊び**を短期間で成立させるIteration設計。
- Common要素とUnique要素を分け、Data Formatを共通化して大量Variationへ対応する方法。
- Link Attack / Ougi Chainで「4人Partyだから気持ちいい」Camera / Positioning / Controlを設計する方法。
- Companion AIをCharacter AIとMeta AIへ分離し、Behavior Tree + FSMで大量Characterへ拡張する方法。
- AIを強くしすぎず、Playerを主役に見せるために「間」「回避Timing」「Link参加距離」等を意図的に調整する考え方。
- Assist / Full Assistを単なるBeginner Modeではなく、Input substitution architectureとして作り、AutoPlayやBug discoveryへ再利用する方法。

---

# 1. Game ConceptとBattle Pillar

Game Conceptは:

> **最高のCharacter Game**

原資料では、このConceptをBattleへ直接持ち込まず、2つのPillarへ分解する。

## Battle Pillar 1

**Actionを通じてCharacterの魅力を体験できる**。

## Battle Pillar 2

**Action Gameに不慣れな人でも楽しめる**。

この2本を満たす具体Battleとして:

> **攻めの気持ちよさを重視した、誰もがカッコよく戦えるBattle**

を設計する。

---

# 2. 「攻めの気持ちよさ」を何で作るか

資料ではPlayerが求める感覚として:

- 気持ちよく敵を薙ぎ倒したい
- カッコいい技を繰り出したい
- 華麗に避けたい
- 簡単な操作で楽しみたい
- Character個性を味わいたい

等を整理。

## 2.1 Button連打でも派手に見せる

通常攻撃Buttonを連打するだけでも派手なCombo / Actionへつながるようにする。

## 2.2 攻撃中のRiskを下げる

回避操作の割り込みは優先度を高くし、攻撃中でも危険を感じたら回避しやすくする。

「攻撃し続けると危ないから慎重に待つ」より、「攻めながら避けられる」手触りへ寄せる。

## 2.3 Characterごとの異なる遊び

この基本Pillarを土台に、Characterごとに別のAction Identityを持たせる。

---

# 3. 28 Character × 3 Master Style = 84種類

![84 variants](./images/relink_battle__84_variants_ja.svg)

*図: 84 Battle Variants — **原資料の技術内容を基に日本語で再構成***

本作では28操作Characterが登場。

Endless Ragnarokでは、各Characterへさらに**3種のMaster Style**を追加する。

```text
28 Characters
 ×
3 Master Styles
 =
84 Battle Variants
```

課題は単なる物量。

「Characterごとに3 Styleを追加する」だけでも、普通に個別実装すると制作量が爆発する。

---

# 4. 速度重視の開発Flow

資料では3D Action GameのBattle制作では、仕様書だけを詰めても:

- 操作性
- 遊び心地
- 分かりやすさ
- Camera
- 敵との距離
- Animation Timing

等が実際に触らないと分からないと整理する。

そこで**Iteration速度を重視した制作Flow**を採用する。

## 4.1 3段階

```text
ネタ出し
  ↓
仮実装
  ↓
本実装
```

## 4.2 ネタ出し

職種の垣根を越えて担当Member全員が参加。

Characterらしさを感じる遊びを言語化し、仕様の共通認識を作る。

## 4.3 仮実装

資料では速度重視で**2〜3日**程度の簡易実装を作る。

複雑なVFX / Motionが無くても、ActionのCore feelが分かる状態へ早く持っていく。

## 4.4 最速30点

仮実装は完成度80点を狙わず、最速で「触って判断できる30点」を出す。

資料のSampleではPrimitive / Debug表示中心でもGameplayを確認している。

## 4.5 本実装

Director合意後、本実装へ進む。

仮実装で得た知見を仕様へ反映し、実装中も効率化の工夫を継続する。

---

# 5. Master Styleの設計

前作までのCharacter成長は主にParameter成長だったが、Endless Ragnarokでは**Playerの遊びそのものを進化**させる。

各Characterの特徴を強化する3種の戦闘Styleを設計する。

資料例では、同一Characterでも:

- Charge攻撃を中心に強化するStyle
- 特定Ability / Conditionを軸にするStyle
- Damage / Resource運用を変えるStyle

のように遊びを変える。

## 5.1 Battle PartとCycle Partの密連携

Master StyleはBattle Teamだけで完結しない。

- Battle Part: Battle System / Character / Enemy等
- Cycle Part: Reward / Growth / Balance等

が密に連携する。

Battleの面白さとGame Cycleの成長Designを別々に作らない。

---

# 6. Data Formatの共通化・分類

84 Styleへ対応するため、Action要素を:

- Common
- Unique

へ分類する。

## Common要素例

- 基本行動
- Link Attack
- Ougi

## Unique要素例

- Character固有攻撃
- Ability

## 6.1 Common要素の効率化

基本行動は共通Formatへ載せ、対応Costを下げる。

Ougi等もData構成だけ共通化し、各Characterへ適用できるようにする。

## 6.2 Unique要素も「制御方法」と「Data」を分ける

Action DataとControl Methodを分離する。

例えばData側には:

- Motion Data
- Stage / State
- Hit判定
- Effect等

Control側には:

- Button連打
- Button長押し
- Position指定
- Aim

等を持たせる。

同じControl methodを複数Characterで再利用できる。

---

# 7. 4人Partyによる連携Action

後半のBattle Designでは「本作ならではの遊び」として4人Party連携を扱う。

BattleのPillarを維持しつつ、Partyだから成立する:

- Link Attack
- Ougi Chain

を設計する。

---

# 8. Link Attack

Link AttackはBattle中にSeamlessに発生する高頻度・小規模な連携Action。

目標は:

> 大規模な演出を伴わなくても、Camera制御で体験価値を最大化する

こと。

## 8.1 Cameraの問題

Player Camera位置によっては、Link Attackに参加する他Characterが画面へ入らず、連携感が薄い。

## 8.2 4つのCamera Dataを使い分ける

Camera位置に応じて複数Camera Dataを切り替え、Characterが画面へ収まりやすくする。

## 8.3 敵SizeでCameraをBlend

小型敵と大型敵では同じCamera distanceでは見づらい。

敵Sizeに応じてCamera DataをBlendし、体格差へ対応。

## 8.4 Attack typeを分類

CharacterごとにLink Attackの飛び方が違うとCamera設計が複雑になる。

資料では近接 / 遠距離等のTypeへ分類し、Camera behaviorをまとめる。

---

# 9. Ougi Chain

Ougi ChainはGaugeを消費して発動する大規模な必殺技連携。

Link Attackより大きな演出を使うが、Party戦闘を阻害しないことが重要。

## 9.1 専用Fieldへ飛ばさない

大規模必殺技でも、専用Fieldへ遷移すると他MemberのBattleが止まる。

そこで現在のBattle Field内で演出する。

## 9.2 発動可能位置を制御

Ougi演出に必要なSpaceを想定し、敵中心の一定距離内で発動可能な位置へ移動する。

## 9.3 敵方向を変えない

Ougiが発動するたび敵の向きが変わると、他PlayerのBattleを壊す。

Player位置を敵の正面へWarpする等、Enemy orientationを優先する。

本作の連携Actionは「演出を派手にする」だけでなく、**他MemberのGameplayを壊さないPosition / Camera control**を中心に設計されている。

---

# 10. Companion AIのGoal

![Companion AI](./images/relink_battle__companion_ai_ja.svg)

*図: Companion AI — **原資料の技術内容を基に日本語で再構成***

Party戦闘を支えるAIのGoal:

> **強く頼もしい戦闘能力を持ち、賢く連携するAI**

資料で挙げられる期待:

- 倒れていたら救助してほしい
- 火力貢献してほしい
- 回復 / Buffを有効に使ってほしい
- Link Actionへ参加してほしい
- 足を引っ張らないでほしい
- Online Playerのように動いてほしい

---

# 11. Character AIとMeta AIの2層

AIは:

1. Character AI
2. Meta AI

に分ける。

## Character AI

Character単体の基本行動を担当。

- 通常攻撃
- Ability
- 回避
- Jump
- 追従

等。

## Meta AI

Party全体・状況全体を監視してCommandを出す。

例:

- 回復
- Ougi
- Link Attack
- 救助

Character AIだけではParty全体の重複・Positioningを扱いにくいため、上位LayerでCoordinationする。

---

# 12. Character AI — Behavior Tree + FSM

資料では大まかな意思決定は全Character共通の**Behavior Tree**。

一方、攻撃等のKey Input処理はCharacter固有の**FSM**で実装する。

```text
Behavior Tree
  ↓ action decision
Character-specific FSM
  ↓ key input emulation
Existing Character Control
```

## 12.1 Player操作を再利用

AI専用Battle Logicを別に作るのではなく、既存Player Character controlへ**Key InputをEmulate**する。

これによりPlayerとAIのAction resultがずれにくい。

---

# 13. AIが大量Characterへ対応する仕組み

Character制作と同じくAIも物量が課題。

資料の方針:

> 攻撃行動以外はCommon仕組みでCoverし、攻撃行動のみCharacter固有Dataで作る

これによりCharacter数増加へ対応。

Master Styleについても、FSM拡張で対応できるようにする。

---

# 14. AIの「強すぎる」問題

強いAIを作ればGoal達成とは限らない。

AIが常に最適行動をすると、人間Playerより機械的で不自然に見える。

## 14.1 攻撃前に「構え歩き」

行動後、一定確率で前後左右へ構えながら歩く時間を入れる。

目的は弱体化ではなく、**人間らしい間を作る**こと。

## 14.2 回避をわざと完璧にしない

敵の攻撃予告から正確に回避すると機械的すぎる。

事前に避け切るのではなく、被弾しなかったことにして回避行動を取る等、見た目上の自然さを調整。

AI Qualityを「Damage output」だけで評価していない。

---

# 15. Meta AIの具体例

## 15.1 Party Positionを散らす

味方位置を加味し、密集しすぎないようにする。

## 15.2 Ougi Chainを優先

味方のOugi Gaugeを確認し、Chainできる状況なら連携を優先。

## 15.3 HPを見て蘇生 / 回復

Party全体のHP状態を監視する。

## 15.4 状態異常Abilityの重複を避ける

敵状態を確認し、効果が無いTimingではAbilityを使わない。

## 15.5 Link Action距離制限

AIがLink Action参加のため遠距離から走り続けると不自然なので、参加距離を制限する。

---

# 16. AI設計のまとめ

Character AI:

- 自身で完結する処理
- Behavior Treeで意思決定
- FSMでKey Input emulation
- Character固有Actionを再利用

Meta AI:

- Party情報 / 敵情報を監視
- Coordination command
- 重複回避
- Link / Ougi / Rescue等を統括

この2層で「強いAI」と「賢いParty連携」を分けて実現する。

---

# 17. Assist Mode — Actionが苦手でも遊べる

![Assist](./images/relink_battle__assist_mode_ja.svg)

*図: Assist Mode — **原資料の技術内容を基に日本語で再構成***

Battle Pillarの2本目:

> Action Gameに不慣れな人でも楽しめる

を実現するための機能。

## 17.1 Assist Mode

移動と任意の攻撃Buttonだけでも、状況を判断して:

- 回避
- 攻撃
- Action補助

を自動化。

## 17.2 Full Assist Mode

移動操作も含め、より広い範囲を自動化。

---

# 18. Assistは「専用AI」ではなくInput置換

Assist ModeはCharacter AIのBehavior Treeをそのまま使うのではない。

意思決定部分を共通FSMへ置き換え、Player Inputを**Situationに応じた適切なButton Inputへ変換**する。

概念:

```text
Player simple input
  ↓
Assist decision FSM
  ↓
context-aware virtual input
  ↓
Existing Character FSM
```

これによりCharacter固有のAction controlを再利用できる。

---

# 19. Assist用Attack Combo FSM

Character AIと同じ攻撃FSMでは、Assist操作の意図と合わず使いづらい。

そこでAssist専用Attack Combo FSMを作る。

設計理由は:

- 実装Costを下げる
- Character individualityを保つ
- Simple inputから自然なComboへ変換する

こと。

---

# 20. 利用可能範囲の拡大

Endless RagnarokではAssist Modeの利用可能範囲を拡大。

Main Story以外のContentへも利用できるよう対応している。

通常操作と異なるMini Game等は専用処理を実装する。

例:

- Aim操作
- 移動優先Scenario
- 障害物回避

など、Generic Assistだけで全てをCoverせず例外処理を持つ。

---

# 21. Assist Modeが開発Toolにもなる

原資料で面白い点は、AssistがAccessibility Featureだけで終わらないこと。

## 21.1 AutoPlayへ利用

BattleのAutoPlay / DebugへAssist Modeを活用。

簡単なInputでBattleを継続できるため、長時間の自動確認へ使える。

## 21.2 AIの不自然な動きを見つけやすい

Assistの怪しい挙動はCompanion AIよりPlayer目線で目立つ。

そのためAIを根本原因とするBug / 不自然 behaviorを発見しやすい。

Accessibility implementationが**QA / Debug infrastructure**へ再利用された例。

---

# 22. 講演全体のPillar

100ページを通して、最終的に4つの設計軸へ整理できる。

## 22.1 Battle System Design

攻めの気持ちよさを重視。

## 22.2 Battle Variation Design

28 Character × 3 Styleを高速IterationとCommon Formatで成立させる。

## 22.3 Companion AI Design

強さだけでなく自然さ・Party Coordinationを重視。

## 22.4 Accessibility / Assist

Simple Inputで同じBattle Systemを楽しめるようにする。

---

# 23. 実装・設計へ持ち帰るポイント

- Action GameのConceptは「爽快」等の抽象語で止めず、Button / Cancel / Camera / Positioningへ落とす。
- 大量Character Variationでは、最初に**30点Prototypeを触るIteration loop**を作る。
- Common / Uniqueを分類し、Data FormatとControl Methodを分離する。
- Party連携Actionでは派手さだけでなく、他PlayerのCamera / Position / Enemy orientationを壊さないことを要件化する。
- Companion AIはCharacter単体LogicとParty Coordinationを分ける。
- AIは最適性だけでなく「人間らしい間」をDesignする。
- Player Character controlをKey Input emulationで再利用するとAI専用Logicの乖離を抑えやすい。
- AssistはInput substitutionとして設計するとCharacter Systemを再利用できる。
- Accessibility SystemをAutoPlay / QAへ再利用できないか検討する。

---

# 24. 読むときの注意点

- 84 Variationは「84 Characterを完全個別実装した」という意味ではなく、CommonizationとData-driven化を前提に成立している。
- Behavior Tree / FSMの具体Node構造や実装Classまでは原資料で公開されていない。
- AIの「被弾を無効化して回避に見せる」等は本作の体験Design上の工夫であり、Competitive Gameへそのまま適用するものではない。
- Assist ModeはContentごとに例外対応を持つため、完全Generic Systemではない。

---

## Knowledge Notes — 検証チェック

- [ ] ConceptをConcrete input ruleへ落としたか
- [ ] Prototypeを数日で触れる状態にできるか
- [ ] Common / Unique要素を分類したか
- [ ] Action DataとControl Methodを分離したか
- [ ] Party連携が他PlayerのGameplayを壊していないか
- [ ] AIをCharacter layerとMeta layerへ分ける必要があるか
- [ ] AIのOptimalityではなくNaturalnessを評価しているか
- [ ] Assistを既存Character Controlへ接続できるか
- [ ] AutoPlay / QAへ同じSystemを再利用できるか

### Knowledge化するときに残すべき情報

- **Game Concept**: 最高のCharacter Game
- **Battle Pillar**: Character魅力 / Action初心者でも楽しめる
- **Scale**: 28 Character × 3 Master Style = 84 Variation
- **Iteration**: ネタ出し → 仮実装 → 本実装、2〜3日Prototype
- **Party**: Link Attack / Ougi Chain / Camera・Position control
- **AI**: Behavior Tree + FSM + Meta AI
- **Assist**: Context-aware Input substitution / AutoPlay reuse
