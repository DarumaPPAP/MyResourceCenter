# library-maintenance

## Required policy

最初に `.ai/skills/resource-center-governance/SKILL.md` を適用する。

## Responsibility boundary

- Google Drive `KnowledgeLibrary/Sources`: Document Original binary Source of Truth
- Google Drive `KnowledgeLibrary/Assets`: reusable / inspectable Artifact Source of Record
- Google Drive `KnowledgeLibrary/Logs`: Operational / self-improvement Evidence
- Google Drive `KnowledgeLibrary_Restricted`: sensitive non-public Artifact / Log boundary
- `catalog/knowledge-library.json`: Drive topology contract
- `catalog/`: identity / routing / taxonomy
- `sources/evidence/`: structured QA / traceability
- `sources/Japanese/`: Japanese routing
- `sources/English/`: English deployment state
- `Asset/`: optional license-approved analyzable Snapshot
- `generated/figures/`: Derived visuals
- `generated/skills/`: Derived Agent aids
- MyResourceCenter-Portal: Human HTML / public-safe projection

## Rules

1. GitHubへDocument Original binaryを保存しない。
2. Document全文MarkdownをRepositoryへ永続保存しない。
3. Temporary text/MarkdownはRepository外で破棄可能なBuild intermediateとしてのみ使う。
4. Source Fact / coverage / QAはEvidence workspaceへ構造化する。
5. Drive Assetを自動でGitへMirrorしない。Git Snapshotはlicense / ownership / AI policy確認後だけ作る。
6. AssetはPrimary placementを1つにし、分類目的の重複Copyを作らない。
7. LogsはEvidenceとして扱い、直接Policyを変更しない。ImprovementはReview可能なIssue/PRへ昇格させる。
8. 機密情報を含む可能性があるLogはRestrictedへRoutingする。
9. Generated FigureはprovenanceをEvidenceから追えるようにする。
10. AI factual groundingはCanonical Drive Originalへ戻る。
11. Portal HTML / Generated Skill / legacy metadataをOriginal代替にしない。
12. PortalへAssets / Logs / Restricted topologyを公開しない。
13. Storage/Routing変更はユーザー自身の明示指示を必要とする。

## Validation

- `tools/validate_skill_contracts.py`
- `tools/validate_library.py`
- `tools/validate_evidence_index.py`
- `tools/validate_search_index.py`
- `tools/validate_asset_catalog.py`
