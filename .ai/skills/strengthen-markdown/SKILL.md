# strengthen-markdown

## Purpose

文字起こし / 翻訳 / 講演要約を、Source Factを失わず、人間が理解しやすいKnowledge Noteへ強化する。

**Lossless Source Preservation + Progressive Synthesis + Representation Decision** を基本とする。

## Output marker

```md
<!-- KNOWLEDGE_ENHANCED_V2 -->
```

## Three layers

### Source Layer
Fact / Source range / number / Code / Figure / Decision / Failure。

### Knowledge Layer
Concept / Relationship / Cause / Trade-off / Decision trail。

### Presentation Layer
Prose / Table / Code / Original Figure / Diagram / Chartを最適配置する。

Source Fidelityと本文量を同一視しない。

## Source Coverage

Coverage / Evidence LedgerはQAであってWriting Gateではない。

- Coverage完成前でもProvisional Draft可。
- 新EvidenceでOutline / Draftを変更してよい。
- Complete publish前にはCoverage Review必須。
- Coverage一覧をHuman本文へ必ず載せる必要はない。Evidence Workspaceが正本。

## Progressive synthesis loop

```text
Structure Scan
  ↓
Evidence extraction
  ↓
Provisional understanding
  ↓
Mutable outline / Partial draft
  ↓
Knowledge Cluster
  ↓
Representation Decision
  ↓
Prose / Table / Code / Figure
  ↓
Coverage + Presentation Review
  ↓
Finalize
```

## Importance based density

- Critical: Human Noteで意味を失わない。
- Important: 通常説明。
- Supporting: 簡潔に統合可。
- Reference: Evidence側のみでも可。

## Preserve decision trail

Sourceに存在する範囲で:

`Problem → Requirements → Attempts → Rejected alternatives → Adopted design → Result → Constraint`

を追えるようにする。

## Preserve technical evidence

Sourceにある場合、重要なものをEvidenceとして保持する。

- Pipeline / Pass order
- Component / Responsibility
- Input / Output
- Buffer / Texture / Data structure
- Shader / Compute stage
- Dispatch / Synchronization
- Coordinate / Depth
- Culling / Visibility / LOD
- Temporal history
- Code / Equation
- Tool setting
- Debug / Validation

すべてを本文へ同じ密度で展開しない。

## Performance

数値はPlatform / GPU / Resolution / Quality / Scene / Pass / CPU-GPU / Memory等の条件とセットで保持する。条件不明なら不明と書く。

## Failure

Artifact / Precision / Ghosting / Aliasing / Contention / Cache / Bandwidth / Register / Authoring / Maintenance / Platform incompatibility / Worst case等を独立Knowledgeとして扱う。

## Representation Decision

本文のOutlineが見え始めたら `.ai/skills/representation-decision/SKILL.md` を適用する。

主要Knowledge Clusterについて、

- prose
- table
- code
- original-figure
- reconstructed-diagram
- chart
- mixed

を比較する。

**「3枚程度」「章ごと1枚」のような先決めは禁止。**

Representation Decisionの結果としてVisual Requiredになったものだけ図化する。

### Strong visual candidate

- Timeline
- Handoff
- Pipeline / Topology
- State / Branch
- Data Flow
- Dependency
- Hierarchy
- Numeric Budget / Threshold / Trend

ただしTable / Code / Original Figureの方が適切なら図を作らない。

## Human Note policy

Human本文は読者向けに最適化する。

内部QAである以下は原則Evidence Workspaceへ置く。

- Source Coverage全表
- Unit Status一覧
- Evidence検品一覧
- Representation Decision一覧
- Validation checklist

Human Noteに必要なSource provenanceは重要Factのpage / slide rangeと短い`情報境界`で示す。

## Interpretation boundary

- Source Fact: 通常本文
- 一般化: `解釈`
- Source不足の推定: `推測`
- Figure組み替え: `再構成`
- 外部補完: Sourceと範囲を明記

## Figure implementation

Representation Decisionで`reconstructed-diagram` / `chart`が選ばれた場合:

1. `knowledge-figure-design`を適用。
2. Figure Fact抽出。
3. Diagram Model作成。
4. Type固有layout。
5. Source integrity / Type / Layout / Visual QA。
6. Overflow / readability 0。
7. Markdownの説明直下へ配置。

## Anti-summary acceptance

次はV2としてpublishしない。

- 数個の箇条書きで主要内容を代用。
- Critical Decision / Failure / Performance / Implementationが消失。
- Source未確認領域を一般論で補完。
- Generic checklistで水増し。
- Coverage未完了をComplete宣言。
- Critical Knowledge ClusterにRepresentation Decisionがない。
- Visual Requiredを無視して文章だけで押し切る。

## Completion

- Source boundaryが正確。
- Critical Factが失われていない。
- Human NoteがSource順に縛られず理解しやすい。
- 主要Clusterごとに適切なRepresentationが選ばれている。
- Figure枚数が固定ノルマではなくDecision結果。
- Coverage ReviewとPresentation Reviewを通過。
