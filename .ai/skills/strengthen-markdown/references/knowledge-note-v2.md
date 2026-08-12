# Knowledge Note V2 — Progressive Synthesis Contract

## Goal

Knowledge Note V2は講演要約でもSource transcriptionでもない。

**原資料を毎回開き直さなくても重要な技術判断・実装構造・性能条件・失敗理由・制約を追え、同時に人間が重要事項を理解しやすいKnowledge Document**を作る。

中心原則:

> Lossless Source Preservation + Progressive Synthesis

## Core principles

1. **Source FidelityをEvidenceで保証する**
   - 全ページ / slide / notes / table / code / captionの処理状態を追跡する。
   - 重要FactはSource rangeとともにEvidenceとして保持する。

2. **CoverageはFinalization Gate**
   - Coverage完成まで本文作成を禁止しない。
   - Coverage未完了の本文はProvisional。
   - Completeとしてpublishする前にCoverage Gapを0にするか、partial境界を明示する。

3. **理解は途中で更新してよい**
   - Provisional hypothesis / Mutable outline / Partial draftを許可する。
   - 新Evidenceが既存理解を覆した場合は積極的に再構成する。

4. **Source Layer / Knowledge Layer / Presentation Layerを分ける**
   - Source Factを全て同じ密度でHuman Documentへ転記しない。
   - Source順より理解しやすさを優先して章を再構成してよい。

5. **Decision trail / Failure / Conditionsを失わない**
   - Problem → Requirements → Attempts → Rejected alternatives → Adopted design → Result → Constraintを可能な範囲で保持する。
   - 性能値は測定条件と分離しない。

6. **Source Factと解釈を混ぜない**
   - 一般化=`解釈`、Source不足の推定=`推測`、図の組み替え=`再構成`。

7. **水増し禁止**
   - 固定文字数・固定Heading数を満たすための一般論、言い換え、Checklist追加は禁止。

## Required metadata

```md
<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
tags: ...
level: ...
engine: ...
source_format: PDF | PPTX | ...
source_scope: full | partial
coverage_status: complete | partial
language: ja
-->
```

`partial` は失敗ではない。取得不能範囲を隠して`complete`を装うことが失敗。

## Required navigation / boundary sections

最低限:

- `## この資料で分かること`
- `## 原資料カバレッジ`
- `## 情報境界`
- `## Knowledge Notes — 検証チェック`

その他の章はSourceと説明目的に応じて自由に構成する。

## 原資料カバレッジ

Human-readableなCoverage viewとして残す。

```md
| Source範囲 | 主題 | Knowledge Note Section | Coverage |
|---|---|---|---|
```

新Pipelineでは詳細なEvidenceは `sources/evidence/<DOC-ID>/evidence.jsonl` へ置ける。Markdown表はEvidence Ledgerの全行コピーではなく、主要範囲を人間向けに示すNavigationとする。

## Evidence importance

- `critical`: 本文で十分に説明する必要がある。
- `important`: 通常説明する。
- `supporting`: 簡潔に統合してよい。
- `reference`: Source/Evidenceで保持し、本文省略可。

この区別により、Coverage 100%と本文肥大化を切り離す。

## Progressive synthesis procedure

1. Structure ScanでSource全体の地形を把握する。
2. Source Unitを逐次処理する。
3. FactをEvidenceとして保存する。
4. 一定量のEvidenceからProvisional Knowledge Modelを作る。
5. Mutable Outlineを作り、十分なSectionからDraftを開始する。
6. 読み進めるたびEvidence / Outline / Draftを更新する。
7. 全Source Unit処理後にCoverage Gap Reviewを行う。
8. Decision / Implementation / Performance / Failure / ContradictionをReviewする。
9. Presentation Reviewで重要度・順序・重複・説明品質を確認する。
10. Finalizeする。

## Interval checkpoint

一定ページごとに累積全文Summaryを再生成しない。保存するのは理解の差分。

- New topics
- Changed assumptions
- New decisions
- New failures
- Contradictions
- Outline changes
- Open questions

Evidence本体はSummaryで置換しない。

## Topic depth profiles

### Rendering / Graphics
Sourceに存在する範囲でPipeline / RT / Buffer / Format / Shader stage / Compute / Synchronization / Temporal / Memory / Quality artifact / Platform条件を探索する。

### Architecture / Tooling
Component responsibility / Data ownership / State / Extension / Schema / Error / Runtime-Build boundary / Migration / Operational failureを探索する。

### AI / LLM
Input context / Prompt-Tool boundary / Structured Output / Responsibility / Evaluation / Human review / Hallucination boundary / Observability / Cost / Operationを探索する。

### Dataset / Pipeline
Source format / Conversion / Schema / Validation / Lossy-lossless boundary / Versioning / Scale / Failure handling / Reproducibilityを探索する。

これらは固定Headingではない。Sourceに存在しない項目を埋めるために一般論を生成しない。

## Quality model

Qualityは単一の文字数では測らない。

評価軸:

- Source Fidelity
- Information Structure
- Technical Depth
- Explanation Quality
- Decision Clarity
- Navigation

文字数 / Heading数は極端な薄さを発見するDiagnostic Signalには使えるが、Merge Hard Gateにはしない。

## Anti-premature-summary

禁止:

- 冒頭だけから全体の結論を固定。
- 3〜5項目のSummaryだけを中間表現にしてSource detailを破棄。
- Summary of Summaryを反復してEvidenceを消失。
- Source未確認領域を一般論で補完。

許可:

- Hypothesis
- Mutable outline
- Partial draft
- Section rewrite
- Importance-based compression

## Completion definition

CompleteなV2は次を満たす。

1. Source scope / coverage statusが正確。
2. Critical Factが失われていない。
3. 主要Decision / Failure / Performance条件がSourceに存在する場合は追跡できる。
4. Source順に縛られず、人間向けに再構成されている。
5. Sourceにない一般論で情報密度を偽装していない。
6. Coverage ReviewとPresentation Reviewを通過している。
