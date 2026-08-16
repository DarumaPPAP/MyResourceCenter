---
name: representation-decision
description: English Sourceから日本語Derived Noteを作る際に、保持済みSource FactをProse・Table・Code・Original Figure・Reconstructed Diagram・Chartのどの形で提示するか決める。Japanese Original-first routeでは通常使用しない。
---

# representation-decision

## Applicability

最初に `.ai/skills/document-language-routing/SKILL.md` のRouteを確認する。

- **Japanese / Original-first**: 通常このSkillを適用しない。Original SourceをそのままHuman向け正本として使う。
- **English / Japanese Rebuild**: このSkillを適用する。
- Japanese Sourceでもユーザーが明示的にDerived Markdown / Figure作成を依頼した場合のみ例外的に使用可。

## Purpose

このSkillは**何を残すかを選別するためのものではない。**

English Source-faithful Rebuildで保持すべきSource FactはUpstreamで確定済みとし、その情報を:

- prose
- table
- code
- original-figure
- reconstructed-diagram
- chart
- mixed

のどの形式で最も正確かつ分かりやすく提示するかを決める。

**Representation Decisionで低PriorityになったFactをDerived Markdownから削除してはいけない。**

## Core rule

```text
English Original Source
  ↓
Preservation Map
  ↓
Japanese Source-faithful Content
  ↓
Representation Decision
  ├─ prose
  ├─ table
  ├─ code
  ├─ original-figure
  ├─ reconstructed-diagram
  ├─ chart
  └─ mixed
  ↓
Presentation Enhancement
```

RetentionとPresentationを分離する。

## Source Figure rule

### `original-figure`

次の場合はOriginal Figureを優先する。

- Screenshot自体がEvidence
- UI配置が重要
- Before / AfterのVisual差が重要
- Graph形状が重要
- Source固有の画像・写真・比較Visual
- 再構成すると情報が落ちるRiskがある

### `reconstructed-diagram`

次の場合に再構成を検討する。

- Source FigureのTextが小さい / 読みにくい
- 複数Slideで1つのPipelineを説明している
- Component / Flow / Memory / Stateを日本語で整理すると理解が速い
- Source Factだけで安全に再構成できる

Original Figureにしかない固有情報を落とす場合は不合格。

### `supplemental visual`

Sourceに存在しないVisualでも、Source Factを安全に統合でき理解をかなり助ける場合は追加可。

Source Figureの代替ではなく追加資料。

## Candidate representations

### prose
説明、因果、Context、Trade-off、Caveat、Sourceの教育的な段階説明。

### table
List、Attributes、Exact comparison、Numeric condition、Feature matrix、Platform / Tool / Protocol一覧。

Source Listを代表例だけへ減らしてTable化しない。

### code
Code、Pseudocode、API / Command、Data schema、Algorithm syntax。

### original-figure
Source VisualそのものがEvidence。

### reconstructed-diagram
Architecture、Pipeline、Data Flow、State、Timeline、Dependency、Memory / Buffer、Algorithm step、Failure → Mitigation。

### chart
Performance、Memory、Trend、Distribution、Budget。

### mixed
Source本文を残しながらTable / Figure / Codeを追加する。

**mixedを積極的に使う。** FigureがあるからProseを消さない。

## No fixed figure count

禁止:

- 3枚固定
- 5枚固定
- 章ごと1枚
- 20ページごと1枚
- 見栄えの最低枚数

Meaningful Source Visualの保持とSupplemental Visual生成は別物として扱う。

## Decision criteria

- `sourceFidelity`
- `comprehension`
- `precision`
- `structuralFidelity`
- `searchability`
- `reuse`
- `distortionRisk`

最優先は`sourceFidelity`。

## Decision record

推奨:

```json
{
  "id": "REP-001",
  "topic": "solver-comparison",
  "sourceRanges": ["slides 43-52"],
  "sourcePreservation": "prose+table",
  "bestRepresentation": "mixed",
  "visualRequired": true,
  "visualRole": "supplemental",
  "artifact": "sources/markdown/images/example_ja.svg",
  "reason": "Sourceの段階説明は本文に保持し、比較だけ図で補助する"
}
```

`visualRole`:

- `source-original`
- `source-reconstructed`
- `supplemental`

## Integration

- `original-figure` → provenanceを保持
- `reconstructed-diagram` / `chart` → `.ai/skills/knowledge-figure-design/SKILL.md`
- `table` / `code` / `prose` → Source-faithful Bodyへ
- `mixed` → Proseを残したまま補助表現を追加

## Acceptance

- Japanese Original-first routeへ不要なFigure再生成を要求していない
- Representation DecisionがRetention Decisionになっていない
- Unique Source Factを候補選定で削除していない
- Source Listを勝手に減らしていない
- Source Figureの固有情報を保持している
- Supplemental FigureとSource Figureを区別している
- Visualを追加しても本文が薄くなっていない
- Figure数を先決めしていない

**最適化対象は情報量ではなく、English Sourceを日本語Derived Noteとしてどう正確に見せるか。**
