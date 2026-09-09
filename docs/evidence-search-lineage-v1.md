# Evidence / Search / Lineage v2

旧Markdown本文依存のIndex pipelineは廃止した。現在はstructured Evidence workspaceを唯一のRepository-side source-coverage入力とする。

```text
Google Drive Original
        ↓ source-faithful processing
sources/evidence/<DOC-ID>/
  ├─ state.json
  ├─ units.json
  ├─ evidence.jsonl
  ├─ representation.json
  └─ synthesis.json
        ↓
tools/generate_evidence_index.py
        ↓
catalog/evidence.json
        ↓
tools/generate_search_index.py
        ↓
catalog/search-index.json
```

`catalog/legacy-document-metadata.json` はtags / domain / historical figure metadataの補助にのみ使用し、本文・Evidence・Originalとして扱わない。

Search chunkは `workspacePath`, `documentId`, `sourceFile`, `driveFileId`, `sourceUnits`, `evidence` を持ち、Markdown line locatorは持たない。

## Deterministic validation

```bash
python tools/generate_evidence_index.py
python tools/validate_evidence_index.py
python tools/generate_search_index.py
python tools/validate_search_index.py
python tools/test_knowledge_retrieval.py
```

## Lineage

Derived Knowledge / Portal / Generated SkillからはDocument ID / Evidence ID / Drive Original identityへ戻れるようにする。DerivedをOriginal Source of Truthへ昇格させない。
