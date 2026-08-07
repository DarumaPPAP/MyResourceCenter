# ゲームシナリオライターを支援するAIツール開発の実践 — Dify・Prompt・Human-in-the-Loop

<!-- KNOWLEDGE_ENHANCED_V1 -->
<!--
tags: LLM, Dify, ScenarioWriting, PromptEngineering, StructuredOutput, HumanInTheLoop
level: production / AI tooling
engine: Dify / Cygames internal tools
source_format: PDF
language: ja (technical identifiers preserved in English)
-->

> **Knowledge Note**: 原資料を日本語で検索・再利用しやすい形へ再構成しています。API、class、function、variable、framework、algorithm等のtechnical identifierは検索性を優先して英語表記を残します。

> **図版方針**: 主要構造は原資料の技術内容を基に日本語SVGとして再構成しています。今回の新規9資料は元スライド画像そのものをGitHubへ複製せず、原本はGoogle Driveで保持します。

- **原資料**: `ゲームシナリオライターを支援するAIツール開発の実践 ― 設計とプロンプトの工夫 ―.pdf`

## この資料で分かること
- Scenario制作の狭いTaskへAIを適用し、既存執筆Flowへ組み込む考え方。
- Contextを短くする、JSONを介す、Taskを分割するといったPrompt/Workflow設計。
- Low-code ToolであるDifyの制約に対し、複雑な仕組みを増やさず回避した事例。

## 1. 4つの支援Tool
対象は、Character設定との矛盾Check、特徴的な台詞作成支援、方言監修、誤字検出。AIに作品そのものを書かせるのではなく、時間のかかる判断・検索を独立Toolとして支援する。

![Character consistency](./images/scenario_ai__character_consistency_ja.svg)
*図: Character consistency check — **原資料の技術内容を基に日本語で再構成***

Character設定はConfluence上で長いHTML pageとして管理され、Taskに不要な補足が多い。BeautifulSoupでHTMLを整理し、AIで必要項目だけをJSONへ抽出。そのCompactな設定とScenarioを比較する。資料では「Promptに入るから全部入れる」のではなく、短いContextの方が安く・速く・正確という経験則が強調される。

Prototypeの矛盾検出精度は高かったが、指摘が厳しすぎてAI通りに直すとScenarioが成立しない場合もあり、最終解釈はWriterが担う。

![Tool suite](./images/scenario_ai__tool_suite_ja.svg)
*図: 支援Tool群 — **原資料の技術内容を基に日本語で再構成***

台詞支援では過去台詞約100行と独自語彙約1000語をContextにし、文節ごとの候補を出す。方言監修でも過去例とCharacter性を参照する。誤字検出では難読語のTaskを2段階へ分け、曖昧な読みは人間の判断を残す。

![Dify constraints](./images/scenario_ai__dify_constraints_ja.svg)
*図: Dify制約と回避 — **原資料の技術内容を基に日本語で再構成***

## 2. Dify運用知見
特定CharacterのTextを正確に引く用途ではKnowledge検索が過剰だったため、最終的にPython codeへText dictionaryを埋め込む単純な構成を採用。Access controlはApplication Proxyと既存User管理を利用した。

## 実装・設計へ持ち帰るポイント
- Context window容量ではなくTask relevanceで入力を削る。
- 「生成」より「検索候補」「矛盾候補」「監修候補」のようにHuman reviewしやすいOutputへ寄せる。
- 難しいTaskは分割し、各段を個別に評価する。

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
