---
name: representation-decision
description: Source-faithful Markdownで保持する情報を、Prose・Table・Code・Original Figure・Reconstructed Diagram・Chartのどの形で見せるか判定する。Retentionの可否ではなくPresentationを決めるSkill。
---

# representation-decision

## Purpose

このSkillは**何を残すかを選別するためのものではない。**

Source-faithful Markdownで保持すべきSource FactはUpstreamで確定済みとし、その情報を:

- prose
- table
- code
- original-figure
- reconstructed-diagram
- chart
- mixed

のどの形式で最も正確かつ分かりやすく提示するかを決める。

**Representation Decisionで低PriorityになったFactをHuman Markdownから削除してはいけない。**

## Core rule

Source Fact retentionとPresentationを分離する。

```text
Source Unit
  ↓
Preservation Map
  ↓ ここでRetention確定
Source-faithful Markdown Content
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

Knowledge Clusterは追加説明・Visual整理の単位として使うが、Source UnitをClusterへ圧縮して消す用途には使わない。

## Source Figure rule

SourceにMeaningful Figure / Screenshot / Graph / Diagramがある場合、まず保持方法を判定する。

### `original-figure`

次の場合はOriginal Figureを優先する。

- Screenshot自体がEvidence
- UI配置が重要
- Before / AfterのVisual差が重要
- Graph形状が重要
- Source固有の画像・写真・比較Visual
- 再構成すると情報が落ちるRiskがある

### `reconstructed-diagram`

次の場合に再構成する。

- Source FigureのTextが小さい / 読みにくい
- Source内の複数Slideで1つのPipelineを説明している
- Component / Flow / Memory / State等をMarkdown向けに整理すると理解が速い
- Source Factだけで安全に再構成できる

ただし、Original Figureにしかない固有情報を再構成図で落とす場合は不合格。

### `supplemental visual`

Sourceに存在しない新規Visualでも、Source Factを安全に統合でき、理解をかなり助ける場合は追加してよい。

これはSource Figureの代替ではなく追加資料。

## Candidate representations

### `prose`

- 説明
- 因果
- Context
- Trade-off
- Caveat
- Sourceの教育的な段階説明

### `table`

- List / Attributes
- Exact comparison
- Numeric condition
- Feature matrix
- Platform / Tool / Protocol一覧

**Source Listを代表例だけに減らしてTable化してはいけない。**

### `code`

- Code
- Pseudocode
- API / Command
- Data schema
- Algorithm syntax

### `original-figure`

Source VisualそのものがEvidence。

### `reconstructed-diagram`

- Architecture
- Pipeline
- Data Flow
- State
- Timeline
- Dependency
- Memory / Buffer
- Algorithm step
- Failure → Mitigation

### `chart`

- Performance
- Memory
- Trend
- Distribution
- Budget

### `mixed`

Source本文を残しながらTable / Figure / Codeを追加する。

今後は**mixedを積極的に使う。**
FigureがあるからProseを消すのではなく、Prose + Visualの二重経路にする。

## Visual adoption

Visual判断は緩めてよい。

次に該当し、Source Factだけで安全に作れる場合はVisualを積極的に検討する。

- Pipeline / Topology
- Timeline / Sequence
- Handoff
- Dependency
- State / Branch
- Data / Resource Flow
- Buffer / Memory / Layer
- Before / After
- Algorithm steps
- Rejected Alternative / Adopted Design
- Failure / Mitigation
- Numeric Budget / Performance / Memory
- Comparison

`図がないと理解不能`である必要はない。
`図があるとかなり理解しやすい`なら十分な採用理由。

## No fixed figure count

禁止:

- 3枚固定
- 5枚固定
- 章ごと1枚
- 20ページごと1枚
- 見栄えの最低枚数

結果として0枚でも10枚以上でもよい。

ただしSource-faithful conversionでは、**Meaningful Source Visualの保持**と**追加Visualの生成**は別カウントとして考える。

## Decision criteria

- `sourceFidelity`
- `comprehension`
- `precision`
- `structuralFidelity`
- `searchability`
- `reuse`
- `distortionRisk`

最優先は`sourceFidelity`。

Visualが綺麗でもSource Factを落とす場合は選ばない。

## `visualRequired`

`visualRequired: true`は、次のいずれか。

1. Source Visual自体が重要Evidenceで保持が必要
2. Critical / major Important contentで、Visualが理解を大きく助ける
3. Relation / Topology / Quantitative Patternが本質でVisualが最適

`visualRequired: true`でも、**本文を減らさない。**

## Preservation-aware decision record

推奨Output:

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
  "reason": "Sourceの段階説明は本文に保持し、Execution Model比較だけ図で補助する"
}
```

`visualRole`例:

- `source-original`
- `source-reconstructed`
- `supplemental`

## Knowledge Cluster boundary

Knowledge Cluster化するときも、Sourceの粒度を失わない。

例えばSourceに:

- Gravity
- Mass
- Mass=0
- PBD introduction
- Constraint correction

という5段階がある場合、`PBD Basics`というClusterへまとめること自体はよい。

ただしHuman Markdownでは5段階を残す。
Cluster Summary 1段落だけへ変換してはいけない。

## Review loop

次の場合はDecisionを更新する。

- Source Figureを再構成したら情報が落ちた
- Table化でList itemが消えた
- Diagramが因果を強く見せすぎた
- Figureが過密
- Source順のProseが必要だと判明
- Visualが追加説明として有効

## Integration

- `original-figure` → provenanceを保持
- `reconstructed-diagram` / `chart` → `knowledge-figure-design`
- `table` / `code` / `prose` → Source-faithful Bodyへ
- `mixed` → Proseを残したまま補助表現を追加

## Acceptance

- Representation DecisionがRetention Decisionになっていない
- Unique Source Factを候補選定で削除していない
- Source Listの項目数を勝手に減らしていない
- Source Figureの固有情報を保持している
- Supplemental FigureとSource Figureを区別している
- Visualを追加しても本文が薄くなっていない
- Sourceの教育的な段階説明がProse側に残っている
- Figure数を先決めしていない

**最適化対象は「情報量」ではなく「読みやすさと表現形式」。Source Factの量を削って最適化してはいけない。**
