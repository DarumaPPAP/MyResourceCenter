# Progressive Knowledge Synthesis

## Goal

MyResourceCenterのDocument処理を

`Lossless Source Preservation + Progressive Synthesis + Representation Decision + Progressive Disclosure`

へ移行する。

## Pipeline

```text
Source
 ↓
Structure Scan
 ↓
Source Units
 ↓
Evidence Ledger + Checkpoint
 ↓
Progressive Synthesis
 ↓
Knowledge Clusters + Mutable Outline
 ↓
Representation Decision
 ├─ Prose
 ├─ Table
 ├─ Code
 ├─ Original Figure
 ├─ Reconstructed Diagram
 └─ Chart
 ↓
Human Knowledge Note
 ↓
Coverage Review + Presentation Review
 ↓
Finalization
 ↓ optional
Agent Knowledge Skill
```

## Why Representation Decision exists

「図を何枚作るか」をAIのその場の感覚へ任せると再現性がない。

固定枚数も不適切。

Representation Decisionは、各Critical / major Important Knowledge Clusterについて**最適な情報表現を明示的に比較して記録する工程**。

Figure数はその結果として決まる。

## Storage

```text
sources/evidence/<DOC-ID>/
├─ state.json
├─ units.json
├─ evidence.jsonl
├─ synthesis.json
└─ representation.json
```

## Human / QA boundary

Human Knowledge Note:
- overview
- explanation
- tables / code / figures
- interpretation boundary
- short information boundary

Evidence Workspace:
- full coverage state
- source units
- evidence ledger
- representation decisions
- finalization blockers
- internal QA

QA情報をHuman本文へ二重表示しない。

## Finalization

Coverage未完了でもDraft可。

Full Completeには:

- all Source Units resolved
- Critical Evidence integrated
- Critical Evidence represented in `representation.json`
- Visual Required Artifact present
- Source hash consistent
- Presentation Review complete

が必要。

## Compatibility

既存V1/V2は即時再生成不要。新規 / 全面再強化Documentから新Contractを使う。
