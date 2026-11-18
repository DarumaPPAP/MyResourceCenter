# MyResourceCenter

技術資料・Webサイト・Reference Asset・Agent Evidenceを管理する **Original-first Resource Center** です。

## Canonical architecture

Google Drive側の機械可読構成は catalog/knowledge-library.json を正本にします。

~~~text
Google Drive
├─ KnowledgeLibrary/
│  ├─ Sources/                         ← Canonical Document Original
│  │  ├─ pdf/
│  │  ├─ pptx/
│  │  └─ 未登録/
│  ├─ Assets/                          ← Reusable / inspectable artifacts
│  │  ├─ 00_Inbox/
│  │  └─ Unity/UnityPackages/{Tools,Shaders,Other}/...
│  └─ Logs/                            ← Run / Failure / Eval / Improvement Evidence
└─ KnowledgeLibrary_Restricted/        ← Sensitive / non-public evidence
        ↓
MyResourceCenter
├─ catalog/                            ← identity / routing / topology / taxonomy
├─ sources/evidence/                   ← structured source coverage / QA
├─ sources/Japanese/                   ← Japanese presentation registry
├─ sources/English/                    ← English→Japanese deployment registry
├─ generated/figures/                  ← reusable derived figures
├─ generated/skills/                   ← regenerable Agent aids
├─ sources/websites/                   ← Website Source Notes
├─ Asset/                              ← optional license-approved analyzable snapshots
└─ tools/                              ← validation / indexing / projection
        ↓ allowlist-only public projection
MyResourceCenter-Portal                ← Human presentation
~~~

Document Originalの唯一の正本は **Google Drive KnowledgeLibrary/Sources**。RepositoryにはOriginal PDF/PPTX binaryやDocument本文のpersisted Markdown copyを保存しません。

- Full Drive topology: catalog/knowledge-library.json
- Document storage contract: catalog/original-storage.json

## Knowledge Brain / Human Portal

Website / Document / Repositoryは共通`RES-*`で探索し、Documentは`DOC-*`とCanonical Drive IDへ直接到達できます。CollectionはReading Guide、Relation/New Collectionはreview-only candidateとして扱います。

- Architecture / CLI / status: [docs/knowledge-brain.md](docs/knowledge-brain.md)
- AI Compact Index: `generated/ai/resource-index.json`
- DOC↔RES↔Drive: `catalog/document-identities.json`
- Collection evaluation / review queues: `catalog/resource-assignments.json`、`catalog/*candidates.json`
- Human Document Projection: `catalog/document-presentation.json` → allowlist-only public projection
- Actual backfill status: `reports/document-presentation-backfill.json`

```sh
python tools/build_knowledge_brain.py
python tools/validate_knowledge_brain.py
python tools/register_knowledge_resource.py document --help
python tools/register_knowledge_resource.py website --help
```

## Sources

KnowledgeLibrary/Sources は「読む・根拠にする」Document Originalです。

~~~text
Sources/
├─ 未登録/
├─ pdf/
└─ pptx/
~~~

Source Fact/coverageは sources/evidence/<DOC-ID>/、公開用PresentationはPortalへ分離します。

## Assets

KnowledgeLibrary/Assets は「使う・展開する・解析する」実物Artifactの保管庫です。

Repository Asset/ は別レイヤーで、ライセンス・所有権・AI利用条件が確認された場合にだけ作る **任意の解析Snapshot**。Drive ArtifactをGitへ自動Mirrorしません。

Unity packageの例:

~~~text
KnowledgeLibrary/Assets/Unity/UnityPackages/
├─ 00_Inbox/
├─ Tools/
├─ Shaders/
│  ├─ Lighting/
│  ├─ Effects/
│  ├─ PostProcess/
│  ├─ Environment/
│  └─ VFX/
└─ Other/
~~~

取込規約は .ai/skills/asset-library-intake/SKILL.md、Git Snapshot側の詳細は Asset/README.md と docs/asset-reference-system.md を参照してください。

## Logs / self-improvement evidence

KnowledgeLibrary/Logs はUnityAgent / Codex等の自己改善Evidence用です。

~~~text
Logs/{UnityAgent,Codex,Other}/
├─ Runs/
├─ Failures/
├─ Evals/
└─ Improvements/
~~~

LogsはPolicy正本ではありません。Run/Failure/Eval → Improvement Candidate → Review/Validation → Issue/PR → Policy/Implementation の順で昇格させます。

Sensitiveな内容は KnowledgeLibrary_Restricted/Logs へRoutingします。詳細は .ai/skills/improvement-log/SKILL.md。

## Grounding

通常の探索・回答ではCatalog/Evidenceから生成したローカルReference Snapshotを先に使います。Snapshotにない情報、古い情報、原文ページ/スライド確認が必要な場合だけDrive Originalを直接参照します。

Derived ArtifactだけでOriginal-grounded完了にしません。Originalを取得できなければ BLOCKED_ORIGINAL_UNREADABLE。

## Human presentation / public boundary

- Japanese: PortalからCanonical Drive Originalを直接開く。
- English: 日本語Source-faithful HTMLをPrimaryとしCanonical Drive OriginalをSecondaryにする。
- Public projectionはallowlist-only。
- KnowledgeLibrary/Assets / Logs / KnowledgeLibrary_Restricted はPortalへ公開しない。

## Validation

~~~bash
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
~~~

Validationは旧 sources/Original/ / sources/markdown/ の再生成、KnowledgeLibrary contractの不整合、Public boundary違反も失敗扱いにします。

## Agent policy

- AGENTS.md
- .ai/skills/resource-center-governance/SKILL.md
- .ai/skills/asset-library-intake/SKILL.md
- .ai/skills/improvement-log/SKILL.md

変更は最新 main → 専用Branch → Validation → Pull Request → Merge の順で行います。

## Repository implementation references

`repository` is the third Resource kind for public GitHub source code used as an implementation reference. Canonical rows belong only to `catalog/resources.json` + shards. Register through `python tools/register_knowledge_resource.py repository --help`; agent intake uses `.ai/skills/register-repository/SKILL.md`. Website metadata is not required; canonical tags and optional topics carry retrieval signals. Offline intake remains Inbox / Unverified / Unknown and PENDING_SOURCE_VERIFICATION with no invented summary. Owner/name is derived from the root URL rather than stored as canonical metadata.

GitHub roots normalize trailing slash, `.git`, and HTTP to HTTPS. Nested URLs, credentials, ports, queries, fragments and encoded components are rejected. Duplicate identity is case insensitive. Repository compact category is null; Collections and Relations continue to use RES IDs and canonical graph edges.

`security/public-schema.json` generates `build/public-catalog/repositories.json` from visible Resources as a Repository-only public projection. It does not broaden Document summary publication. The Portal consumes this derived shape, never the private registry. CAS and FSR2 are explicitly selected implementation migrations; IDs, Collections and Relations are retained, Website-only fields are removed. Shared Site Icon caches remain private; public assets require actual references.

MVP excludes source/README mirrors, GitHub live dashboards, new classification axes and volatile canonical facts.

## Portal public catalog synchronization

After a successful `Validate Resource Library` run on `main`, `.github/workflows/sync-portal-public-catalog.yml` downloads the **validated** allowlist-only `public-catalog-pr4` artifact. It checks that the validated source SHA is still `main`, then asks `MyResourceCenter-Portal` to import the public projection. Changes go to a single reviewable Portal PR (`sync/mrc-public-catalog`); nothing is auto-merged or deployed from this repository.

**One-time cross-repository authorization:** install a dedicated GitHub App on `DarumaPPAP/MyResourceCenter-Portal` with **Contents: read/write** and **Pull requests: read/write**, and set these two **MyResourceCenter Actions secrets**:

- `MRC_PORTAL_APP_ID`: installed GitHub App ID
- `MRC_PORTAL_APP_PRIVATE_KEY`: that App's private key (PEM)

Do not use the repository-scoped `GITHUB_TOKEN` to write to the other repository. Without these secrets the sync workflow cannot open Portal PRs; a passing Resource Center validation alone does **not** imply a successful Portal update. Review the Portal PR and its full CI before merge/deploy. Private Resource rows, source notes, original documents, evidence, and logs never cross the public projection boundary.

The Portal importer uses legacy static catalog shards for compatibility. New Website/Repository public metadata and approved Collection memberships are automatically handled. Changes to the original Document inventory require a separate reviewed migration and make the importer fail explicitly; they must never silently bypass the Portal's Drive inventory checks.

## Required Website Site Icons

Every public Website host must have a valid local PNG in `assets/generated/site-icons/<host>.png`.
The private `catalog/site-icon-provenance.json` records whether each image was
obtained directly from the source website (`site-provided`), fetched as a
**last resort** from a favicon API (`provider`, with Google S2 or DuckDuckGo
recorded separately), or deterministically generated (`generated`). It also
records SHA-256 and the most recent acquisition outcome. An API result is
**not proof of the site's official logo**: providers can return generic icons.
The initial generated assets are **not** claimed to be official favicons.

```bash
python tools/site_icon.py audit --strict
python tools/site_icon.py backfill
python tools/site_icon.py backfill --refresh-generated
python tools/site_icon.py backfill --refresh
```

A fetch failure never overwrites a previously verified site-provided image.
For missing source favicons, a bounded GitHub Actions backfill tries fixed
HTTPS Google S2 and DuckDuckGo endpoints. Reject unsupported/non-raster and
under-32px results; cache accepted PNGs locally. Browser visitors never request
the provider endpoints directly. These services are **not supported contractual
APIs**, so the flow remains functional when they fail. `provider` icons must
never be reported as confirmed source-provided favicons.

Do not add network fetching to PR validation. The Portal consumes only validated
public PNG files; acquisition provenance remains private in MyResourceCenter.
