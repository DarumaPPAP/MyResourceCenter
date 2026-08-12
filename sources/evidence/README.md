# Source Evidence Workspaces

新規または全面再強化するDocumentのProgressive Knowledge Synthesis用作業領域。

```text
<DOC-ID>/
├─ state.json
├─ units.json
├─ evidence.jsonl
└─ synthesis.json
```

Evidenceはprivate Source Library情報。Public Portalへ投影しない。

Workspace生成例:

```bash
python tools/knowledge_processing_state.py init \
  --markdown-path sources/markdown/example.md \
  --source-path 'Drive/original.pdf' \
  --source-hash sha256:<hash> \
  --unit-kind page \
  --unit-count 120
```
