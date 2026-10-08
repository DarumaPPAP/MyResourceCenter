# Catalog

MyResourceCenterを探索・Routingするための機械可読Indexです。Document Original本文はここには保存しません。

- `original-storage.json`: Google Drive `/Sources` のCanonical Storage contract。
- `originals.json`: Legacy 28 documentsのDrive file ID / URL inventory。
- `resources.json` + `resources-*.json`: Source Registry。
- `websites.json` + `websites-*.json`: Website Registry。
- `assets.json`: Asset-unit Reference Registry。Asset本文はここへ保存しない。
- `asset-schema-v1.json`: Asset Catalog schema / path contract。
- `legacy-document-metadata.json`: Markdown時代に生成されたDocument tags / figure metadataの移行用metadata。本文Sourceではない。
- `evidence.json`: `sources/evidence/*` から再生成するEvidence Index。
- `search-index.json`: Evidence Indexから再生成する検索Index。
- `reference-snapshot.json`: Catalog metadata・Relations・構造化Evidenceから再生成する個人運用向けのローカル参照Snapshot。原文本文は含めない。
- `meta.json`: Registry / derived asset counts。

## Source hierarchy

```text
Google Drive Original      = factual Source of Truth
Catalog                    = identity / routing / taxonomy
sources/evidence/          = QA / traceability
legacy-document-metadata   = migration metadata only
generated/figures/         = derived visual assets
Portal HTML                = Human presentation
Generated Skill            = compressed derived aid
Reference Snapshot         = local navigation / candidate selection aid
Asset/                     = native Asset reference vault
catalog/assets.json        = Asset identity / policy / shallow inventory summary
```

`legacy-document-metadata.json` 内に旧 `sources/markdown/...` pathが残っていても、それはmigration provenanceであり実ファイルへのactive dependencyではありません。Validatorは画像参照を `generated/figures/legacy/` へ解決します。

## Knowledge Brain contracts

`knowledge-brain-schema.json` is the additive shared Resource contract. `document-identities.json` preserves DOC↔RES↔Drive mapping; `resource-assignments.json` records one evaluation per Resource. `collection-assignment-candidates.json`, `collection-candidates.json`, and `relation-candidates.json` never promote themselves to canonical knowledge. `document-presentation.json` is private; publish only the generated allowlist projection. `generated/ai/resource-index.json` is separate private retrieval metadata with Original pointers and summary classification. See `docs/knowledge-brain.md`.

## Repository implementation references

`repository` is the third Resource kind for public GitHub source code used as an implementation reference. Canonical rows belong only to `catalog/resources.json` + shards. Register through `python tools/register_knowledge_resource.py repository --help`; agent intake uses `.ai/skills/register-repository/SKILL.md`. Website metadata is not required; canonical tags and optional topics carry retrieval signals. Offline intake remains Inbox / Unverified / Unknown and PENDING_SOURCE_VERIFICATION with no invented summary. Owner/name is derived from the root URL rather than stored as canonical metadata.

GitHub roots normalize trailing slash, `.git`, and HTTP to HTTPS. Nested URLs, credentials, ports, queries, fragments and encoded components are rejected. Duplicate identity is case insensitive. Repository compact category is null; Collections and Relations continue to use RES IDs and canonical graph edges.

`security/public-schema.json` generates `build/public-catalog/repositories.json` from visible Resources as a Repository-only public projection. It does not broaden Document summary publication. The Portal consumes this derived shape, never the private registry. CAS and FSR2 are explicitly selected implementation migrations; IDs, Collections and Relations are retained, Website-only fields are removed. Shared Site Icon caches remain private; public assets require actual references.

MVP excludes source/README mirrors, GitHub live dashboards, new classification axes and volatile canonical facts.
