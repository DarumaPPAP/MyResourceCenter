---
name: representation-decision
description: English Originalを日本語Portal HTMLへ再構築するとき、保持済みSource FactをProse・Table・Code・Original Figure・Reconstructed Diagram・Chart・Mixedのどれで提示するか決める。Retentionの可否は決めない。
---

# representation-decision

## Required policy

最初に `.ai/skills/resource-center-governance/SKILL.md` を適用する。

このSkillはCanonical Storage / Language Routing / Completion Gateを変更しない。

## Purpose

このSkillは**何を残すかを選別しない。**

English Originalから保持すべきSource FactはUpstreamで確定済みとし、Portal HTMLで最も正確かつ読みやすいPresentationを決める。

Original binaryを直接確認できていない状態では、Derived Artifactだけを根拠に新しいSource Factを確定しない。

## Candidate representations

- `prose`
- `table`
- `code`
- `original-figure`
- `reconstructed-diagram`
- `chart`
- `mixed`

## Core rule

```text
Original Source Unit
  ↓
Preservation Map
  ↓ retention確定
Japanese Source-faithful Content
  ↓
Representation Decision
  ↓
Portal HTML Presentation
```

Representation Decisionで低PriorityになったFactを消してはいけない。

## Original Figure

次は `original-figure` を優先する。

- Screenshot自体がEvidence
- UI配置が重要
- Before / AfterのVisual差が重要
- Graph形状が重要
- 写真 / render result / comparison visualが重要
- 再構成すると情報欠落Riskが高い

## Reconstructed / Supplemental Visual

次の場合は生成を検討する。

- Original Figureの文字が小さく日本語化が必要
- 複数Slideで一つのPipeline / Flowを説明している
- Architecture / Sequence / State / Memory / Buffer等を日本語で整理すると理解が速い
- Source Factだけで安全に再構成できる

生成する場合は必ず `.ai/skills/knowledge-figure-design/SKILL.md` を適用する。

## Prose

- 説明
- 因果
- Context
- Trade-off
- Caveat
- Sourceの教育的な段階説明

## Table

- List / Attributes
- Exact comparison
- Numeric condition
- Feature matrix
- Platform / Tool / Protocol一覧

Source Listを代表例だけに減らしてはいけない。

## Code

- Source Code
- Pseudocode
- API / Command
- Data schema
- Algorithm syntax

## Mixed

HTMLではMixedを積極的に使ってよい。

FigureがあるからProseを消すのではなく、Source本文 + Visual / Table / Codeの複数経路で理解できるようにする。

## Decision criteria

優先順:

1. `sourceFidelity`
2. `precision`
3. `comprehension`
4. `structuralFidelity`
5. `readability`
6. `reuse`
7. `distortionRisk`

## Completion boundary

Representation Decisionが完了してもEnglish routeはCompleteではない。

```text
REP complete
→ HTML
→ QA
→ DEPLOY
→ CAT
→ DONE_JAPANESE_PRESENTATION
```

## Acceptance

- Retention Decisionになっていない
- Unique Source Factを削除していない
- Original Figureの固有情報を保持している
- generated visualはknowledge-figure-designへRoutingしている
- Sourceの教育的な段階説明がProse側に残る
- 最終RepresentationがPortal HTMLで読める形になっている
- GovernanceのOriginal / Routing / Completion契約を上書きしていない
