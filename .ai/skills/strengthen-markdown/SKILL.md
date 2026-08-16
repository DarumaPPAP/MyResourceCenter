---
name: strengthen-markdown
description: English Original Sourceを、原資料の情報量・説明順・具体例・数値・図表を可能な限り保持した日本語Source-faithful Markdownへ変換し、必要な理解補助を追加する。Japanese Original-first routeでは通常使用しない。
---

# strengthen-markdown

## Applicability

このSkillを使う前に `.ai/skills/document-language-routing/SKILL.md` を確認する。

- **English Source**: Default対象。日本語Source-faithful Knowledge Noteを生成する。
- **Japanese Source**: Default対象外。Original SourceをそのままHuman向け正本として使う。
- Japanese Sourceでも、ユーザーが明示的にDerived Markdown / 再構築 / Knowledge化を依頼した場合のみ例外的に使用する。

## Purpose

English Originalを、単なるSummaryではなく**原資料を日本語で再利用できる高忠実度Derived Note**へ変換する。

基本方針:

**English Original → Source-faithful Japanese Markdown → Additive Explanation → Additive Visuals**

Original SourceがPrimary Evidenceであり、このSkillの成果物はDerived Artifact。

## Canonical output

- English Original: `sources/English/`
- Japanese Markdown: `sources/markdown/`
- Figures: `sources/markdown/images/`
- Evidence: `sources/evidence/<DOC-ID>/`

## Non-negotiable source preservation contract

原資料に存在するUnique semantic contentは原則、日本語Markdown側にも残す。

Importanceは削除可否には使わない。次だけに使う。

- 補足の深さ
- Figure優先度
- Table / Code / Diagram化
- QA重点箇所

### Preserve

- Chapter / Section / Slide heading
- Body / Bullet / Sub-bullet
- Definition / terminology
- Presenter / Project / Session context
- Architecture / Pipeline / Workflow
- Algorithmの段階説明
- Tutorial / beginner example
- Code / Pseudocode / API / Command
- Equation / Formula / Parameter
- Table / Comparison
- Performance / Memory / Quality値と条件
- Failure / Rejected Alternative / Limitation / Caveat
- 採用理由 / Trade-off
- Production case / anecdote
- Device / Tool / Middleware / Protocol / Feature list
- Speaker Notes固有情報
- Figure / Screenshot / Graph / Caption固有情報
- 技術的意味のあるQ&A / Annotation / Appendix

## Source order

原則としてSourceの章・page・slide順を日本語Markdownの背骨にする。

- 前後関係を逆転させない
- Problem → Explanation → Attempt → Resultを潰さない
- 複数Slideの具体例を1行Summaryへ畳まない
- 同Headingを統合しても各Unit固有情報を残す

AIによる再整理は追加の「読み解き」等として行い、Source-faithful Bodyを置換しない。

## Allowed normalization

情報を失わない範囲で許可:

- OCR / Text layer由来の不自然な改行修正
- paragraph / bullet / heading level整理
- tableのMarkdown化
- code fence化
- page number除去
- repeated footer / copyright整理
- exact duplicate整理
- blank / decorative-only page省略
- progressive revealの統合。ただし全revealed factsを保持

Unique Factが1つでもある場合は単なる重複扱いしない。

## Omission

通常省略可能:

- page number only
- repeated footer only
- exact duplicate only
- blank / decorative-only
- extraction artifact only

それ以外は `omitted-with-reason` が必要。

Evidence側に保存したことを理由にHuman Markdownから削除しない。

## Preservation Map

全Source Unitを以下のいずれかへ割り当てる。

- `normalized`
- `merged-with-adjacent`
- `visual-preserved`
- `omitted-with-reason`
- `unreadable`

`reviewed all pages`だけではCompleteではない。

## Three layers

### 1. Source-faithful Japanese Layer

原資料の意味・順序・具体例・数値を保持した日本語本文。

### 2. Explanation Layer

必要な箇所だけSource-backedな補足を追加。

表示例:

- `補足`
- `読み解き`
- `設計上の意味`
- `この比較から分かること`

Source FactとAI解釈を混ぜない。

### 3. Visual Layer

Original Figure / Reconstructed Diagram / Chart。

Figureは本文を削る理由にならない。

## Figures

`.ai/skills/representation-decision/SKILL.md` を適用する。

Original FigureがEvidenceとして優れる場合はOriginalを優先する。

`reconstructed-diagram` / `chart` / `supplemental visual` を生成する場合は必ず `.ai/skills/knowledge-figure-design/SKILL.md` を適用する。

```text
Source Fact / Evidence
→ representation-decision
→ Diagram Model
→ knowledge-figure-design
→ Figure Review
→ Overflow / Readability Audit
→ Markdown integration
```

再構成VisualへSourceにないNode / Edge / Value / Causalityを追加しない。

## Interpretation boundary

- Source Fact: 通常本文
- Sourceを読みやすく日本語化: `再記述`
- Source複数箇所の統合: `再構成`
- AIによる意味づけ: `解釈`
- Source不足の推定: `推測`
- 外部情報: `外部補完`

`解釈 / 推測 / 外部補完`でSource内容を上書きしない。

## Required gates

このSkillを使うEnglish Rebuildは:

```text
SRC → MAP → TXT → VIS → NOTE → REP → QA → CAT
→ DONE_JAPANESE_REBUILD
```

詳細は `docs/SOURCE_FAITHFUL_REBUILD_PROTOCOL.md` を正本とする。

## Anti-summary acceptance

Publish禁止:

- 主要Topicだけを抜いたSummary
- Unique Bullet / Example / Feature List / Failure Caseが大量に消えている
- Source順の教育的説明が大幅圧縮されている
- Figureを作った代わりに本文を削っている
- Presenter / Project Contextを一律削除
- 数値だけ残して比較・失敗・理由を消している
- Figure Reviewに未解決issueがある
- Original Sourceへ辿れない

## Japanese Source exception

Japanese OriginalにこのSkillを適用する場合は、成果物へ必ずDerivedであることを明示し、Original Sourceを正本として残す。

日本語Sourceを「より綺麗なMarkdownへ変換する」だけの目的で自動実行しない。

## Acceptance

- English SourceだけがDefault Rebuild対象
- Japanese Original-firstを侵害していない
- Original Sourceが最上位Evidence
- English SourceのUnique semantic contentを日本語Noteへ保持
- Source / Derived relationshipが追跡可能
- Source-faithful ProtocolのGateを満たす
