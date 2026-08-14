# GRANBLUE FANTASY: Relink - Endless Ragnarok のBattle制作事例 — 最高のCharacter Gameを目指して

<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
source_format: PDF
source_scope: full_raw_pdf_visual_review_100_pages
coverage_status: complete
language: ja
source_id: 1Yr-Eww1FacrbXGqnKhGpUaXDeHjs9YO0
document_id: DOC-C94962EB3D53
-->

## この資料で分かること

- 「最高のCharacter Game」という抽象Goalを、Characterの個性をActionで感じられることと、Actionが苦手でも遊べることへ分解する方法。
- 28 Character × 3 Master Style = 84 Variationを、短いPrototype loopとCommon/Unique Data分離で制作可能にする構造。
- Link Attack / Ougiの大演出を、他Party MemberのCamera・移動・攻撃を壊さず成立させる制約設計。
- Companion AIをCharacter AIとMeta AIへ分け、Behavior Tree / FSM / Key Input emulationをどう再利用するか。
- Assist / Full Assistを別AIではなくInput substitutionとして既存Character FSMへ接続し、AccessibilityとAutoPlay / QAへ再利用する考え方。

## 情報境界

原本は約102MB・100ページの画像主体PDFでText Layerが利用できないため、本Noteは全100ページをRenderしてVisual Reviewした。Character数、Prototype期間、AI構成、Assistの利用法はEndless Ragnarok制作事例のSource Factとして扱い、他Action Gameの一般的なBest Practiceへ自動的に拡張しない。

## 1. Battle Concept — Characterの魅力とAccessibilityを同じCoreへ置く

Sourceの中心Goalは「最高のCharacter Game」。これをBattleへ落とす際、単純にCharacterごとの技数を増やすのではなく2つのPillarへ分ける。

- Actionを通してCharacterの魅力・個性を感じられる。
- Actionが苦手なUserでも、その魅力へ到達できる。

そのため「簡単な操作でも格好いい」「攻撃を気持ちよく繋げられる」「Characterごとの遊び方が明確」という方向へBattleを設計する。

## 2. 28 × 3 = 84 — Iteration速度を最初に買う

![84 Variation Production](./images/relink_battle__84_variants_ja.svg)

28 Characterそれぞれに3 Master Styleを用意すると84 Variationになる。最初から全VariationをProduction Qualityで作ればIterationが止まるため、SourceではIdea → Prototype → ProductionのLoopを置き、Prototypeを短期間で回す。

資料中の目安は**2〜3日単位**。この段階では既存Motion等を利用し、Director / Battle Designerが最終形を早く触って判断できることを優先する。

## 3. Common / Unique — 個性を残しながらData Formatを共通化する

VariationのScale問題へは、全Characterを同じにするのではなく「共通化する場所」と「個性を残す場所」を分ける。

- Basic Actionや共通Parameterは共通Formatへ寄せる。
- Character固有MechanicはControl MethodとAction Dataへ分離する。
- Master Style側も共通の制作Cycleへ載せる。

これによりCharacterごとの独自性を残しつつ、84種類すべてへ専用Systemを作るFailureを避ける。

## 4. Party Action — 自分の見せ場で他MemberのGameplayを壊さない

![Party Action Constraints](./images/relink_battle__party_action_constraints_ja.svg)

Link AttackやOugiはCharacterを最も格好良く見せたい瞬間なのでCameraもPositionも大きく動かしたい。しかしParty Gameでは、その演出が他MemberのGameplayを阻害すると体験全体が悪化する。

SourceではEnemy / Sceneに応じたCamera調整、発動Position、Enemy orientation、Stage条件等を設計する。判断軸は「本人の演出が成立するか」だけでなく、**同じ瞬間に他Memberが操作を続けられるか**である。

## 5. Character AI — DecisionとCharacter FSMを分ける

![Companion AI Architecture](./images/relink_battle__companion_ai_ja.svg)

Companion AIはCharacterのAction Logicを丸ごと複製しない。Decision側をBehavior Treeで持ち、実際のActionはKey Input emulationを通じて既存Character FSMへ入力する。

```text
Behavior Tree
   ↓ decision
Key Input
   ↓
Character FSM
   ↓
Existing Character Action
```

この構造ならPlayer CharacterのAction実装をAI側でも利用できる。Character追加時の二重実装を減らし、個別ActionはDataとして追加しやすくなる。

## 6. Meta AI — Global ContextをCharacter AIへ背負わせない

Character AIは自分自身のAction判断に集中させ、Party全体・Enemy全体の状態が必要な判断はMeta AIへ分離する。

Meta AIは例えば散開、Ougiの連携、回復等、複数Memberの状態を見なければ決められないCommandをCharacter AIへ渡す。

これにより1つのBehavior TreeへLocal / Global判断を詰め込まず、責務とDebug範囲を分ける。

## 7. Naturalness — AIを強くしすぎない

![AI Naturalness](./images/relink_battle__ai_naturalness_ja.svg)

最適なCompanion AIが必ず楽しいとは限らない。常に最速回避し、常に最適距離で連携し、隙なく行動すると、人間のParty Memberらしさが消える。

SourceではRecoveryの待ち、Dodge Timing、Link距離等を調整し、意図的に「間」を作る。Quality targetは最大勝率ではなく、**頼れるが機械的に完璧すぎないNaturalness**に置かれる。

## 8. Assist — AIではなくInput Layerを置換する

![Assist Mode](./images/relink_battle__assist_mode_ja.svg)

Assist / Full Assistも別Character AIをもう1本作らない。UserのInputをContextに応じたAction Inputへ置き換え、その先は同じCharacter FSMを使う。

```text
Player Input
   ↓
Assist FSM / Context
   ↓
Substituted Input
   ↓
Character FSM
```

既存Action Systemを共有できるため、CharacterごとのAssist専用Move実装を減らせる。SourceではMini Game、Aim、移動と戦闘の優先等、多数の例外も必要になったことが示されるため、「Input substitutionなら無料」という話ではない。

## 9. AssistをAutoPlay / QAへ再利用する

Inputを自動生成できる仕組みはAccessibilityだけでなくAutoPlayへ利用できる。SourceではAssistを開発側の自動操作へ再利用し、QA負担軽減や新しい問題発見にもつなげている。

ここで重要なのは、Production ToolとUser Featureを完全に分離していないことだ。同じCharacter FSMへ入るInput Layerを共有するため、User向けAssistの改善がAutomation側にも還元される。

## 10. 最高のCharacter GameをSystemへ落とす

この制作事例は、Character数が多いからSystemを一般化するのではなく、**個性を出す場所と共通化する場所を明示的に分ける**。

- Variationは短いPrototype loopで判断する。
- Action DataはCommon / Uniqueへ分離する。
- Party演出は他Memberへの影響をConstraintにする。
- AIはCharacter / Metaへ分ける。
- AIのQualityは強さだけでなくNaturalnessで調整する。
- Accessibilityは既存Character FSMを再利用するInput Layerへ置く。

これによってCharacter表現の幅を広げながら、制作・AI・Accessibilityを同じRuntime Action Systemの上へ集約している。
