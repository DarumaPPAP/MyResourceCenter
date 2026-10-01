# Unity-Knowledge-Products 廃止・MyResourceCenter統合仕様

## Goal

`DarumaPPAP/Unity-Knowledge-Products` が担っていたUnity向け派生実装KnowledgeをMyResourceCenterへ統合し、UnityAgent / MyResourceCenterから旧Repositoryへの実行時・正本依存を除去した後、安全に旧Repositoryを廃止できる状態にする。

## Canonical ownership after migration

| Concern | Canonical owner |
|---|---|
| Document Original / raw source | Google Drive `KnowledgeLibrary/Sources` |
| Resource identity / taxonomy / lineage | MyResourceCenter `catalog/` |
| Unity derived implementation knowledge | MyResourceCenter `docs/unity-implementation-context/` |
| AI-oriented executable knowledge contract | UnityAgent `Context/Retrieval/Knowledge/` |
| Public human presentation | MyResourceCenter-Portal |
| Optional SubAgent registry / catalog | UnitySubAgentHub |

## Migration source

- Repository: `DarumaPPAP/Unity-Knowledge-Products`
- Source revision: `41bd793f38ff6b7afddbeceb7c3c4f5e2fd3e329`
- Migrated: maintained domain Markdown under AI / Animation / Architecture / Audio / Camera / DCC / Organization / Rendering / Tools / VFX / Visual
- Not migrated: repository policy、CI、validator、generated catalog、Archive、unresolved Backlog

Archive / Backlogは旧Repository固有の運用情報であり、新しいCanonical Knowledgeとして扱わない。必要な履歴はGit historyと本移行記録で追跡する。

## Required changes

### MyResourceCenter

1. 維持対象Knowledgeを `docs/unity-implementation-context/` へ移す。
2. Source本文コピーと派生実装Knowledgeの境界をAGENTS / README / CONTRIBUTINGで明文化する。
3. `catalog/lineage.json` のdownstream artifactをMyResourceCenter内Pathへ切り替える。
4. `RES-20260729-002` は旧Repository pointerではなく統合後のUnity Implementation Context indexを指す。
5. Website registration SkillのUnity Context化先をローカルPathへ切り替える。

### UnityAgent

1. `detailed_human_knowledge_source_of_truth` をMyResourceCenterへ切り替える。
2. Rendering Knowledge Contractの `human_reference.repository` / `entry` を新Pathへ切り替える。
3. AI Contract本文自体はUnityAgentを正本として維持する。

### Unity-Knowledge-Products

1. README / Scopeに廃止予定を明示する。
2. 新規Knowledge追加を停止する。
3. MyResourceCenter / UnityAgentの移行PRがMergeされるまでRepositoryを削除しない。

## Merge order

1. MyResourceCenter migration PR
2. UnityAgent reference migration PR
3. Unity-Knowledge-Products deprecation PR
4. 全Repositoryで旧Repositoryへのcanonical/runtime dependencyがないことを再確認
5. 旧RepositoryをArchiveまたはDeleteする。Deleteする場合はGit historyを失ってよいことを最終確認する

## Deletion gate

- MyResourceCenterに移管対象Knowledgeが存在する
- `catalog/lineage.json` がローカルPathを指す
- UnityAgentのhuman_referenceがMyResourceCenterを指す
- UnitySubAgentHub / MyResourceCenter-Portalにruntime dependencyがない
- Open PR / Issueがない、または移行済み
- Required CI / validationが成功している
- 旧Repositoryが唯一のSource of Truthになっている情報がない

移行仕様・provenance内の旧Repository名は履歴として残してよい。実行時・正本依存とは区別する。

## Validation

### MyResourceCenter

```bash
python tools/validate_lineage.py
python tools/validate_knowledge_brain.py
python tools/validate_library.py
python tools/validate_safe_pipeline.py
```

### UnityAgent

```bash
python Tools/validate_all.py
python Tools/ContractValidator/validate_contracts.py
```

## Rollback

旧Repository削除前ならPR Revertで参照を元に戻せる。Repository削除後のGit history復旧を前提にしないため、削除は最終Gate通過後のみ行う。
