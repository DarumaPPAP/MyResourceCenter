---
name: strengthen-markdown
description: English Originalを日本語Source-faithful contentへ再構築するためのBuild Skill。最終成果物はPortal HTMLであり、Markdownは必要時の中間表現としてのみ扱う。
---

# strengthen-markdown

## Required policy

最初に `.ai/skills/resource-center-governance/SKILL.md` を適用する。

このSkillはCanonical Originalを代替するMarkdownを作るためのSkillではない。Originalを読めない場合はBuildを完了扱いにしない。

## Purpose

English Originalを日本語で再利用可能にするためのContent Buildに限定する。Japanese OriginalにはDefault適用しない。Markdownを新しいSource of Truthにはしない。

```text
Canonical Google Drive English Original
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

- CatalogからCanonical Drive file ID / URLを解決できる
- Canonical Drive Original binaryを直接取得できる
- `sourceLanguage = en` をOriginal本文で確認済み

を必要とする。

Originalを取得できない場合:

```text
BLOCKED_ORIGINAL_UNREADABLE
```

とし、GitHub Legacy mirror、既存Markdown、Portal HTMLを入力OriginalとしてBuildを完了しない。

## Non-negotiable preservation contract

Originalに存在するUnique semantic contentを重要度を理由に削除してはいけない。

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

Originalのteaching progressionを基本維持する。隣接Slide / Pageをまとめてもよいが、固有情報や因果順を潰さない。

## Three build layers

1. Source-faithful content
2. Explanation
3. Visual

Visual生成時は `.ai/skills/knowledge-figure-design/SKILL.md` を必須適用する。Figureを追加したことを理由に本文を削らない。

## Preservation state

全Source Unitを最低限次で追跡する。

- `normalized`
- `merged-with-adjacent`
- `visual-preserved`
- `omitted-with-reason`
- `unreadable`

全Unit accountedでない状態をCompleteにしない。

## Build output

このSkill単体の成果物は日本語Content Model / intermediate text。最終Human成果物は `.ai/skills/portal-presentation-publish/SKILL.md` が生成するPortal HTML。

新規Documentでは `sources/markdown/` へのMarkdown保存を必須にしない。このSkill完了だけで `DONE_JAPANESE_PRESENTATION` にしない。

## Interpretation boundary

- Source-backed translation / normalization: 通常本文
- Multiple source rangesの統合: `再構成`
- AI interpretation: `解釈`
- Source不足の推定: `推測`
- External information: `外部補完`

## Acceptance

- Canonical Google Drive English Originalを直接参照している
- GitHub Legacy mirror /既存MarkdownだけからBuildしていない
- Source順・具体例・数値・Code・Notes・Visual factが保持されている
- Summary記事へ圧縮していない
- generated visualがknowledge-figure-designを通っている
- Markdownを正本扱いしていない
- 最終出力がPortal HTMLへ接続される
- GovernanceのCompletion Gateを短縮していない
