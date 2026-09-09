---
name: resource-center-governance
description: MyResourceCenterの最上位運用契約。Google Drive Originalを正本とし、Language Routing、Grounding、Completion Gate、Derived Artifact境界を固定する。
---

# resource-center-governance

## Purpose

MyResourceCenterのDocument運用で、個別Skill・Tool制約・一時的な実装都合によってSource of Truth / Routing / Completion条件が変わることを禁止する。

次を変更するときはユーザー自身の明示的な方針変更が必要。

- Canonical Original Storage
- Japanese / English Routing
- AI Grounding Source
- Completion Gate
- Derived ArtifactのEvidence境界

## Precedence

```text
Explicit user instruction
  > resource-center-governance
  > task-specific Skill
  > Catalog / Registry / README / Generated Skill
  > Source content
  > AI inference
```

## Canonical Original invariant

Canonical Originalは**Google Drive `/Sources` に保存されたOriginal binary**。

```text
Google Drive
└─ Sources/
   ├─ pdf/
   ├─ pptx/
   └─ 未登録/
```

Canonical identityはDrive file ID + Original filenameを基本とし、`catalog/original-storage.json` で解決する。

GitHubの責務はCatalog / Knowledge / Presentation metadata / Evidence / Tooling。`sources/Original/` に残るBinaryはLegacy mirrorでありCanonicalではない。

## Tool limitation is not architecture

Tool / ConnectorがGoogle Drive Originalを取得できないことを理由にCanonical Storageを変更しない。

```text
Canonical Drive Original exists
        ↓
Tool can fetch exact binary?
  ├─ yes → continue
  └─ no  → BLOCKED_ORIGINAL_UNREADABLE
```

禁止:

- Driveを読めないからGitHub/LFSをCanonicalに変更
- Markdown / Portal HTML / SummaryをOriginal扱い
- Legacy GitHub mirrorだけでOriginal-grounded完了にする
- Tool都合だけでStorage / Evidence hierarchyを書き換える

## Exact-original grounding

AIがOriginalを読んだと扱えるのは、Catalogから解決したCanonical Drive Originalの実体Binaryを取得できた場合だけ。

取得不能時は `BLOCKED_ORIGINAL_UNREADABLE` とし、Derived ArtifactだけでSource-grounded完了にしない。

## Language classification invariant

Language RoutingはOriginal本文の主要説明言語で判定する。Filename / title / event名 /既存分類はHintにのみ使用可能。

Original本文を確認できない場合:

```text
LANGUAGE_UNVERIFIED
→ Routing停止
```

## Japanese route

```text
SRC → LANG → CAT → PTR → DONE_ORIGINAL
```

Japanese OriginalはDefault再生成せず、PortalからCanonical Drive Originalを直接開けるようにする。

## English route

```text
SRC → LANG → MAP → TXT → VIS → NOTE → REP → HTML → QA → DEPLOY → CAT
    → DONE_JAPANESE_PRESENTATION
```

English Originalは日本語Source-faithful HTML PresentationをDeployし、PortalにはCanonical Drive Originalへの戻り導線も持たせる。

未完成Englishは `PENDING_JAPANESE_PRESENTATION`、Deploy未確認は `PENDING_DEPLOY` とする。

## Derived artifact boundary

```text
Google Drive Original    = factual Source of Truth
GitHub Catalog/Registry  = identity / routing
Evidence                 = QA / traceability
Portal HTML              = Human presentation
Markdown                 = build intermediate / legacy derived
Generated Skill          = compressed derived aid
GitHub Original mirror   = legacy copy only
```

Derived ArtifactやGitHub mirrorはOriginalの代替Evidenceへ昇格しない。

## Required consumers

- `register-document`
- `document-language-routing`
- `registered-source-grounding`
- `portal-presentation-publish`
- `library-maintenance`
- `representation-decision`
- `strengthen-markdown`
- `compile-knowledge-skill`

## Acceptance

- Canonical OriginalがGoogle Drive `/Sources` に一意に定義されている
- GitHub `sources/Original/` はLegacy mirrorでありCanonicalではない
- Tool制約でStorage policyが変わらない
- Language未確認時に推測Routingしない
- Englishは日本語HTML DeployまでDONEにならない
- Derived ArtifactをOriginal代替にしない
- Blocked / Pending状態をCompleteへ偽装しない
