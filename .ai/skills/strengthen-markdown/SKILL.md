# strengthen-markdown

## Purpose
文字起こし / 翻訳 / 講演要約を、Source Factを失わず、かつ人間が理解しやすいKnowledge Noteへ強化する。

目的は「長くすること」でも「Sourceの章をそのまま再現すること」でもない。

**Lossless Source Preservation + Progressive Synthesis** を基本とする。

Knowledge Note V2詳細規格は `references/knowledge-note-v2.md` を正本とする。

## Output marker

```md
<!-- KNOWLEDGE_ENHANCED_V2 -->
```

既存V1はlegacyとして読み取り可能。V2へ移行するときは原本を再読し、markerだけ変更しない。

## Three layers

### Source Layer
Source Fact / Source range / 数値 / Code / Figure / Decision / Failureを保持する。

### Knowledge Layer
Concept / Relationship / Cause / Trade-off / Decision trailへ統合する。

### Presentation Layer
人間が理解しやすい順番・密度へ再編集する。

この3 Layerを混同しない。Sourceに存在する全FactをPresentation Layerへ同じ粒度で並べる必要はない。

## Source Coverage — QAであってWriting Gateではない

Source Coverage Map / Evidence Ledgerは主要Topicの欠落を防ぐために使う。

- Coverage完成前でもProvisional Draftを開始してよい。
- Coverage完成前のDraftはFinalではない。
- 新Evidenceで理解が変わればOutline / Draftを更新する。
- Coverage完成後にGap Reviewを行い、その後Final化する。

禁止されるのは「早く書くこと」ではなく、**Source未確認のまま結論を固定すること**。

## Progressive synthesis loop

```text
Structure Scan
  ↓
Evidence extraction
  ↓
Provisional understanding
  ↓
Mutable outline
  ↓
Partial draft
  ↓
More source / evidence
  ↓
Revise understanding + outline + draft
  ↓
Coverage review
  ↓
Finalize
```

## Importance based density

EvidenceのImportanceに応じて本文密度を変える。

- Critical: 詳細解説
- Important: 通常解説
- Supporting: 簡潔
- Reference: 必要ならEvidence / Appendixのみ

Source Fidelityと本文量を同一視しない。

## Preserve decision trail

Sourceに存在する範囲で、可能な限り次を追えるようにする。

`Problem → Requirements → Attempts → Rejected alternatives → Adopted design → Result → Constraint`

採用案だけでなく、捨てた案・失敗理由・弱点をKnowledgeとして扱う。

## Preserve technical evidence

Sourceにある場合、重要なものをEvidenceとして失わない。

- Pipeline / Pass order
- Component responsibility
- Input / Output
- Buffer / Texture format
- Data structure / Memory layout
- Shader / Compute stage
- Dispatch / Atomic / Barrier / Synchronization
- Coordinate / Depth convention
- Culling / Visibility / LOD
- Temporal history / Reprojection / Jitter
- Code / Pseudocode / Equation
- Tool setting / Authoring flow
- Debug / Validation

ただし、Sourceにあるという理由だけですべてを本文へ同じ密度で展開しない。

## Performance

数値は単独で一般化しない。可能な限りPlatform / GPU / Resolution / Quality / Scene / Pass / CPU or GPU / Memory等の条件とセットで保持する。条件不明なら「条件不明」とする。

## Failure modes

Artifact / Overflow / Precision / Ghosting / Aliasing / Divergence / Cache / Bandwidth / Register / Authoring / Maintenance / Platform incompatibility / Worst case等を独立Knowledgeとして保持する。

## Interpretation boundary

- Sourceから直接言える内容: 通常本文
- Sourceからの一般化: `解釈`
- Source不足を含む推定: `推測`
- Figure再構築: `再構成`
- 外部Source補完: Sourceと補完範囲を明記

Unity固有の適用判断は原則 `Unity-Knowledge-Products` へ派生させる。

## Recommended sections

固定テンプレートではない。Sourceに必要なものだけ選び、理解しやすい順へ並べ替える。

- 背景・問題設定
- Requirements / Constraints
- Architecture / Pipeline
- Data / Resource
- Algorithm / Math
- 実装詳細
- 採用案に至るまで
- 性能・品質評価
- Failure Modes / 制約
- Production運用
- 再現・検証
- 用語・識別子
- 情報境界

## Figure policy

文章・表より速く正確に理解できる場合だけ図を使う。必要なら `knowledge-figure-design` を適用する。装飾目的、固定枚数ノルマ、Sourceにない数値・因果追加は禁止。

## Anti-summary acceptance

次はV2としてpublishしない。

- 数個の箇条書きだけでSourceの主要内容を代用している。
- Sourceにある主要Decision / Failure / Performance / Implementationが消えている。
- 長いSourceを概要 / メリット / まとめだけへ潰している。
- Genericな一般論・Checklist・metadataで本文量を稼いでいる。
- Coverage未完了なのにcompleteと宣言している。

一方、Sourceが短い・単純なら短いKnowledge Noteでよい。文字数やHeading数は品質Gateではなく診断Signalとしてのみ扱う。

## Completion definition

完成条件は「長いこと」ではない。

- Source boundaryが明示されている。
- CriticalなSource Factが失われていない。
- Decision / Implementation / Performance / FailureがSourceにある場合は追える。
- Sourceの構造を機械的にコピーせず、理解しやすく再構成されている。
- Coverage ReviewとPresentation Reviewの両方を通っている。
