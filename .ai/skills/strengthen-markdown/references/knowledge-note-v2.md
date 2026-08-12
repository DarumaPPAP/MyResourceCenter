# Knowledge Note V2 — Progressive Synthesis + Representation Contract

## Goal

Knowledge Note V2は講演要約でもSource transcriptionでもない。

**Source FactをEvidenceとして失わず、理解・再構成し、各Knowledgeに最適な表現を選んだHuman Knowledge Document**を作る。

中心原則:

> Lossless Source Preservation + Progressive Synthesis + Representation Decision

## Core principles

1. Source FidelityはEvidence / Source Unitで保証する。
2. CoverageはWriting GateではなくFinalization Gate。
3. Provisional hypothesis / Mutable outline / Partial draftを許可する。
4. Source / Knowledge / Presentation Layerを分離する。
5. Decision trail / Failure / Performance条件を失わない。
6. Figure数・Heading数・文字数を先に決めない。
7. Critical Knowledge ClusterはRepresentation Decisionを持つ。
8. Human本文から内部QAを分離する。

## Required metadata

```md
<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
source_format: PDF | PPTX | ...
source_scope: full | partial
coverage_status: complete | partial
language: ja
-->
```

## Human-facing required sections

最低限:

- `## この資料で分かること`
- Sourceに応じた本論
- `## 情報境界`

`原資料カバレッジ`や`Knowledge Notes — 検証チェック`はHuman本文の必須Sectionではない。

Coverage / Evidence / Representation / Finalizationの詳細は `sources/evidence/<DOC-ID>/` を正本とする。

## Recommended sections

Sourceに応じて選ぶ。固定テンプレートではない。

- 背景 / Requirements
- Architecture / Pipeline
- Data / Resource
- Algorithm / Implementation
- Alternatives / Decisions
- Performance / Quality
- Failure / Constraint
- Production operation
- Validation / Reproduction
- Interpretation
- Information boundary

## Representation contract

Knowledge Clusterごとに次からPrimary representationを選ぶ。

- prose
- table
- code
- original-figure
- reconstructed-diagram
- chart
- mixed

選定は `.ai/skills/representation-decision/SKILL.md` に従い `representation.json` へ記録する。

### Visual Required

Critical / major Important Clusterで、情報の本質がRelation / Time / Topology / Handoff / Dependency / Quantitative Patternにある場合、Visual Candidateを必ず評価する。

Visualの方が速く正確なら`visualRequired: true`。

`visualRequired: true`のCritical ClusterをArtifact無しでCompleteにしない。

## Human presentation

Human本文は以下を優先する。

- 重要度が最初に分かる。
- Relationが必要ならDiagram。
- Exact comparisonはTable。
- Algorithm syntaxはCode。
- Numeric patternはChart。
- 元像自体がEvidenceならOriginal Figure。
- Nuance / ReasoningはProse。

1つの表現ですべてを説明しようとしない。

## Evidence importance

- critical: Human Noteで意味を保持
- important: 通常統合
- supporting: 簡潔化可
- reference: Evidence-only可

## Quality model

- Source Fidelity
- Information Structure
- Technical Depth
- Explanation Quality
- Decision Clarity
- Representation Fitness
- Navigation

文字数 / Heading数 / Figure枚数はDiagnostic Signalにはなり得るがQualityそのものではない。

## Completion definition

Complete V2:

1. Source scope / coverage statusが正確。
2. Critical Factが失われていない。
3. Decision / Failure / Performance条件が追える。
4. Source順に拘束されずHuman向けに再構成。
5. Critical ClusterのRepresentation Decisionが完了。
6. Visual Required Artifactが生成済み。
7. Sourceにない一般論・因果で水増ししていない。
8. Coverage ReviewとPresentation Reviewを通過。
