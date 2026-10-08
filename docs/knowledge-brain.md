# Knowledge Brain / Human Portal Architecture

## Identity and factual source

`RES-*` is the shared website/document/repository identity. `DOC-*` preserves the Document processing/Evidence identity. A unique Drive file ID identifies the canonical Original. `catalog/document-identities.json` maps all three without renaming, moving or copying Drive files. Existing DOC IDs are retained; historical Evidence RES IDs are restored where the registry still records them. Unregistered legacy Originals receive deterministic RES IDs.

Sources folder membership can be verified from the read-only connector; a known Drive URL alone is not proof that the Original was acquired or belongs to Sources. The one inherited resource that is still reachable but not in the registered Original inventory stays `PENDING_SOURCE_VERIFICATION`.

## Registration and presentation

`tools/register_knowledge_resource.py` stages catalog changes outside the repository, performs duplicate and identity checks, evaluates every resource for collections, builds candidate queues and both projections, verifies integrity, then applies the transaction with a lock and rollback. New intake is private unless an explicit `--public` metadata publication decision is supplied. Drive parent metadata must match canonical Sources. Document Original files must stay outside Git.

Document titles resolve manual override → native first-page/first-slide main heading → filename without extension. The extracted, overridden and displayed titles remain distinct. PDF extraction uses optional PyMuPDF or Poppler; PPTX uses native XML with presentation relationship order. No OCR or invented title is used. PDF page1 and PPTX slide1 are rendered once into a transient lossless PNG, then encoded as a full-page WebP (long edge1200px, quality85); codec-absent registration retains a verified static PNG. PPTX uses an isolated optional soffice profile with passive source preflight. Unsupported or active/network-dependent media stays pending. Images preserve the full page and are derived presentation artifacts, never Evidence.

A first-unit inspection does not complete language classification, English→Japanese rebuilding, full-source summary or deployment gates. Existing source-grounded summaries may be inherited only with their existing Source Note / Evidence basis. Intake cannot turn an input abstract into source-grounded facts merely by acquiring a heading.

Website titles are fetched at registration only: Article JSON-LD headline → article heading → visible h1 → og:title → HTML title → input → URL. No scheduled website title refresh is introduced. Fetches are bounded, preserve proxy/TLS and reject unsafe destinations/redirects.

## Collections and relations

Collections remain Reading Guides with RES-only, multi-membership entries and collection-specific roles. `catalog/collection-rules.json` separates specific anchors from broad supporting topics. A specific metadata anchor plus independent title or metadata corroboration is required for high-confidence additions. Existing reviewed roles are retained. Medium matches go to `collection-assignment-candidates.json`; a low match is normal `unassigned`, with a reason in `resource-assignments.json`.

A new Collection candidate requires at least three independently role-supported unassigned resources sharing a specific canonical topic, at least two suggested reading roles, and an explainable progression. Shared-topic words alone never provide role evidence. Role evidence and progression reasons remain private. `collection-candidates.json` and `relation-candidates.json` are review queues, not canonical knowledge. Regeneration retains approved/rejected decisions and closed history. Review and an explicit PR are required to promote a candidate. `relations.json` is never mutated by candidate generation.

## Separate projections

- `generated/ai/resource-index.json`: deterministic lightweight retrieval metadata, derived-summary classification, collection/relation references, and direct DOC/Drive/URL pointers. No thumbnails, CSS, operational trace or Source Note bodies.
- `catalog/document-presentation.json`: private document display model with full mapping.
- `tools/build_public_projection.py`: projects approved public-safe metadata through `security/public-schema.json`. Its public Document projection strips raw Drive IDs, filenames, title provenance, Evidence, internal state and topology. The Viewer derives the Original ID from an already approved canonical URL. The existing ban on private Drive metadata remains in place.

Document `domains` are presentation metadata. Approved documents may have `domains: []` when existing canonical metadata/source evidence cannot justify a registered domain. Non-empty values must be unique members of `taxonomy.domains`. Portal does not infer missing domains; unclassified documents stay in the list and may be selected with a Portal-only “未分類” filter.

AI flow is Compact Index → top3–5 resources → one graph hop → Evidence → Canonical Original when factual confirmation requires it. Hybrid ranking metadata is ready; no vector backend is added. Summaries are `source-grounded-derived`, useful for ranking and narrowing, never final factual grounding.

## Migration and verification

```sh
python tools/migrate_knowledge_brain.py --inventory /external/verified-drive-metadata.json
python tools/backfill_document_presentation.py --access-manifest /external/drive-acquisition-receipts.json
python tools/build_knowledge_brain.py
python tools/validate_knowledge_brain.py
python tools/build_public_projection.py --output /tmp/public-catalog
python tools/validate_safe_pipeline.py
```

Receipts contain authenticated connector acquisition paths outside Git; they are never copied into either repository. Backfill reports contain statuses and mapping IDs, no bearer download URLs or temporary binary paths. `reports/document-presentation-backfill.json` records actual acquired, extracted, rendered and pending counts. The migration report distinguishes metadata identity completion from Source-dependent backfill and deployment.

## Repository implementation references

`repository` is the third Resource kind for public GitHub source code used as an implementation reference. Canonical rows belong only to `catalog/resources.json` + shards. Register through `python tools/register_knowledge_resource.py repository --help`; agent intake uses `.ai/skills/register-repository/SKILL.md`. Website metadata is not required; canonical tags and optional topics carry retrieval signals. Offline intake remains Inbox / Unverified / Unknown and PENDING_SOURCE_VERIFICATION with no invented summary. Owner/name is derived from the root URL rather than stored as canonical metadata.

GitHub roots normalize trailing slash, `.git`, and HTTP to HTTPS. Nested URLs, credentials, ports, queries, fragments and encoded components are rejected. Duplicate identity is case insensitive. Repository compact category is null; Collections and Relations continue to use RES IDs and canonical graph edges.

`security/public-schema.json` generates `build/public-catalog/repositories.json` from visible Resources as a Repository-only public projection. It does not broaden Document summary publication. The Portal consumes this derived shape, never the private registry. CAS and FSR2 are explicitly selected implementation migrations; IDs, Collections and Relations are retained, Website-only fields are removed. Shared Site Icon caches remain private; public assets require actual references.

MVP excludes source/README mirrors, GitHub live dashboards, new classification axes and volatile canonical facts.
