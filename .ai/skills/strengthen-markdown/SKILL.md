---
name: strengthen-markdown
description: English Originalを日本語Source-faithful contentへ再構築するためのBuild Skill。最終成果物はPortal HTMLであり、Markdownは必要時の中間表現としてのみ扱う。
---

# strengthen-markdown

## Required policy

最初に `.ai/skills/resource-center-governance/SKILL.md` を適用する。

このSkillはOriginal binaryを代替するMarkdownを作るためのSkillではない。Originalを読めない場合はBuildを完了扱いにしない。

## Purpose

このSkillは**English Originalを日本語で再利用可能にするためのContent Build**に限定する。

Japanese OriginalにはDefault適用しない。

また、Markdownを新しいSource of Truthにはしない。

```text
sources/Original/<english-original> actual binary
        ↓
Source-faithful Japanese content
        ↓
Representation / Visual build
        ↓
Portal HTML
```

Markdownを使用する場合はBuild Intermediateであり、Originalの代替ではない。

## Source availability gate

開始前に:

- Original binaryを直接取得できる
- `sourceLanguage = en` をOriginal本文で確認済み

を必要とする。

LFS pointerしか取得できない場合:

```text
BLOCKED_ORIGINAL_UNREADABLE
```

とし、既存MarkdownやPortal HTMLを入力OriginalとしてBuildを完了しない。

## Non-negotiable preservation contract

Originalに存在するUnique semantic contentを、重要度を理由に削除してはいけない。

原則保持:

- Chapter / Section / Slide heading
- Body / Bullet / Sub-bullet
- Definition / terminology
- Presenter / Project / Session context
- Architecture / Pipeline / Workflow
- Algorithm step
- Tutorial / beginner example
- Code / Pseudocode / API / Command
- Equation / Formula / Parameter
- Table / Comparison
- Performance / Memory / Quality values and conditions
- Failure / Rejected Alternative / Limitation / Caveat
- Production case / anecdote
- Device / Tool / Middleware / Protocol / Feature list
- Speaker Notes固有情報
- Figure / Screenshot / Graph / Caption固有情報

## Source order

Originalのteaching progressionを基本維持する。

隣接Slide / Pageをまとめてもよいが、固有情報や因果順を潰さない。

```text
Background
→ Example
→ Problem
→ Attempt
→ Alternative
→ Comparison
→ Selection
→ Optimization
```

を `Problem / Answer / Result` の要約へ圧縮しない。

## Three build layers

### 1. Source-faithful content

Original内容を日本語で高忠実度に再構築する。

### 2. Explanation

Sourceが支える範囲で理解補助を追加してよい。

Source FactとAI解釈を混ぜない。

### 3. Visual

Original Figure / Reconstructed Diagram / Chart / Supplemental Visualを使う。

Visual生成時は `.ai/skills/knowledge-figure-design/SKILL.md` を必須適用する。

Figureを追加したことを理由に本文を削らない。

## Allowed normalization

- text-layer由来の不自然な改行修正
- 見出しLevel整理
- Table化
- Code fence化
- repeated footer / page number / exact duplicate整理
- progressive revealの統合（全fact保持が条件）

Unique factを持つSlide / Pageを重複扱いしない。

## Preservation state

全Source Unitを最低限次で追跡する。

- `normalized`
- `merged-with-adjacent`
- `visual-preserved`
- `omitted-with-reason`
- `unreadable`

全Unit accountedでない状態をCompleteにしない。

## Figure generation

`reconstructed-diagram` / `chart` / `supplemental visual` は必ず:

```text
Original Fact
→ Representation Decision
→ Diagram Model
→ knowledge-figure-design
→ figure-review
→ overflow / readability audit
→ HTML integration
```

を通す。

Original FigureがEvidenceとして最良ならOriginalを優先する。

## Build output

このSkill単体の成果物は**日本語Content Model / intermediate text**。

最終Human成果物は `.ai/skills/portal-presentation-publish/SKILL.md` が生成するPortal HTML。

新規Documentでは `sources/markdown/` へのMarkdown保存を必須にしない。

このSkill完了だけで `DONE_JAPANESE_PRESENTATION` にしない。

## Interpretation boundary

- Source-backed translation / normalization: 通常本文
- Multiple source rangesの統合: `再構成`
- AI interpretation: `解釈`
- Source不足の推定: `推測`
- External information: `外部補完`

Originalにない補完をSource Factとして混ぜない。

## Acceptance

- English Original binaryを直接参照している
- LFS pointer /既存MarkdownだけからBuildしていない
- Source順・具体例・数値・Code・Notes・Visual factが保持されている
- Summary記事へ圧縮していない
- generated visualがknowledge-figure-designを通っている
- Markdownを正本扱いしていない
- 最終出力がPortal HTMLへ接続される
- GovernanceのCompletion Gateを短縮していない
