# library-maintenance

## Required policy

最初に `.ai/skills/resource-center-governance/SKILL.md` を適用する。

Identity / Assignment / Candidate / AI/Public Projectionは `.ai/skills/resource-center-governance/references/knowledge-brain-contract.md` を適用する。Maintenanceは共有CLI / Builderを使い、個別Logicを複製しない。

## Responsibility boundary

- Google Drive `KnowledgeLibrary/Sources`: Document Original binary Source of Truth
- Google Drive `KnowledgeLibrary/Assets`: reusable / inspectable Artifact Source of Record
- Google Drive `KnowledgeLibrary/Logs`: Operational / self-improvement Evidence
- Google Drive `KnowledgeLibrary_Restricted`: sensitive non-public Artifact / Log boundary
- `catalog/knowledge-library.json`: Drive topology contract
- `catalog/`: private identity / routing / taxonomy / review candidates
- `catalog/document-identities.json`: stable DOC ↔ RES ↔ Drive identity
- `catalog/document-presentation.json`: private full presentation index
- `generated/ai/resource-index.json`: source-grounded-derived retrieval projection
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
14. DriveはSTRICT READ ONLY。Rename / Move / Delete / Upload / Overwrite / Permission change / Sharing change / Folder restructuringを行わない。
15. RES / DOC / Drive mappingとEvidence DOC ID / manual overridesを保持し、同名OriginalをFilenameだけで統合しない。
16. Collection membershipはRESのみ、複数所属とCollection別Roleを許可する。Medium assignment / 新Collection / Relationはreview candidateまで。Lowは正常unassignedとしてreasonを保持する。
17. Offline migration・索引再生成をOriginal inspectionやPortal deploy完了と報告しない。Native title / thumbnail未取得はpending / fallbackを維持する。

## Maintenance workflow

1. `python tools/migrate_knowledge_brain.py` でoffline idempotent metadata migrationを実行する。Driveを読んだと扱わない。
2. 既存Resource全件のCollection評価を再確認し、COL-OIT / AVBOIT等の欠落を強いcanonical metadata / Evidenceで監査する。Review済みmembership / Roleを上書きせず、汎用TagだけでHighを作らない。
3. `python tools/build_knowledge_brain.py` でassignment / candidate queue / AI compact / private presentationを再生成する。Summaryをfactual finalとせず必要ならEvidence / Originalへ戻る。
4. `python tools/validate_knowledge_brain.py` を実行し、identity / candidate isolation / source pointers / derived provenanceを確認する。
5. `python tools/build_public_projection.py --output /tmp/public-catalog` と `python tools/validate_safe_pipeline.py` を通す。Public presentationからraw driveId / filename / provenance / internal stateを除く。
6. Required validationとdiffを確認する。Source access / source backfill / pending renderer / English deploy blockerはmetadata修復結果と別々に報告する。

## Validation

- `tools/validate_knowledge_brain.py`
- `tools/validate_safe_pipeline.py`
- `tools/validate_skill_contracts.py`
- `tools/validate_library.py`
- `tools/validate_evidence_index.py`
- `tools/validate_search_index.py`
- `tools/validate_asset_catalog.py`

既存Validator / tests / allowlist / scanner / thresholdを削除または弱めない。
