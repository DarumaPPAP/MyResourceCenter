# Knowledge Brain / Human Portal Implementation Plan

> **For agentic workers:** Use superpowers:executing-plans for integration and dispatch independent title adapters through superpowers:dispatching-parallel-agents. The user supplied the agreed specification and requested continuous implementation through reviewable PRs.

**Goal:** RES/DOC/Drive、登録、Collection候補、AI索引、公開Projection、静的Portalを合意済み仕様へ整合させる。
**Architecture:** 既存ShardとEvidence IDを維持し、Document identity registryを追加する。Canonical catalogからAI専用Compact Indexとallowlist制御したDocument Presentationを別々に生成する。候補QueueはCanonical Relation/Collectionから分離する。
**Tech Stack:** Python 3.12、標準ライブラリ、利用可能なPDF renderer、既存HTML/CSS/JavaScript。
**Spec:** ../specs/2026-09-30-knowledge-brain-human-portal.md

## Global Constraints
- Canonical OriginalはGoogle Drive KnowledgeLibrary/Sources。DriveはRead Only。
- Original binary・本文MarkdownをGitへ保存しない。
- mainへ直接pushしない。Mergeしない。
- Framework Migration・大規模Dependency・Vector DBを追加しない。
- 既存33件の検証を維持し、Validatorを弱めない。
- Private field / Evidence / Drive topology / Credentialは公開しない。
- Source未取得・renderer未利用を完了と報告しない。

## Review Focus
- 同名の別Drive Original、既存Evidence DOC IDを上書きせず、重複Drive IDは拒否する。
- 汎用Tagのみの一致、曖昧な近接テーマをHighへ昇格させない。
- 画像だけのPDF、壊れたPDF/PPTX、renderer不在は明示Fallback/Pendingになる。
- Source由来Title/Summary/URL内の不正入力、private fieldの再帰的漏洩を防ぐ。
- 単純な本文取得とfirst-page取得を混同せず、根拠と完了状態を区別する。

## Task 1: Identity / governance
**Files:** catalog/knowledge-brain-schema.json, catalog/document-identities.json, tools/resource_identity.py, tools/test_resource_identity.py, docs/knowledge-brain.md, .ai/skills/{resource-center-governance,register-document,register-website,library-maintenance,portal-presentation-publish}/SKILL.md
**Interfaces:** `migrate_identity(resources, originals, legacy, evidence_states) -> (resources, identities, report)`; identity fields resourceId/documentId/driveId/canonicalUrl/filename/sourceFormat/sourceStatus/titleOverride/extractedTitle/displayTitle/titleProvenance/thumbnail/thumbnailStatus.
- [ ] RED: stable existing RES/DOC, unique Drive identity, orphan Original RES issuance, repeated migration idempotence, duplicate rejection.
- [ ] GREEN: implement deterministic mappings, preserve legacy Evidence DOC IDs and existing RES IDs, isolate topology.
- [ ] Update shared architecture contract and five consumer Skills; forbid Drive move inherited from old intake skill.
- [ ] Verify new tests plus baseline identity/catalog/collection validators.

## Task 2: Collection / candidate lifecycle / AI compact
**Files:** tools/collection_assignment.py, tools/knowledge_brain.py, tools/test_knowledge_brain.py, tools/validate_knowledge_brain.py, catalog/collection-rules.json, catalog/resource-assignments.json, catalog/collection-candidates.json, catalog/relation-candidates.json, generated/ai/resource-index.json
**Interfaces:** `evaluate(resource, collections, rules) -> assignment`; `backfill(resources, collections, rules) -> (collections, assignments, candidates, report)`; `build_compact(resources, identities, collections, relations) -> dict`.
- [ ] RED: high/OIT, ambiguous/medium, no match/unassigned, multi-membership, candidate isolation, source pointers, no UI/private payload in compact.
- [ ] GREEN: precision-first rules, per-resource evaluation, review queues, idempotent high-only backfill; retain reviewed roles and canonical Relations unchanged.
- [ ] Generate AI projection with explicit summary provenance; no summary masquerades as Original.
- [ ] Verify candidate references, roles, registration evaluation coverage and deterministic rebuild.

## Task 3: Title / thumbnail / registration
**Files:** tools/document_presentation.py, tools/website_title.py, tools/register_knowledge_resource.py, tools/test_document_presentation.py, tools/test_website_title.py, tools/test_register_knowledge_resource.py, catalog/document-presentation.json
**Interfaces:** `resolve_title(filename, extracted_title=None, title_override=None) -> dict`; `inspect_original(path, *, filename, document_id, output_dir, title_override=None) -> dict`; `resolve_website_title(html, input_title='', url='') -> dict`.
- [ ] RED: native PDF/PPTX heading, override, corrupt file/filename fallback, page-1 thumbnail/fallback, structured headline/article/h1/og/title/input/URL order.
- [ ] GREEN: use actual local Original only; preserve its sha256 and first-unit provenance; unsupported renderer stays PENDING.
- [ ] Registration orchestrates identity/duplicate, summary provenance, Collection and Relation candidate evaluation, regenerated indices, validation.
- [ ] Retrieve registered Drive Originals where possible; persist metadata and derived thumbnails only. Document transport/render limits individually.

## Task 4: Public projection / Human Portal
**Files:** security/public-schema.json, tools/build_public_projection.py, tools/test_knowledge_projection.py; Portal catalog/document-presentation.json, catalog/resources.json, catalog/collections.json, assets/{catalog.js,site.css,documents.css,home.css,trend.css}, {index,documents,document,websites,collections,collection,trend}.html, tools/test_human_portal.cjs, tools/validate_portal.py
**Interfaces:** safe document-presentation fields resourceId/documentId/title/sourceFormat/thumbnail/engine/level/tags/canonicalUrl. driveId remains private: existing security forbids raw Drive metadata, Viewer derives Original ID from already approved canonical URL.
- [ ] RED: projection excludes recursive secrets/private fields; asset path restricted; all document identities resolve; functional browsing uses projection.
- [ ] GREEN: extend allowlist with presentation-only safe fields, retain forbidden fields/scanner, validate rather than copy private catalogs.
- [ ] Implement technical home visual, thumbnail/title-first documents, dense websites, image-free grouped Reading Paths, editorial trends.
- [ ] Verify HTTP requests, desktop/mobile, light/dark, keyboard, filters, contain/lazy/fallback and Viewer Original navigation.

## Task 5: Validation / review / PR
**Files:** .github/workflows/validate-library.yml; Portal .github/workflows/validate-portal.yml; reports/knowledge-brain-migration.md
- [ ] Run all 33 recorded startup commands plus new tests/validators; do not promote existing warnings.
- [ ] Independent whole-branch review; fix material findings and rerun appropriate suite.
- [ ] Create Knowledge repo PR, then dependent Portal PR with Japanese scope/dependency/validation/migration impact; attach both to chat.
- [ ] Confirm PR CI; keep Blocked/Pending external operations distinct from completed work.
