# MyResourceCenter

技術資料・Webサイト・Knowledgeを管理する **Original-first Resource Center** です。

## Canonical architecture

Document Originalの唯一の正本は **Google Drive `/Sources`** です。

```text
Google Drive /Sources                 ← Canonical Original Binary
  ├─ pdf/
  ├─ pptx/
  └─ 未登録/
        ↓ registration / grounding
MyResourceCenter
  ├─ catalog/                         ← identity / routing / taxonomy
  ├─ sources/evidence/                ← structured source coverage / QA
  ├─ sources/Japanese/                ← Japanese presentation registry
  ├─ sources/English/                 ← English→Japanese deployment registry
  ├─ generated/figures/legacy/        ← reusable derived figures
  ├─ generated/skills/                ← regenerable Agent aids
  ├─ sources/websites/                ← Website Source Notes
  ├─ Asset/                           ← Asset-unit reference vault
  │  ├─ Unity/{Common,Builtin,URP,HDRP}/
  │  ├─ Unreal/
  │  └─ GPU/
  └─ tools/                           ← validation / indexing / projection
        ↓
MyResourceCenter-Portal               ← Human presentation
```

Repositoryには **Original PDF/PPTX binaryを保存しません**。Document本文の **persisted Markdown copyも保存しません**。一時的なMarkdown/text representationがBuild中に必要な場合は実行環境内だけで扱い、Evidence/Portalへの反映後に破棄します。

Canonical storage contract: `catalog/original-storage.json`


## Asset Reference Vault

`Asset/` は開発時に参照するAssetを **必ずAsset単位** で登録する領域です。Document OriginalのGoogle Drive運用とは別系統で扱います。

```text
Asset/
├─ Unity/
│  ├─ Common/<AssetName>/   ← Built-in / URP / HDRPすべてで利用可能
│  ├─ Builtin/<AssetName>/
│  ├─ URP/<AssetName>/
│  └─ HDRP/<AssetName>/
├─ Unreal/<AssetName>/
└─ GPU/<AssetName>/
```

Asset内部のNative構造は変更しません。登録時はShallow ScanとFingerprint生成だけを行い、AIによる深い解析はユーザー要求時まで遅延します。

```bash
python tools/register_asset.py Asset/Unity/URP/MyAsset
python tools/register_asset.py --scan-all
python tools/validate_asset_catalog.py
```

詳細は [`Asset/README.md`](Asset/README.md) と [`docs/asset-reference-system.md`](docs/asset-reference-system.md) を参照してください。

## Grounding

通常の探索・回答では、Catalog/Evidenceから手動生成したローカル参照Snapshotを先に使います。Snapshotにない情報、古い情報、または原文のページ／スライド確認が必要な場合だけ、Catalog/RegistryからDrive file IDを解決してGoogle Drive Originalを直接参照します。

```text
Catalog / Registry / Evidence
        ↓ manual refresh when needed
Local Reference Snapshot / Brief
        ↓ normal navigation and candidate selection
Answer / Investigation Plan / Context
        ↓ only when source confirmation is required
Google Drive Original
```

Derived ArtifactだけでOriginal-grounded完了にしません。Originalを取得できなければ `BLOCKED_ORIGINAL_UNREADABLE` です。

## Evidence and search

検索・Evidence IndexはMarkdown本文ではなく `sources/evidence/<DOC-ID>/` の構造化Workspaceから再生成します。

```bash
python tools/generate_evidence_index.py
python tools/generate_search_index.py
python tools/validate_evidence_index.py
python tools/validate_search_index.py
python tools/build_reference_snapshot.py
python tools/validate_reference_snapshot.py
```

`tools/build_reference_snapshot.py` は、常時稼働サービスを起動せずにCatalog・Collections・Relations・構造化Evidenceから、ローカルで再利用できる `catalog/reference-snapshot.json` と `generated/reference/reference-brief.md` を生成します。通常の参照ではこのSnapshotを使い、原文アクセスは明示的な再確認に限定します。詳細は [`docs/local-reference-navigator.md`](docs/local-reference-navigator.md) を参照してください。

旧外部検索サービスの実装・契約・運用資料は現行構成から削除しています。個人運用の参照経路はReference Snapshotに統一します。

`catalog/legacy-document-metadata.json` は過去のタグ/図版metadataを保持する移行用データであり、本文Sourceではありません。

## Generated figures

旧 `sources/markdown/images/` の再利用可能な図版は `generated/figures/legacy/` に移行済みです。図版はDerived Artifactであり、Source Factの正本ではありません。

## Human presentation routing

- Japanese: PortalからCanonical Drive Originalを直接開く。
- English: 日本語Source-faithful HTMLをPrimaryとし、Canonical Drive OriginalをSecondaryとして開ける。
- EnglishはQA / Deploy / read-back完了まで `DONE_JAPANESE_PRESENTATION` にしない。

## Validation

```bash
python tools/validate_skill_contracts.py
python tools/test_knowledge_foundation.py
python tools/test_knowledge_retrieval.py
python tools/test_asset_reference.py
python tools/validate_asset_catalog.py
python tools/validate_library.py
python tools/validate_relations.py
python tools/validate_collections.py
python tools/validate_generated_skills.py
python tools/validate_safe_pipeline.py
```

Validationは `sources/Original/` または `sources/markdown/` が再作成された場合も失敗します。

## Agent policy

- `AGENTS.md`
- `.ai/skills/resource-center-governance/SKILL.md`
- `.ai/skills/registered-source-grounding/SKILL.md`

通常変更は `work` Branch → Validation → Pull Request → `main` の順で行います。
