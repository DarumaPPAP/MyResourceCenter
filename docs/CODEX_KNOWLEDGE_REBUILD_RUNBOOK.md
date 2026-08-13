# Codex Knowledge Rebuild Runbook

## 0. 実行前提

Codexで`MyResourceCenter`を開き、Branch `knowledge/codex-graph-rebuild-setup`を基準に作業する。

B02 Draft PR #44はGolden Referenceにしない。B01 commit `855f2fc966f8654a9a6b022a67f8ef184935f0e5`から再構築する。

Original Sourceへアクセスできる状態を用意する。巨大PDF/PPTXをGitへコピーする必要はない。Google Drive同期フォルダ、明示Download、既存Evidenceなど、Source provenanceとhashを追えるRead-only経路を使う。

## 1. Baseline確認

```bash
git status
python scripts/check_rebuild_contract.py --mode current
python tools/validate_library.py
```

B01の3 DocumentsがCurrent Contractを満たすことを確認する。

## 2. Queue初期化

```bash
python tools/knowledge_rebuild_orchestrator.py init
python tools/knowledge_rebuild_orchestrator.py status
python tools/knowledge_rebuild_orchestrator.py next --limit 3
```

期待:

- total: 82
- done: 3 Golden Reference
- ready: 79
- active: 0

## 3. 最大3 Worker

例:

```bash
python tools/knowledge_rebuild_orchestrator.py claim KR-004 --worker worker-a
python tools/knowledge_rebuild_orchestrator.py claim KR-005 --worker worker-b
python tools/knowledge_rebuild_orchestrator.py claim KR-006 --worker worker-c
```

各Workerは`.ai/skills/knowledge-graph-engineering/SKILL.md`のDocument Pipelineだけを担当する。

Codex Appの複数Agent / Worktreeを使う場合も、同じArtifactへ複数Workerを割り当てない。

## 4. Document完成

Verifier APPROVE + Local Gate PASS後のみ:

```bash
python tools/knowledge_rebuild_orchestrator.py complete KR-004 --worker worker-a --verdict APPROVE
```

Source不足:

```bash
python tools/knowledge_rebuild_orchestrator.py block KR-004 --reason "original source unavailable"
```

推測でDONEへ進めない。

## 5. 反復

```bash
python tools/knowledge_rebuild_orchestrator.py next --limit 3
python tools/knowledge_rebuild_orchestrator.py status
```

空いたLaneへ次Documentを入れる。

Documentごとの変更は小さいCommitへ分けてよい。ただしCatalog / MetaをDocument Commitへ混ぜない。

## 6. Integration readiness

```bash
python tools/knowledge_rebuild_orchestrator.py integration-ready
```

全82件`done`でなければIntegrationを開始しない。

## 7. Single Writer integration

一人のIntegration Writerだけが以下を更新する。

- `catalog/documents.json`
- `catalog/meta.json`
- Search / Evidence index
- `docs/KNOWLEDGE_REBUILD_WORKLOG.md`

Backlog JSONはread-only台帳として維持する。

## 8. Final validation

```bash
python scripts/check_rebuild_contract.py --mode final
python tools/validate_representation_decisions.py
python tools/check_knowledge_figure_overflow.py
python tools/validate_library.py
python tools/test_knowledge_retrieval.py
```

すべてLocal PASSして初めて完成候補。

GitHub Actionsの既知Evidence / Representation failureは待たない。

## 9. PR

- 1 Final Rebuild PRを基本とする。
- Mergeは自動実行しない。
- PR本文へLocal Validator結果、BLOCKED 0件、82/82、Figure数、Source access exceptionsを記録する。

## 10. Stop conditions

次の場合は止める。

- Original / EvidenceがCritical Clusterを支えられない
- Source hashが既存Workspaceと不一致
- 同一Failureを2回繰り返した
- Validatorを変更しないと通らない
- Source provenanceを変更する必要がある
- 破壊的削除が必要

止めるのは全Graphではなく原則そのDocumentだけ。他Laneは継続可能。
