---
name: representation-decision
description: Evidence / Knowledge Clusterごとに、Prose・Table・Code・Original Figure・Reconstructed Diagram・Chartの最適表現を判定する。
---

# representation-decision

## Purpose

MyResourceCenterのHuman Knowledge Noteを作る前に、**何を文章で説明し、何を表・Code・原図・再構成図・Chartにするか**をEvidenceベースで決める。

Figure枚数を先に決めてはいけない。
「3枚作る」「長い資料だから5枚」などの固定数はDecisionではない。

正しい順序は:

```text
Evidence
  ↓
Knowledge Cluster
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
Presentation Layer
```

## Core rule

**すべてのCritical Knowledge Clusterと、Presentation上重要なImportant Clusterについて一度Representation Decisionを行う。**

「図が必要そう」と後から気分で足すのではなく、Evidenceから作ったKnowledge Cluster単位で最適表現を比較する。

## Knowledge Cluster

Source page / slide単位ではなく、意味のまとまりでCluster化する。

例:

- `120fps達成Timeline`
- `OK / Safe / NG / Hitch閾値`
- `QA → Engine → Owner → QAのhandoff`
- `GPU Frame Budget`
- `Dependency-driven Job System`
- `SpinLock Backoff`
- `Content Quality Knob`

複数Evidenceが1 Clusterを支えてよい。

## Candidate representations

### `prose`
因果、背景、Trade-off、微妙な条件、解釈を説明するとき。

### `table`
正確な値・属性・比較をLookupしやすくするとき。
Relation / Flow / Time軸が本質ならTableへ押し込まない。

### `code`
Algorithm syntax、API contract、実装パターンそのものが情報のとき。

### `original-figure`
Screenshot、Visual comparison、Graph形状、UI、元画像そのものがEvidenceで、再構成すると意味を失うとき。

### `reconstructed-diagram`
Component関係、Flow、State、Timeline、Ownership、Data movement等、**関係構造**が本質のとき。

### `chart`
数値のTrend、Distribution、Category差、Threshold、Correlation等、**数値パターン**が本質のとき。

### `mixed`
1表現では不足するとき。Primary representationを必ず1つ決める。

## Decision criteria

候補ごとに `1..5` で比較する。Score自体が真理ではなく、**判断を再現可能にするための記録**。

- `comprehension`: 読者が素早く理解できるか
- `structuralFidelity`: Relation / Time / Quantityの構造を正しく保てるか
- `precision`: Source Factを歪めず保持できるか
- `reuse`: 後から参照・比較しやすいか
- `distortionRisk`: 誤読・過剰単純化のRisk。高いほど悪い

`candidateScores` は上記を総合した1..5の相対Scoreとして保存してよい。重要なのは `reason` を残すこと。

## Strong visual signals

以下はVisual Candidateを必ず検討する。

- time-ordered milestones
- multi-actor handoff
- component topology / pipeline
- state transition / decision branching
- data / resource flow
- hierarchy / containment
- dependency graph
- numeric budget allocation
- threshold / distribution / trend
- spatial or visual comparison

ただし「検討する」=「生成する」ではない。Table / Code / Original Figureの方が良ければそちらを選ぶ。

## `visualRequired`

次を満たす場合 `visualRequired: true` を基本とする。

1. ClusterがCriticalまたはPresentation上の主要Importantである。
2. 情報の本質がRelation / Time / Topology / Handoff / Quantitative Patternにある。
3. Prose / Tableのみでは関係を頭の中で再構築する必要がある。
4. Source Factだけで安全にVisual Modelを構成できる。

`visualRequired: true` の場合、Finalization前に`artifact`が必要。
生成不能なら理由を記録して`status: blocked`にし、Completeを装わない。

## No fixed figure count

禁止:

- 3枚固定
- 章ごと1枚
- 20ページごと1枚
- 見栄えのための最低枚数
- Source Figure数に合わせた枚数

結果として0枚でも12枚でもよい。
**枚数はRepresentation Decisionの結果であって入力条件ではない。**

## Output

Workspaceへ保存する。

```text
sources/evidence/<DOC-ID>/representation.json
```

最小例:

```json
{
  "schemaVersion": "1.0.0",
  "documentId": "DOC-...",
  "status": "complete",
  "decisions": [
    {
      "id": "REP-001",
      "topic": "optimization-operation-loop",
      "importance": "critical",
      "evidenceIds": ["E000011", "E000012"],
      "informationShape": "multi-actor-handoff",
      "candidateScores": {
        "prose": 2,
        "table": 3,
        "reconstructed-diagram": 5
      },
      "bestRepresentation": "reconstructed-diagram",
      "visualRequired": true,
      "diagramType": "Swimlane",
      "artifact": "sources/markdown/images/example_ja.svg",
      "reason": "責任境界とhandoff順序が本質で、文章だけでは再構築コストが高い"
    }
  ]
}
```

## Review loop

Representation Decisionは一度決めたら固定ではない。

- 新EvidenceでClusterが変わった
- Outlineが変わった
- Diagramが過密になった
- Tableの方が正確と判明した
- Original Figureの方がSource Fidelityが高い

場合はDecisionを更新する。

## Integration

- `reconstructed-diagram` / `chart` → `knowledge-figure-design`
- `original-figure` → Source provenanceを保持して利用
- `table` / `code` / `prose` → Human Noteへ直接統合
- `mixed` → Primaryを中心に補助表現を追加

## Acceptance

- Critical Evidenceが少なくとも1つのRepresentation Decisionに含まれる。
- `visualRequired: true`なのにArtifactが無い状態でFinalizeしない。
- Figure枚数を先に決めていない。
- Figureを作らなかった主要Clusterにも理由がある。
- `knowledge-figure-design`はCandidate選定ではなく、選定済みVisualを高品質に実装する。
