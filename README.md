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
  └─ tools/                           ← validation / indexing / projection
        ↓
MyResourceCenter-Portal               ← Human presentation
```

Repositoryには **Original PDF/PPTX binaryを保存しません**。Document本文の **persisted Markdown copyも保存しません**。一時的なMarkdown/text representationがBuild中に必要な場合は実行環境内だけで扱い、Evidence/Portalへの反映後に破棄します。

Canonical storage contract: `catalog/original-storage.json`

## Grounding

登録資料を根拠として作業するときはCatalog/RegistryからDrive file IDを解決し、Google Drive Originalを直接参照します。

```text
Catalog / Registry / Evidence / Generated Skill
        ↓ locate
Google Drive Original
        ↓ mandatory grounding
Answer / Analysis / Design / Code / Quiz / Document
```

Derived ArtifactだけでOriginal-grounded完了にしません。Originalを取得できなければ `BLOCKED_ORIGINAL_UNREADABLE` です。

## Evidence and search

検索・Evidence IndexはMarkdown本文ではなく `sources/evidence/<DOC-ID>/` の構造化Workspaceから再生成します。

```bash
python tools/generate_evidence_index.py
python tools/generate_search_index.py
python tools/validate_evidence_index.py
python tools/validate_search_index.py
```

The read-only Knowledge/RAG service is the external retrieval boundary. It returns lexical-baseline evidence with citations, `source_revision`, `index_revision`, and server-side ACL trimming; it never generates the final answer. See [`docs/knowledge-retrieval-service-v1.md`](docs/knowledge-retrieval-service-v1.md).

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
