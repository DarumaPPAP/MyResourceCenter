<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
tags: CombatDesign, CompanionAI, BehaviorTree, FSM, AssistMode, Iteration, Relink
level: game design / production
engine: GRANBLUE FANTASY: Relink - Endless Ragnarok
source_format: PDF
source_scope: partial
coverage_status: partial
knowledge_pipeline: progressive-rebuild-v2
language: ja
-->

# GRANBLUE FANTASY: Relink — 84 Battle VariationをIteration / AI / Assistで成立させる

## この資料で分かること

- 「最高のCharacter Game」を具体的なBattle Pillarへ落とす方法。
- 28 Character × 3 Master Style = 84 Variationを、短期Prototype・Common/Unique分離・Data共通化で回すProduction Flow。
- Party連携をCamera / Position / Enemy orientationまで含めて設計する考え方。
- Companion AIを`Character AI + Meta AI`へ分け、Behavior Tree + Character-specific FSMで大量CharacterへScaleする構造。
- AIを最適行動だけで評価せず、人間らしい「間」や参加Timingを調整する考え方。
- Assist / Full AssistをInput substitutionとして作り、AccessibilityだけでなくAutoPlay / QAへ再利用する方法。

## Battle ConceptをConcrete Ruleへ落とす

Game Conceptは`最高のCharacter Game`。Battleでは`Characterの魅力をActionで体験できる`と`Action Gameに不慣れでも楽しめる`の2 Pillarへ分ける。Conceptを抽象語のまま残さず、Input / Cancel / Camera / Position / Timingへ翻訳する。

## 28 × 3 = 84 Variation — 完成度よりIteration速度を先に買う

![84 battle variants](./images/relink_battle__84_variants_ja.svg)

*過去の原本読解で確認済みの内容を基に日本語で再構成。*

28 Characterそれぞれへ3 Master Styleを追加する。個別実装を84本作るのでなく、`ネタ出し → 仮実装 → 本実装`を基本Flowにし、仮実装は2〜3日程度、最速で触って判断できる状態を先に作る。

Action要素はCommon / Uniqueへ分け、Data FormatとControl Methodも分離する。Motion / State / Effect等のAction Dataと、連打 / 長押し / Aim / Position指定等のControlを独立させ、複数Characterで再利用する。

## Party Action — 他MemberのGameplayを壊さない

Link Attack / Ougi ChainではCamera位置、Enemy Size、発動Position等を制御する。連携ActionのQualityは演出の大きさだけでなく、**他MemberがGameplayを継続できること**もRequirement。

## Companion AI — CharacterとParty判断を分ける

![Companion AI](./images/relink_battle__companion_ai_ja.svg)

*過去の原本読解で確認済みの内容を基に日本語で再構成。*

AIは2 Layer。

- Character AI: Character単体の通常行動、Ability、回避、追従等。
- Meta AI: 回復、Ougi、Link Action、Party Position等のCoordination。

大まかなAction Decisionは共通Behavior Tree、Character固有のKey Input処理はFSM。AI専用Battle Logicを別系統へ作らず、既存Character ControlへKey InputをEmulateする。

## AIを「強くしすぎない」

常に最適行動するAIは機械的に見え、Playerの主役感を奪う。Source-derived contentではAction後の「間」、回避Timing、Link Action参加距離、Party位置等を調整し、Damage output以外のNaturalnessもQualityとして扱う。

## Assist — AIをもう1本作るのでなくInputを置換する

![Assist Mode](./images/relink_battle__assist_mode_ja.svg)

*過去の原本読解で確認済みの内容を基に日本語で再構成。*

Assist / Full Assistは、Player simple inputをSituation-aware virtual inputへ変換し、Existing Character FSMへ渡す。

`Player Input → Assist Decision FSM → Context-aware Input → Character FSM`

Character固有Action Systemを再利用でき、さらにAutoPlay / Debugへ同じMechanismを流用する。Accessibility Featureを**Production Automationの入力系**としても使った点が重要。

## 情報境界

- 原本PDFは100MB超で今回のMigration turnではRaw再取得できなかった。
- ただし本資料は以前の登録時にraw PDF全100ページをPage Imageで確認済みで、そのSource-derived Knowledgeを今回の新Presentation Layerへ再構成した。
- 現在のWorkspaceは`source_scope: partial` / `coverage_status: partial` / provisional。今回再取得できていないSlide Detailを追加推測していない。
- 既存3図は84 Variation / Companion AI / Assist ModeというCritical ClusterとしてRepresentation Decisionで継続採用した。
