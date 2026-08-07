# GRANBLUE FANTASY: Relink - Endless Ragnarok のBattle制作事例 — 最高のCharacter Gameを目指して

<!-- KNOWLEDGE_ENHANCED_V1 -->
<!--
tags: CombatDesign, CompanionAI, BehaviorTree, FSM, AssistMode, Iteration, Relink
level: game design / production
engine: GRANBLUE FANTASY: Relink - Endless Ragnarok
source_format: PDF
language: ja (technical identifiers preserved in English)
-->

> **Knowledge Note**: 原資料を日本語で検索・再利用しやすい形へ再構成しています。API、class、function、variable、framework、algorithm等のtechnical identifierは検索性を優先して英語表記を残します。

> **図版方針**: 主要構造は原資料の技術内容を基に日本語SVGとして再構成しています。今回の新規9資料は元スライド画像そのものをGitHubへ複製せず、原本はGoogle Driveで保持します。

> **Extraction limitation**: このPDFは100MBを超え、現在のGoogle Drive connectorではraw本文を全取得できませんでした。原本はDriveで正本保持し、本稿の明示した「公開情報補完」部分はCEDEC公式セッション説明・公開レポートで照合しています。Sourceで確認できない実装詳細は追加していません。


- **原資料**: `GRANBLUE FANTASY Relink_Endless Ragnarokのバトル制作事例.pdf`

## 公開情報補完
- CEDEC2026公式: https://cedec.cesa.or.jp/2026/timetable/detail/s69f310269aac8/
- 4Gamer講演レポート: 28 Character × 3 Master Style、Iteration、AI設計を照合。

## この資料で分かること
「最高のCharacter Game」を、Characterの魅力とAction初心者への遊びやすさの2 pillarへ落とす。具体方針は**攻めの気持ちよさを重視した、誰もがかっこよく戦えるBattle**。

![84 variants](./images/relink_battle__84_variants_ja.svg)
*図: 84 Battle Variants — **CEDEC公式説明・公開講演レポートで確認できる内容を基に日本語で再構成***

28操作Character × 3 Master Style = 84 variation。最初から80点を作らず「最速で30点」を合言葉に、2〜3日、最速では当日に仮実装を触る。Action要素をCommon/Uniqueへ分け、Common data formatを揃えて再利用する。Team全員でIdeaを出し、「何が面白いか」を言語化して手戻りを減らす。

![Companion AI](./images/relink_battle__companion_ai_ja.svg)
*図: Companion AI — **公開講演レポートで確認できる内容を基に日本語で再構成***

Character AIはPlayer処理を使い、Behavior Treeで共通意思決定、FSMでKey input emulation、攻撃だけCharacter固有。AIが最適すぎる問題には短い「構え歩き」で意図的な間を作る。Meta AIはParty配置、奥義Chain、状態異常/Ability重複等を統括する。

![Assist](./images/relink_battle__assist_mode_ja.svg)
*図: Assist Mode — **CEDEC公式説明・公開講演レポートで確認できる内容を基に日本語で再構成***

Assist / Full AssistはSituationに応じたInput代行として作り、Companion AIの基盤と共有。Auto-play testにも再利用され、AIの不自然な挙動が画面上で目立つためBug発見にも寄与した。

## 実装・設計へ持ち帰るポイント
- 大量variationではClass数よりIteration loopの速さとData reuseが支配的。
- AIは強さではなく、Playerを主役にする「間」とParty全体のCoordinationを設計する。

---

## Knowledge Notes — 検証チェック
- [ ] Source由来の事実と、再構成・外部補完を区別したか
- [ ] 数値は条件・出典とセットで残したか
- [ ] 導入時の失敗条件・運用Cost・Human reviewを確認したか
- [ ] 自分の環境へ適用する際にAPI / Platform / Team process差を洗い出したか

### Knowledge化するときに残すべき情報
- **採用理由**: なぜその設計を選んだか
- **捨てた案**: 何が不安定・高Cost・保守困難だったか
- **観測指標**: Quality / Performance / Usage / Failureを何で測ったか
- **制約**: Sourceで確認できる範囲と、外部補完の範囲
