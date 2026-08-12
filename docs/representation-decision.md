# Representation Decision

## Principle

Figure枚数は入力条件ではない。

Document処理では各Critical / major Important Knowledge Clusterに対し、情報の形に応じて最適なRepresentationを選ぶ。

```text
Evidence
 ↓
Knowledge Cluster
 ↓
Representation Decision
 ├─ Prose
 ├─ Table
 ├─ Code
 ├─ Original Figure
 ├─ Reconstructed Diagram
 ├─ Chart
 └─ Mixed
 ↓
Presentation Layer
```

## Why

`3枚作る`、`章ごと1枚`、`長い資料だから5枚`のような固定数は、Sourceの情報構造と無関係。

同じ169ページでも、Architecture主体ならDiagramが多くなり、API Reference主体ならCode/Tableが多くなる。

したがって枚数はRepresentation Decisionの**結果**でなければならない。

## Gate

新schemaのFull Documentでは:

- Critical EvidenceにRepresentation Decisionが必要。
- Visual Required DecisionにはArtifactが必要。
- ArtifactはHuman Markdownへ配置する。
- Visualにしなかった主要Clusterにも理由を残す。

詳細Contractは `.ai/skills/representation-decision/SKILL.md`。
