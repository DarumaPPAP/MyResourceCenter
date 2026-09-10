# Current Goal: Local Reference Navigator

MyResourceCenterを、個人運用で常時サーバーを必要とするRAG基盤ではなく、必要時の明示的なSource確認から再利用可能なローカル参照資料を生成するResource Centerとして運用する。

## Goal statement

Catalog・Collections・Relations・構造化Evidenceから決定論的なReference Snapshotと人間向けBriefを生成し、原文本文を保存せずにResource ID・短い要約・Source Units・Original URLを保持する。通常の質問と不具合の初期探索はSnapshotから行い、不具合は仮説・確認項目・優先順位を一度に作成してローカルProjectの観測を優先する。

## Non-goals

- 常時稼働サーバーの運用
- Embedding API、Qdrant、Vector DBの導入
- Catalog未確認の内容を自動で事実化すること
- SnapshotだけでOriginal-grounded完了と扱うこと

## Completion

- `tools/build_reference_snapshot.py` が決定論的Snapshot／Briefを生成する
- `tools/validate_reference_snapshot.py` とSnapshot testが通る
- Snapshotに原文本文が含まれない
- UnityAgentがSnapshotをローカル検索し、通常候補と不具合検証計画を生成できる
- Candidateがない／古い／矛盾／原文確認必要時に再確認へ切り替える
