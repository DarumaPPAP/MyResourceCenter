---
name: register-document
description: PDF / PPTX等をMyResourceCenterへ登録する。最初にSource languageをJapanese / EnglishへRoutingし、日本語はOriginal-first、英語は日本語Source-faithful Rebuildとして処理する。
---

# register-document

## Purpose

Document登録の入口。

**すべての資料をMarkdownへ再生成してはいけない。**

最初に必ず `.ai/skills/document-language-routing/SKILL.md` を適用し、Sourceの主言語で処理を分ける。

```text
Document
  ↓
document-language-routing
  ├─ Japanese → Original-first registration
  └─ English  → Japanese Source-faithful Rebuild
```

## Canonical locations

- Japanese Original: `sources/Japanese/`
- English Original: `sources/English/`
- Englishから生成した日本語Note: `sources/markdown/`
- Generated figures: `sources/markdown/images/`
- Evidence: `sources/evidence/<DOC-ID>/`
- Original inventory: `catalog/originals.json`
- Document metadata: `catalog/documents.json`

既存Legacy pathはMigration指示があるまで一括移動しない。

## Intake

1. 対象Sourceを特定する。
2. MIME / file size / duplicate / source identityを確認する。
3. Source本文の主言語を判定する。
4. `document-language-routing`でRouteを確定する。
5. Routeに応じて必要な処理だけ行う。

ユーザーがGitHubへ直接追加したOriginal SourceをAIが勝手に移動・再圧縮・再エンコードしてはいけない。

---

# Route A — Japanese Original-first

## Goal

日本語で完成している資料は、**Original SourceそのものをHuman向け正本として使う。**

AIによるSource-faithful Markdown再生成はDefaultでは行わない。

## Procedure

1. SourceがJapanese routeであることを確認。
2. 新規Originalなら `sources/Japanese/` をCanonical placementとする。
3. Source identity / title / publisher / author / date / formatをCatalogへ登録。
4. Human向けにOriginalを直接開けるURL / repository pathを登録。
5. 検索用の短いDescription / Tag / Keywordを必要範囲で追加。
6. `catalog/originals.json` と必要なResource Catalogを同期。
7. Validation。
8. `DONE_ORIGINAL`。

## Japanese completion gates

```text
SRC → CAT → DONE_ORIGINAL
```

### SRC

- Original Source identity確認
- Source language確認
- file integrity / duplicate確認
- HumanがOriginalを直接閲覧できるか確認

### CAT

- Catalog metadata
- Source path / URL
- language = Japanese
- lifecycle = Original-first
- Portal / Human導線に必要なmetadata

## Do not generate by default

Japanese routeでは通常、以下を作らない。

- Source Unit Preservation Map
- 全文Source-faithful Markdown
- 再構築SVG
- Source-to-Markdown Coverage QA
- Evidence Workspaceの大規模展開

## Exception

ユーザーが明示的に「Markdown化」「再構築」「検索可能な派生Note作成」「別用途向けのKnowledge化」を依頼した場合のみDerived処理してよい。

その場合もOriginal Sourceが正本であり、Derived ArtifactはOriginalを置き換えない。

---

# Route B — English → Japanese Source-faithful Rebuild

## Goal

英語Originalを保持した上で、原資料の情報量・説明順・具体例・数値・Code・Equation・Visual・Speaker Notesを可能な限り保持した**日本語Markdown**を作る。

単なる講演要約へ圧縮しない。

## Required skills / protocol

- `.ai/skills/strengthen-markdown/SKILL.md`
- `.ai/skills/representation-decision/SKILL.md`
- visual生成時 `.ai/skills/knowledge-figure-design/SKILL.md`
- `docs/SOURCE_FAITHFUL_REBUILD_PROTOCOL.md`

## English completion gates

```text
SRC → MAP → TXT → VIS → NOTE → REP → QA → CAT
→ DONE_JAPANESE_REBUILD
```

### SRC

- English Originalを取得・特定
- 全体Structure / page / slide / notes有無を確認

### MAP

全Source Unitを次のいずれかへ割り当てる。

- `normalized`
- `merged-with-adjacent`
- `visual-preserved`
- `omitted-with-reason`
- `unreadable`

### TXT

以下のUnique semantic contentを保持する。

- Bullet / Sub-bullet
- Definition / Example
- Architecture / Pipeline
- Code / Equation
- Numeric condition
- Failure / Limitation
- Rejected Alternative
- Production anecdote
- Tool / Device / Feature list
- Speaker Notes固有情報

### VIS

Visual-only factを確認し、Original Figure / faithful reconstruction / proseの適切な形で保持する。

### NOTE

原資料のteaching orderを基本維持した日本語Markdownを `sources/markdown/` に生成する。

### REP

Representation DecisionはRetention Decisionではない。何を消すかではなく、Prose / Table / Code / Original Figure / Reconstructed Diagram / Chartのどれで提示するかを決める。

### QA

Source-to-Markdown差分、数値、条件、Code、Figure provenance、Omissionを検証する。

### CAT

Original / Derived Note / language / source relationをCatalogへ同期する。

## Figure policy

Reconstructed Diagram / Chart / Supplemental Visualを生成する場合は必ず `knowledge-figure-design` を適用する。

Original FigureがEvidenceとして優れている場合はOriginalを優先する。

Figureを作ったことを理由にSource本文を削らない。

## Source boundary

- Original Source = Primary Evidence / Source of Truth
- Japanese Markdown = Derived Human-readable Artifact
- Reconstructed Figure = Derived Presentation Artifact
- Generated Skill = Derived Agent Artifact

Derived ArtifactでOriginalを上書きしない。

---

## Git workflow

- permanent `work` branchを使用。
- `main`へ直接Document作業しない。
- 1 execution window = 1 PR `work → main`。
- Original fileの配置変更はユーザーの明示指示なしに行わない。

## Acceptance

- 最初にlanguage routingしている
- Japanese Sourceを無駄に再生成していない
- English Sourceは必要な場合に日本語Source-faithful Noteを生成している
- OriginalとDerivedの役割が明確
- Source language / path / relationがCatalogで追跡できる
- JapaneseはOriginalを直接開ける
- English rebuildはSource-faithful Gateを満たす
