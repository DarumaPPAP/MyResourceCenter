---
name: register-document
description: PDF / PPTX等を、原資料の情報を可能な限り保持したSource-faithful Markdownへ変換し、理解補助の解説・図を追加してMyResourceCenterへ登録する。
---

# register-document

## Purpose

PDF / PPTX等の資料を、原本を保持しながら**原資料の情報量・説明順・具体例・数値・図表を可能な限り残した日本語Markdown**へ変換してMyResourceCenterへPublishする。

成果物は講演要約ではない。
また、単純なRaw transcriptionでもない。

目標は:

**Source-faithful Conversion → Readable Markdown Normalization → Additive Explanation → Additive Visuals**

である。

Human Markdownを「重要なKnowledge Clusterだけを抜き出した記事」へ変えてはいけない。

新規登録は原則 `KNOWLEDGE_ENHANCED_V2`。

## Intake

最初にGoogle Drive `KnowledgeLibrary/Sources/未登録` を検索する。対象資料が無ければ処理を開始しない。

## Output model

1. **Source-faithful Body — 正本**
   - 原資料の順序を基本維持
   - Unique semantic contentを保持
   - Slide / Pageの説明段階を残す
2. **Presentation Enhancement — 追加**
   - Table / Code / Original Figure / Reconstructed Figure
3. **Supplementary Knowledge — 追加**
   - Decision Trail
   - Architectureの読み解き
   - Production上の意味

2と3は1を削るために使わない。

## Source Unit

- PDF: page
- PPTX: slide
- DOCX / HTML / Markdown: semantic section

Workspace:

```text
sources/evidence/<DOC-ID>/
├─ state.json
├─ units.json
├─ evidence.jsonl
├─ synthesis.json
└─ representation.json
```

## Structure Scan

最初に全体構造を確認する。

- Title / TOC / Agenda
- Chapter / Heading
- Page / Slide boundary
- Speaker Notes
- Bullet / Table
- Figure / Screenshot / Graph / Caption
- Code / Equation
- Appendix
- Presenter / Project Context

Structure Scanの目的は「重要部分を選ぶ」ことではなく、**何が原資料に存在するかを把握して欠落を防ぐこと**。

## Source preservation map

各Source Unitについて、最低限次の状態を追跡する。

- `preserved`
- `normalized`
- `visual-preserved`
- `merged-with-adjacent`
- `omitted-with-reason`
- `unreadable`

`complete`は「読んだ」ではなく、**Unique semantic contentを保持したか確認済み**を意味する。

### Unique semantic content

以下は原則削除しない。

- 固有のBullet / Sub-bullet
- Feature / Tool / Protocol / Device list
- 初心者向けの説明例
- 実験の途中経過
- Before / After
- Alternative / Failed attempt
- Failure / Limitation
- 数値と条件
- Code / Equation
- Research Observation
- Production Anecdote
- Speaker Notes固有情報
- Figure固有情報
- Presenter / Project Context

## Allowed compression

Human Markdownを読みやすくするためのCompressionは**重複に限定**する。

許可:

- page number
- repeated footer / copyright
- blank page
- decorative-only page
- exact duplicate
- extraction artifact
- 完全同一Agenda / Titleの繰り返し

条件付き:

- Presenter Bio / 宣伝 / Appendixを短縮する場合は、Unique Factを残し、必要ならAppendixへ移動

禁止:

- `supporting / reference`だから削る
- Knowledge Clusterに入らないから削る
- 本文が長くなるから代表例だけ残す
- Figureにしたから本文を削る
- Evidenceに保存したからHuman Markdownから削る

## Evidence Ledger

EvidenceはSummary ListではなくPreservation Auditとして使う。

Canonical type:

`concept / requirement / constraint / architecture / pipeline / data / resource / algorithm / equation / code / decision / alternative / rejected-alternative / performance / quality / failure / artifact / edge-case / production-rule / workflow / validation / example / definition / reference`

Importance:

- `critical`
- `important`
- `supporting`
- `reference`

**Importanceは保持可否に影響しない。**
Supporting / ReferenceでもUnique FactならHuman Markdownへ残す。

Evidenceは特に:

- 数値照合
- Condition
- Failure
- Source range
- Figure provenance
- Omission理由

を追跡する。

## Drafting policy

### Canonical spine

原則Source順で書く。

隣接Slide / Pageは同一Topicならまとめてもよいが、固有情報を残し、説明順を壊さない。

### Preserve teaching progression

Sourceが:

```text
Background
→ Basic example
→ Problem
→ Algorithm A
→ Algorithm B
→ Visual comparison
→ Selection
→ Optimization
```

なら、その流れを保持する。

`Problem / Selected Algorithm / Result`だけへ圧縮してはいけない。

### Source terminology

API / class / function / variable / shader keyword / algorithm / product / protocol / GPU / command等のIdentifierはSource表記を維持する。

## Human Markdown structure

推奨構成:

```md
# 原資料Title

## 資料情報
- Session / Presenter / Project / Source

## この資料で分かること
- Navigation用の短いOverview

# 原資料に沿った本文
## 1. ...
### ...
Source内容を十分に保持

> 補足: Source-backed explanation

![再構成図](...)

...

# 理解補助・追加解説
## Decision Trail
## Architectureの読み解き
## Productionで持ち帰れる点
```

`この資料で分かること`はNavigationであり、本文の代替ではない。

## Representation Decision

`.ai/skills/representation-decision/SKILL.md`を適用する。

Representation Decisionの責務は:

> **Source Factを消すかではなく、Source Factをどう表現し、どんなVisualを追加するかを決めること。**

Figure数を先に決めない。

Source Figureに固有情報がある場合は、Original Figureまたは忠実な再構成で保持する。

さらに、図があるとかなり理解しやすい場合は新規Diagram / Chartを積極的に追加する。

## Figure policy

### Mandatory routing

`reconstructed-diagram` / `chart` / `supplemental visual` を生成する場合は、**必ず `.ai/skills/knowledge-figure-design/SKILL.md` を適用する。**

資料作成Skill自身が、その場で簡易SVGを手書きして採用することは禁止する。
既存Figureへskinだけを当てて現行Figure扱いにすることも禁止する。

必須フロー:

```text
Source Fact / Evidence
→ Representation Decision
→ Diagram Model
→ knowledge-figure-design
→ figure-review
→ Overflow / Readability Audit
→ Markdown integration
```

FIG Gateは次をすべて満たすまでCLOSEしてはいけない。

- Figure枚数固定禁止
- Visual判断は積極的
- Figureは本文の代替にしない
- SourceのMeaningful Figureを勝手に捨てない
- Original FigureがEvidenceとして重要ならOriginal優先
- 再構成時はSourceにないNode / Edge / Value / Causalityを追加しない
- 新規理解補助Figureは`理解補助のため再構成`と区別する
- 1枚が過密ならOverview / Detailへ分ける
- Diagram Typeが実layout grammarと一致
- `knowledge-figure-design generation: full-redesign-v2` を持つ
- 原則 `1600×900` canvas
- framed textに `data-fit="text"` / `data-box`
- strict geometry / textに `data-bounds="strict"`
- Chartのunit / hardware / resolution / quality / scene条件を混同しない
- 通常本文の実表示を13.5px未満へ縮小しない
- `.ai/skills/knowledge-figure-design/references/figure-review.md` を完了
- `python tools/check_knowledge_figure_overflow.py --fix` 実行
- `python tools/check_knowledge_figure_overflow.py` 再実行
- **overflow/readability issues = 0**
- GitHub Markdown縮小表示でtitle / focal / main flowを確認

Overflow解消のためにtiny textへ逃げない。wrap / layout / card size / Figure分割 / information reductionを優先する。

## Adaptive execution window

Tracking BatchとExecution Windowを分離する。

ただしSource-faithful化により1資料あたりの作業量は従来の要約型より増える。

目安:

- **Light: 3〜4資料**
- **Standard: 2〜3資料**
- **Heavy: 1〜2資料**
- **Extreme / 画像主体 / 巨大Speaker Notes: 1資料**

5資料は、短くText中心でSource-preservation QAを全件維持できる場合だけ。

資料数より品質を優先する。

### Complexity triage

- raw size
- page / slide count
- text layer quality
- Speaker Notes
- visual density
- Code / Equation / Table density
- Meaningful Source Figure count
- expected Markdown volume
- Source access stability

`>100 MB`はHeavy候補、`>300 MB`はExtreme候補だがsizeだけで決めない。

## 7 Gate

既存Trackingと互換のため7 Gateを維持するが、意味を次へ更新する。

| Gate | 新しい意味 |
|---|---|
| SRC | 原資料全体のStructure / Text / Visual / Notesを確認 |
| EVD | Evidence抽出 + Source Unit Preservation Map作成 |
| KCL | 追加解説用Knowledge Clusterを作る。Source本文の削減には使わない |
| REP | 表現方法・Source Figure保持・追加Visualを判定 |
| FIG | 必要なOriginal / Reconstructed / Supplemental Figureを用意し、再構成Visualは`knowledge-figure-design` + Figure Review + Overflow 0件まで完了 |
| NOTE | Source-faithful Bodyを完成し、その上に補足を追加 |
| QA | Source-to-Markdown差分、Omission、Figure Skill準拠、Catalog、Validation確認 |

## Procedure

1. Source取得。
2. MIME / 原本 / duplicate確認。
3. Complexity triage。
4. Target Markdown / Workspace決定。
5. Structure Scan。
6. Source Unit一覧作成。
7. 各UnitのText / Table / Code / Visual / Notesを確認。
8. Preservation Map更新。
9. Source順のMarkdown本体を逐次作成。
10. Unique list / example / numeric condition / failureが残っているか確認。
11. Evidence Ledger更新。
12. Supplementary Knowledge Cluster作成。
13. Representation Decision。
14. Meaningful Source Visualの保持方法決定。
15. `reconstructed-diagram` / `chart` / `supplemental visual`へ`knowledge-figure-design`を必須適用。
16. `figure-review.md` + Overflow / Readability Auditを完了しissues 0を確認。
17. Source-faithful BodyへFigureを追加。
18. 必要なら補足・解説を追加。
19. 全Source UnitのPreservation Status確認。
20. Source-to-Markdown Coverage Review。
21. Presentation Review。
22. Omission Review。
23. `source_scope` / `coverage_status`確定。
24. Markdown / images / Catalog更新。
25. Validation。
26. `work` → `main` PR。

## Finalization

`coverage_status: complete`には次が必要。

- 全Source Unit確認済み
- Unique semantic contentをHuman Markdownへ保持
- Source Figureの固有情報を保持
- Code / Equation / Table / Listを必要範囲で保持
- Speaker Notes固有情報を保持
- Omissionが許可対象か、理由付き
- `unreadable`な重要領域なし
- Source Hash一致
- Source-to-Markdown Review済み
- 全reconstructed-diagram / chart / supplemental visualが`knowledge-figure-design`通過済み
- Figure Review完了済み
- Overflow / Readability Audit = **0 issues**

**全ページを読んだだけではCompleteではない。**

## Acceptance

- 原資料を読む代替として十分な情報量がある
- Source構造・順序を追跡できる
- 具体例や途中説明が消えていない
- Feature List等を代表例へ縮めていない
- Decision / Failure / Performanceだけを抜いた要約記事になっていない
- Figureは増えているが本文は減っていない
- 追加解説とSource Factを区別している
- Evidence WorkspaceがHuman Markdownの代用品になっていない
- Source Unit Preservationを確認してからCompleteにしている
- 再構成Visualを資料作成Skillが独自簡易SVGとして生成していない
- FIG Gateが`knowledge-figure-design` / Figure Review / Overflow 0件を満たしている

**「短く理解しやすい」より「原資料の情報を失わず、Markdownで読みやすく再利用できる」を優先する。**
