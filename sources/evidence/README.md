# Source Evidence Workspaces

新規または全面再強化するDocumentのProgressive Knowledge Synthesis用作業領域。

```text
<DOC-ID>/
├─ state.json
├─ units.json
├─ evidence.jsonl
├─ synthesis.json
└─ representation.json
```

- `units.json`: Source Unit処理状態
- `evidence.jsonl`: Source Fact / Decision / Failure / Performance等
- `synthesis.json`: Provisional Knowledge Model
- `representation.json`: Knowledge ClusterごとのProse / Table / Code / Figure / Chart選択理由

Evidence / Representationはprivate Source Library情報。Public Portalへ投影しない。

Figure枚数を先に決めず、`representation.json`のDecision結果から生成対象を決める。
