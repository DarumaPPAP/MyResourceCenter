---
name: resource-center-governance
description: MyResourceCenterの最上位運用契約。Original正本、Git LFS、言語Routing、完了Gate、Tool制約時のFailure behaviorを固定し、個別Skillの解釈差や暗黙Fallbackを禁止する。
---

# resource-center-governance

## Purpose

MyResourceCenterのDocument運用で、個別Skill・Tool制約・一時的な実装都合によって**Source of Truth / Routing / Completion条件が変わることを禁止**する。

このSkillはDocument系Skillの共通Invariantであり、次を変更するときはユーザー自身の明示的な方針変更が必要。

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

Task-specific SkillがこのSkillと矛盾する場合は、このSkillを優先し矛盾を修正対象として報告する。

## Canonical Original invariant

Canonical Originalは**GitHub repository `DarumaPPAP/MyResourceCenter` の `sources/Original/` に登録された元資料本体**。

```text
MyResourceCenter
└─ sources/Original/
   ├─ PDF/
   └─ pptx/
```

Large binaryはGit LFSをtransportとして使用してよい。

- Git LFS object = Original binary
- Git blob内のLFS pointer = locator / metadataでありOriginal本文ではない
- Markdown / HTML / JSON / Summary / Generated Skill = Derived artifactでありOriginalではない
- Google Drive等の外部Copy = Legacy / migration / backup metadataとして存在してもCanonicalへ自動昇格しない

## Tool limitation is not architecture

**Tool / ConnectorがGit LFS objectを取得できないことを理由にCanonical Storageを変更してはいけない。**

Tool制約はExecution Stateだけを変える。

```text
Original exists in GitHub/LFS
        ↓
Tool can materialize exact binary?
  ├─ yes → continue
  └─ no  → BLOCKED_ORIGINAL_UNREADABLE
```

禁止:

- LFSを読めないからDriveをCanonicalに変更
- Pointerしか読めないからMarkdownをOriginal扱い
- Portal HTMLが読めるからOriginal確認済み扱い
- Tool都合だけでStorage / Evidence hierarchyを書き換える

## Exact-original grounding

AIがOriginalを読んだと扱えるのは、実体Binaryを取得できた場合だけ。

Git LFS管理時は、可能ならPointerのOID / sizeと取得Binaryを照合する。

Pointer-only環境では:

- `pointer_only` / `BLOCKED_ORIGINAL_UNREADABLE` と扱う
- 読了済みと主張しない
- Derived ArtifactだけでSource-grounded完了にしない

Local clone / Local Agentが `git lfs pull` 等で実体をmaterializeできる場合、そのWorking Tree上のOriginalを直接読んでよい。

## Language classification invariant

Language Routingは**Original本文の主要説明言語**で判定する。

Filename / title / event名 /既存分類はHintにのみ使用可能。

Original本文を確認できない場合:

```text
LANGUAGE_UNVERIFIED
→ sources/Original/unclassified.json
→ Routing停止
```

推測でJapanese / Englishへ確定しない。

## Japanese route

Japanese OriginalはHuman向け再生成をDefaultで行わない。

```text
SRC → LANG → CAT → PTR → DONE_ORIGINAL
```

`DONE_ORIGINAL` 条件:

- Original identity確認
- sourceLanguage = ja をOriginal本文で確認
- Catalog / Registry整合
- HumanがOriginalへ到達できるPointer確認

## English route

English Originalは**日本語Source-faithful HTML PresentationのDeployまで必須**。

```text
SRC → LANG → MAP → TXT → VIS → NOTE → REP → HTML → QA → DEPLOY → CAT
    → DONE_JAPANESE_PRESENTATION
```

次の状態ではCompleteにしない。

- Original Viewerだけ存在
- 日本語Markdownだけ存在
- HTML未生成
- HTML未Deploy
- QA未完了
- Original link未確認
- Registry / Portal不一致

Portal primary action:

```text
English + deployed Japanese presentation
→ Primary: 日本語版を読む
→ Secondary: Originalを見る
```

未完成Englishは`PENDING_JAPANESE_PRESENTATION`として明示し、完成済みと表示しない。

## No silent fallback

Required stepが実行不能な場合はFallbackで完了扱いにせず、Blocked / Pendingを保持する。

- Original取得不能 → `BLOCKED_ORIGINAL_UNREADABLE`
- Language未確認 → `LANGUAGE_UNVERIFIED`
- English rebuild未完了 → `PENDING_JAPANESE_PRESENTATION`
- Deploy未確認 → `PENDING_DEPLOY`

## Derived artifact boundary

```text
Original Binary          = factual Source of Truth
Catalog / Registry       = identity / routing
Evidence                 = QA / traceability
Japanese Portal HTML     = Human presentation
Markdown                 = build intermediate / legacy derived
Generated Skill          = compressed derived aid
```

Derived ArtifactはOriginalの代替Evidenceへ昇格しない。

## Mutation rule

Canonical StorageやRoutingの変更は、Tool制約・CI失敗・Connector不足を理由に自動実施しない。

Architecture変更が必要に見える場合でも、既存Invariantを維持したままBlocked原因として記録する。

## Required consumers

Document運用に関係する以下SkillはこのSkillを前提とする。

- `register-document`
- `document-language-routing`
- `registered-source-grounding`
- `portal-presentation-publish`
- `library-maintenance`
- `representation-decision`
- `strengthen-markdown`
- `compile-knowledge-skill`

## Acceptance

- Canonical Originalが `sources/Original/` に一意に定義されている
- Git LFS pointerとOriginal binaryが区別されている
- Tool制約でStorage policyが変わらない
- Language未確認時に推測Routingしない
- Englishは日本語HTML DeployまでDONEにならない
- Derived ArtifactをOriginal代替にしない
- Blocked / Pending状態をCompleteへ偽装しない
