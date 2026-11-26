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

## Source / Portal / Pages reconciliation

公開登録・同期監査の共通手順。Source / Portalの内部ファイル数やManifestの件数だけで同期完了としない。

1. Source main SHA、Portal main SHA、対象の登録RES ID、Source側の公開許可を固定する。Sourceの `catalog/resources.json` / `catalog/websites.json` は全shardを読み、公開対象は `tools/build_public_projection.py` と `security/public-schema.json` の既存規則で決定する。非公開Resourceを同期漏れと判定しない。
2. SourceのPR後mainに対する `Validate Resource Library` のpush Runを確認し、検証済みPublic Projectionと `Sync validated public catalog to Portal` のworkflow_runを照合する。Workflow成功だけでPortal反映済みとしない。同期PRが存在しない場合はログでNOOP・superseded・失敗を区別する。
3. Portal同期PRの最終HEADとsourceCommitを確認し、公開Projectionに対するID集合・重複・追加/削除・allowlist範囲・asset参照をレビューする。Websiteは `catalog/websites.json` と `catalog/websites-latest-01.json` ～ `-04.json`（現行構成）を全て合算する。Resource全体は `catalog/resources.json`、`resources-06.json` とWebsiteのlatest shardsから現行importerの配置規則に従って照合する。Documentは `document-presentation.json` のresourceId、Repositoryは `repositories.json` のidを比較する。legacy document inventoryの件数とpresentation件数を混同しない。
4. Portal PRの `Validate Portal` / `Browser Smoke` 成功を最終HEADで確認し、明示Merge許可に従ってMergeする。Portal mainを再取得し、対象IDの存在と公開件数、欠落・余分・重複を記録する。
5. GitHub Pagesのmain deploy Job成功を確認し、公開 `catalog/manifest.json` と全Website shard、必要なdocument / repository JSONをHTTP取得して対象ID・件数・重複を照合する。ManifestのsourceCommitが古い場合、Sourceとの差分と同期ログのNOOPを確認し、公開データ変更がなければSHA差だけで異常判定しない。HTTP成功だけでブラウザ表示まで成功したと主張しない。
6. 画像の有無・実データは `website-image-maintenance` の手順で別に確認する。全公開IDが同期していても画像Pendingはあり得る。
7. Source登録、Portal Merge、Pages deploy、公開read-back、ブラウザ確認を独立した状態として報告する。未確認・失敗Gateに応じて復旧する。Private Catalogを直接PortalへコピーしたりValidatorを弱めたりしない。

## Validation

- `tools/validate_knowledge_brain.py`
- `tools/validate_safe_pipeline.py`
- `tools/validate_skill_contracts.py`
- `tools/validate_library.py`
- `tools/validate_evidence_index.py`
- `tools/validate_search_index.py`
- `tools/validate_asset_catalog.py`

既存Validator / tests / allowlist / scanner / thresholdを削除または弱めない。
