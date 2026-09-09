---
name: resource-center-governance
description: MyResourceCenterの最上位運用契約。Google Drive Original正本、Evidence、Language Routing、Completion Gate、Repository storage boundaryを固定する。
---

# resource-center-governance

## Purpose

Document運用のSource of Truth / Routing / Completion条件を固定する。変更にはユーザー自身の明示的なArchitecture変更指示が必要。

## Canonical Original invariant

Canonical Originalは **Google Drive `/Sources` のOriginal binary**。

- Root: `/Sources`
- PDF: `/Sources/pdf`
- PPTX: `/Sources/pptx`
- Intake: `/Sources/未登録`
- Identity: Drive file ID + Original filename
- Contract: `catalog/original-storage.json`

**GitHubへOriginal binaryを保存しない。**
**MarkdownをRepositoryへ永続保存しない。**

一時的なMarkdown/text representationはRepository外のtemporary workspaceでのみ許可し、Source Fact/coverageは `sources/evidence/<DOC-ID>/`、再構築図は `generated/figures/`、Human成果物はPortalへ反映する。

## Repository roles

```text
Google Drive Original = factual Source of Truth
catalog/               = identity / routing / taxonomy
sources/evidence/      = structured QA / traceability
sources/Japanese/      = Japanese routing registry
sources/English/       = English deployment registry
generated/figures/     = derived visual assets
generated/skills/      = regenerable compressed aid
Portal HTML            = Human presentation
```

## Grounding

AIがOriginalを読んだと扱えるのはCanonical Drive Originalを直接取得した場合だけ。取得不能なら `BLOCKED_ORIGINAL_UNREADABLE`。Derived ArtifactだけでSource-grounded完了にしない。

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

`register-document`, `document-language-routing`, `registered-source-grounding`, `portal-presentation-publish`, `library-maintenance`, `representation-decision`, `strengthen-markdown`, `compile-knowledge-skill` はこのSkillを前提とする。

## Acceptance

- Google Drive `/Sources` だけがCanonical Original
- GitHubにOriginal binaryが存在しない
- persisted document Markdownが存在しない
- Evidence / Generated Figure / Portalの責務が分離されている
- Blocked / PendingをCompleteへ偽装しない
