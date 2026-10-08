---
name: resource-center-governance
description: MyResourceCenterの最上位運用契約。KnowledgeLibraryのSources/Assets/Logs、Restricted境界、Google Drive Original正本、Evidence、Language Routing、Completion Gateを固定する。
---

# resource-center-governance

## Purpose

KnowledgeLibraryとRepositoryのSource of Truth / Artifact / Operational Evidence / Publication境界を固定する。変更にはユーザー自身の明示的なArchitecture変更指示が必要。

## Knowledge Brain contract

Identity / registration / Collection / Relation candidate / AI compact / Human projectionの共通契約は `.ai/skills/resource-center-governance/references/knowledge-brain-contract.md`。Consumer SkillはこのReferenceを読み、同じLogicを重複実装しない。

Google Driveは **STRICT READ ONLY**。Read / List / Metadata inspection / Original retrieval / Content inspection / First-page extractionのみ許可。Rename / Move / Delete / Upload / Overwrite / Permission change / Sharing change / Folder restructuringは禁止する。既存Intake移動手順よりこのRead-only契約を優先する。

## KnowledgeLibrary topology

機械可読な正本は `catalog/knowledge-library.json`。

```text
KnowledgeLibrary/
├─ Sources/   = 読む・根拠にするDocument Original
├─ Assets/    = 使う・展開する・解析するArtifact
└─ Logs/      = Run / Failure / Eval / Improvement Evidence

KnowledgeLibrary_Restricted/
└─ Logs/      = 機密情報を含む可能性があるOperational Evidence
```

## Canonical Document Original invariant

DocumentのCanonical Originalは **Google Drive `KnowledgeLibrary/Sources` のOriginal binary**。

- Root: `KnowledgeLibrary/Sources`
- PDF: `KnowledgeLibrary/Sources/pdf`
- PPTX: `KnowledgeLibrary/Sources/pptx`
- Intake: `KnowledgeLibrary/Sources/未登録`
- Identity: Drive file ID + Original filename
- Contract: `catalog/original-storage.json`

**GitHubへOriginal binaryを保存しない。**
**MarkdownをRepositoryへ永続保存しない。**

## Asset invariant

実物Artifactの正本は **Google Drive `KnowledgeLibrary/Assets`**。Repository `Asset/` は、ライセンス・所有権・AI利用条件を確認したうえで明示的に作る任意の解析Snapshot。

Drive ArtifactをGitへ自動Mirrorしない。Asset本文はDocument Source Factの代替ではない。

## Log invariant

`KnowledgeLibrary/Logs` はOperational / self-improvement Evidence。Run/Failure/EvalからImprovement Candidateを作れるが、**LogからPolicy/Skill/Workflowを直接自己変更しない**。変更はValidation可能なIssue/PRへ昇格させる。

Credential、Private Project情報等を含む可能性があるLogは `KnowledgeLibrary_Restricted/Logs` へRoutingする。

## Repository roles

```text
KnowledgeLibrary/Sources = factual Document Original Source of Truth
KnowledgeLibrary/Assets  = canonical reusable/inspectable artifacts
KnowledgeLibrary/Logs    = operational improvement evidence
KnowledgeLibrary_Restricted = sensitive/non-public evidence
catalog/                 = private identity / routing / taxonomy / candidates / Drive topology
generated/ai/            = derived compact AI retrieval projection (not public Portal metadata)
sources/evidence/        = structured QA / traceability
sources/Japanese/        = Japanese routing registry
sources/English/         = English deployment registry
Asset/                   = optional license-approved analyzable snapshots
generated/figures/       = derived visual assets
generated/skills/        = regenerable compressed aid
Portal HTML              = Human presentation
```

## Public boundary

MyResourceCenter-Portalへ出せるのはallowlistされた **Sources-derived public-safe metadata / Human Presentation** だけ。

次はPublic projection禁止:

- KnowledgeLibrary/Assets
- KnowledgeLibrary/Logs
- KnowledgeLibrary_Restricted
- Drive folder IDs / internal topology metadata
- Private Asset analysis / operational traces
- Raw driveId / Original filename / title provenance / internal source or thumbnail state

`catalog/document-identities.json` とfull `catalog/document-presentation.json` はprivate。Public presentationは共有契約のallowlistを通し、承認済みCanonical URLとsafe thumbnailだけを公開する。

## Grounding

AIがDocument Originalを読んだと扱えるのはCanonical Drive Originalを直接取得した場合だけ。取得不能なら `BLOCKED_ORIGINAL_UNREADABLE`。Derived ArtifactだけでSource-grounded完了にしない。

Tool / Connector制約はArchitectureを変更しない。

## Language routing

Original本文の主要説明言語で判定する。確認不能なら `LANGUAGE_UNVERIFIED` としてRoutingを停止する。

Japanese:
`SRC → LANG → CAT → PTR → DONE_ORIGINAL`

English:
`SRC → LANG → MAP → TXT → VIS → NOTE → REP → HTML → QA → DEPLOY → CAT → DONE_JAPANESE_PRESENTATION`

English rebuild未完了は `PENDING_JAPANESE_PRESENTATION`。Deploy/read-back未完了は `PENDING_DEPLOY`。

## No silent fallback

- Original取得不能 → `BLOCKED_ORIGINAL_UNREADABLE`
- Language未確認 → `LANGUAGE_UNVERIFIED`
- English rebuild未完了 → `PENDING_JAPANESE_PRESENTATION`
- Deploy未確認 → `PENDING_DEPLOY`

Required stepをDerived Artifactで代替してCompleteにしない。

## Required consumers

`register-document`, `register-website`, `register-repository`, `document-language-routing`, `registered-source-grounding`, `portal-presentation-publish`, `library-maintenance`, `representation-decision`, `strengthen-markdown`, `compile-knowledge-skill`, `asset-library-intake`, `improvement-log` はこのSkillを前提とする。

## Acceptance

- KnowledgeLibrary配下がSources / Assets / Logsとして明示される
- Document Canonical OriginalはKnowledgeLibrary/Sourcesだけ
- Drive AssetsはCanonical Artifact、Git Assetは任意Snapshot
- LogsはEvidenceでありPolicy正本ではない
- Restricted / Assets / LogsがPortalへ公開されない
- GitHubにOriginal binaryが存在しない
- persisted document Markdownが存在しない
- Blocked / PendingをCompleteへ偽装しない
