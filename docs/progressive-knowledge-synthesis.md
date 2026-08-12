# Progressive Knowledge Synthesis

## Goal

MyResourceCenterのDocument処理を `Lossless Source Preservation + Progressive Synthesis + Progressive Disclosure` へ移行する。

## Why

従来の「Source Coverage Mapが完成するまで本文を書かない」は早期要約による情報欠落を防ぐ目的だったが、Source coverageとPresentation qualityを強く結びつけすぎる。

新方式ではCoverageをEvidence / Checkpointで保証し、Human Documentは重要度・因果・用途に応じて再構成する。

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
Mutable Outline + Provisional Draft
 ↓
Coverage Review
 ↓
Presentation Review
 ↓
Final Knowledge Note
 ↓ optional
Knowledge Skill Compiler
```

## Storage

```text
sources/evidence/<DOC-ID>/
├─ state.json
├─ units.json
├─ evidence.jsonl
└─ synthesis.json
```

`DOC-ID` はTarget Markdown pathから `tools/knowledge_index.py::stable_document_id` と同じ方式で決定する。

## Finalization rule

Coverage未完了でもDraftは可能。`coverage_status: complete` とFinal publishは、全Unit処理・Critical Evidence統合・Source boundary確認後のみ。

## Compatibility

- 既存V1/V2は再生成不要。
- 新規 / 全面再強化DocumentからProgressive Workspaceを利用する。
- Human-readableな `原資料カバレッジ` 表は維持する。
- Generated Skillは派生成果物でありSource of Truthではない。

## External inspiration

- book-to-skill: Structured skill / Progressive Disclosure / on-demand chapters / fold-in
- AI-reads-books-page-by-page: Source unit processing / persistent knowledge / checkpoint / resume

外部Repository自体をruntime dependencyにはせず、MyResourceCenter native contractとして実装する。
