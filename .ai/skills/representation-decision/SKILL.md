---
name: representation-decision
description: Evidence / Knowledge Clusterごとに、Prose・Table・Code・Original Figure・Reconstructed Diagram・Chartの最適表現を判定する。理解補助として有効なVisualは従来より積極的に採用する。
---

# representation-decision

## Purpose

MyResourceCenterのHuman Knowledge Noteを作る前に、**何を文章で説明し、何を表・Code・原図・再構成図・Chartにするか**をEvidenceベースで決める。

Figure枚数を先に決めてはいけない。
「3枚作る」「長い資料だから5枚」などの固定数はDecisionではない。

ただし、**図が無ければ理解不能な場合だけをVisual Candidateにしてはいけない。**
Source Factだけで安全に構成でき、図があることで理解速度・全体把握・比較可能性が明確に上がるなら、文章だけでも説明可能なClusterでもVisualを積極的に採用する。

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

今後はVisual採用側へ判断を少し広げる。

- `prose`だけで説明可能でも、読者が関係・順序・比較を頭の中で再構築するならVisualを優先候補にする。
- `reconstructed-diagram` / `chart`が`prose`と同等程度にSource Fidelityを保ち、理解速度が上がるなら`mixed`を積極的に選ぶ。
- **図を採用したことを理由に本文説明を削らない。** Figureは本文の代替ではなく補助表現とする。
- Sourceに十分なFactが無い場合は、見栄えのためにVisualを作らない。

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
Component関係、Flow、State、Timeline、Ownership、Data movement、Memory / Buffer構造等、**関係構造**が本質のとき。

### `chart`
数値のTrend、Distribution、Category差、Threshold、Correlation、Budget内訳等、**数値パターン**が本質のとき。

### `mixed`
文章だけでも説明できるがVisualが理解速度を上げる場合、または1表現では不足するとき。Primary representationを必ず1つ決める。

## Decision criteria

候補ごとに `1..5` で比較する。Score自体が真理ではなく、**判断を再現可能にするための記録**。

- `comprehension`: 読者が素早く理解できるか
- `structuralFidelity`: Relation / Time / Quantityの構造を正しく保てるか
- `precision`: Source Factを歪めず保持できるか
- `reuse`: 後から参照・比較しやすいか
- `distortionRisk`: 誤読・過剰単純化のRisk。高いほど悪い

`candidateScores` は上記を総合した1..5の相対Scoreとして保存してよい。重要なのは `reason` を残すこと。

### Visual-friendly tie break

次をすべて満たす場合、従来よりVisual側へ倒してよい。

1. VisualとProseのSource Fidelityが同等。
2. Visualが関係・順序・比較・量を一目で把握しやすくする。
3. Source Factだけで安全にDiagram Modelを作れる。
4. 本文を削らず補助表現として置ける。

この条件では`prose`単独ではなく`mixed` + `reconstructed-diagram` / `chart`を優先する。

## Strong visual signals

以下はVisual Candidateを**必ず**検討する。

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
- buffer / memory / layer structure
- before / after
- rejected alternative → adopted design
- multi-stage algorithm
- performance / memory breakdown
- failure → mitigation flow

以前ならProseだけで済ませていた場合でも、上記に該当しVisualが理解補助になるなら積極的に採用する。

## `visualRequired`

`visualRequired`は「図が無ければ文章が成立しない」という意味に限定しない。
**Publish時にVisualを用意する価値が十分高いCluster**にも使う。

次を満たす場合 `visualRequired: true` を基本とする。

1. ClusterがCriticalまたはPresentation上の主要Importantである。
2. 情報の本質がRelation / Time / Topology / Handoff / Quantitative Pattern / Spatial Structure / Comparisonにある。
3. Prose / Tableのみでは読者側の再構築コストが高い、またはVisualで理解速度が明確に上がる。
4. Source Factだけで安全にVisual Modelを構成できる。

さらに、Critical ClusterでVisualが理解をかなり助ける場合は、Proseでも説明可能という理由だけで`visualRequired: false`にしない。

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

ただし今後はVisual Candidate判定を広げるため、結果として従来よりFigure数が増えることは正常であり、望ましい。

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
        "prose": 3,
        "table": 3,
        "reconstructed-diagram": 5
      },
      "bestRepresentation": "mixed",
      "visualRequired": true,
      "diagramType": "Swimlane",
      "artifact": "sources/markdown/images/example_ja.svg",
      "reason": "本文で因果を説明しつつ、責任境界とhandoff順序は図で把握した方が速い"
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
- Proseだけでは読者の再構築コストが高いと判明した

場合はDecisionを更新する。

## Integration

- `reconstructed-diagram` / `chart` → `knowledge-figure-design`
- `original-figure` → Source provenanceを保持して利用
- `table` / `code` / `prose` → Human Noteへ直接統合
- `mixed` → 本文を残したままPrimary Visualを補助表現として追加

## Acceptance

- Critical Evidenceが少なくとも1つのRepresentation Decisionに含まれる。
- `visualRequired: true`なのにArtifactが無い状態でFinalizeしない。
- Figure枚数を先に決めていない。
- Figureを作らなかった主要Clusterにも理由がある。
- Visualが理解をかなり助けるCritical ClusterをProseだけで安易に処理していない。
- Figureを追加した代わりに本文が薄くなっていない。
- `knowledge-figure-design`はCandidate選定ではなく、選定済みVisualを高品質に実装する。
