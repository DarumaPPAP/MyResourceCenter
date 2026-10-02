# MyResourceCenter Knowledge Foundation v1.2

## Scope

このFoundationはMyResourceCenterをSource LibraryからKnowledge Infrastructureへ段階的に強化するための第一段階です。

この変更では以下だけを扱います。

- Catalog Schema v1.2
- `reviewState` / `useState` 分離
- Taxonomy Registry
- Website Source Note V1
- Source Integrity Baseline / Change Candidate
- Website Metadata Completeness Health
- deterministic Migration
- Existing Validation / Publication Firewall integration

Relations / Collections / Evidence / Search Index / Lineage / Portal Detail UXは後続PRの責務です。

## Catalog Schema v1.2

Schema contractは `catalog/schema-v1.2.json` に保持します。Websiteは `Tech` / `Idea` のCategoryを必須とし、flatな50 canonical Tagだけを `tags[]` に保存します。

Website Resourceは最低限、以下を構造化します。

- `id`
- `title`
- `url`
- `canonicalUrl`
- `kind`
- `reviewState`
- `useState`
- `confidence`
- `freshness`
- `category`
- `tags`

Author / Published Date / Summary等、旧Catalogから確定できないFactはMigration時に生成しません。

### State separation

`reviewState` はSourceそのものの確認状態です。

- Inbox
- Triaged
- Reviewed
- NeedsReview
- Archived

`useState` はKnowledge利用上の状態です。

- Reference
- ToTry
- Experimental
- Adopted
- Rejected
- Historical

Migration ruleは `tools/migrate_catalog_v1_to_v1_1.py` に固定します。

```text
Reviewed -> Reviewed + Reference
ToTry    -> Triaged  + ToTry
Inbox    -> Inbox    + Reference
Adopted  -> Reviewed + Adopted
```

## Taxonomy

正本は `catalog/taxonomy.json` です。

新規登録ではCanonical Valueを使用し、AliasをCatalogへ直接保存しません。Legacy Sourceの未知Tagは一括推測変換せずWarningとして残し、再確認時に段階的に正規化します。

```bash
python tools/validate_taxonomy.py
```

厳格なLegacy auditが必要な場合:

```bash
python tools/validate_taxonomy.py --strict-legacy-tags
```

## Website Source Note V1

保存先:

```text
sources/websites/notes/<RESOURCE_ID>.md
```

Template:

```text
.ai/skills/register-website/references/website-source-note-v1.md
```

Source本文に存在するFactのみを保持し、存在しないSectionを一般論で埋めません。単純Reference Page / GitHub Repository / API Index / Product Top Page / 本文取得不能 / 極端に短いSourceは `sourceNote: null` を許容します。

## Source Integrity

Registry:

```text
catalog/source-integrity.json
```

Checker:

```bash
python tools/check_source_integrity.py
```

明示的に未登録Baselineを作成するMaintenance操作:

```bash
python tools/check_source_integrity.py --write-baseline
```

Change State:

- `Unchanged`
- `PossibleChange`
- `Changed`
- `Unavailable`
- `Unknown`

ETag / Last-Modified / Final URLだけの変更は `PossibleChange` です。Website本文Fingerprintにも差分がある場合に `Changed` 候補になります。

Source IntegrityはUpdate Candidateを生成するだけで、Knowledge本文を自動変更しません。

## Health

```bash
python tools/generate_health_report.py
```

Website Metadata Completenessを計測し、不足FieldをNeeds Attentionとして表示します。

Healthは改善余地を見る指標であり、ValidationやMerge Gateではありません。

## Validation

PR CIでは以下を順に実行します。

```bash
python tools/test_knowledge_foundation.py
python tools/validate_catalog_schema.py
python tools/validate_taxonomy.py
python tools/migrate_catalog_v1_to_v1_1.py --check
python tools/validate_library.py
python tools/validate_safe_pipeline.py
```

Publication Firewallはallowlist-onlyを維持します。Portalへ出すTaxonomyもpublic-safe projectionのみで、`sourceNote` とPrivate Markdown本文は公開対象外です。

## Migration safety

Migrationは以下を保証します。

- 既存Resource IDを変更しない
- 既存Resourceを追加・削除しない
- 旧statusを明文化されたRuleだけで分離する
- 未確認のAuthor / Published Date / Engine / Language等を生成しない
- 再実行して差分が発生しないdeterministic migrationとする

```bash
python tools/migrate_catalog_v1_to_v1_1.py --check
```

`--check` がPASSする状態をchecked-in Catalogの正規状態とします。
