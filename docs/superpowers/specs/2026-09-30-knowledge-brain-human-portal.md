# MyResourceCenter Knowledge Brain / Human Portal
## Requirements Specification

## 1. Goal

以下の2 Repositoryを、HumanとAIが共通のKnowledge Baseとして利用できる構造へ更新する。

- `DarumaPPAP/MyResourceCenter`
- `DarumaPPAP/MyResourceCenter-Portal`

最終的に以下を両立する。

### Human Portal

人間が日常的に、

- Document
- Website
- Collection
- Trend

を高速に探索・閲覧できるTechnical Knowledge Portal。

### AI Knowledge Brain

AIが、

- Website
- Document
- Collection
- Relation
- Evidence

を少ないContextと少ない探索回数で利用し、必要な場合だけCanonical Originalまで遡れるKnowledge Base。

---

# 2. Source of Truth

DocumentのCanonical factual Source of Truthは引き続き：

```text
Google Drive
KnowledgeLibrary/Sources
```

とする。

以下はCanonical Sourceではない。

- Portal HTML
- Thumbnail
- AI Summary
- Presentation Index
- AI Compact Index
- Generated Report
- Derived Figure

AIがFactを最終確認する必要がある場合は、EvidenceまたはCanonical Originalへ戻る。

---

# 3. Google Drive Access Contract

Codex Cloudには `KnowledgeLibrary/Sources` への**読み取り専用アクセス**を許可する。

許可：

```text
Read
List
Metadata inspection
PDF/PPTX Original retrieval
Content inspection
First-page extraction
```

禁止：

```text
Rename
Move
Delete
Upload
Overwrite
Permission change
Sharing change
Folder restructuring
```

Google Drive OriginalをPortal/UI都合で変更しない。

Google Driveへのアクセスが利用できない場合は、Original依存処理を完了扱いにしない。

---

# 4. Resource Identity Architecture

Knowledge Graphの共通Resource Identityを `RES-*` とする。

```text
Resource
RES-*
│
├─ kind=website
│   └─ Canonical URL
│
└─ kind=document
    ├─ DOC-*       Document / Evidence Identity
    └─ Drive ID    Canonical Original Identity
```

責務：

```text
RES-*    = Knowledge Resource
DOC-*    = Document processing / Evidence
Drive ID = Canonical binary
COL-*    = Reading Guide / Collection
```

Collection / Relation / AI Retrievalは原則 `RES-*` を使用する。

`DOC-*` を第二のCollection Member IDとして導入しない。

---

# 5. Existing Document Migration

既存Document全件について：

1. `RES-*` の存在確認
2. 未存在ならResource ID発行
3. `DOC ↔ RES ↔ Drive ID` 対応確定
4. Resource metadata同期
5. Collection assignment再評価
6. AI Compact Index再生成
7. Portal Projection更新

を行う。

---

# 6. Document Registration Pipeline

新規Document登録は以下を必須Pipelineとする。

```text
Google Drive Original
        ↓
Identity / Duplicate Check
        ↓
DOC ID
        ↓
Native First-page Text Extraction
        ↓
Title Resolution
        ↓
First-page Thumbnail Generation
        ↓
RES ID
        ↓
Taxonomy / Metadata
        ↓
Source-grounded Derived Summary
        ↓
Collection Evaluation
        ↓
Relation Candidate Evaluation
        ↓
AI Compact Index
        ↓
Portal Presentation Projection
        ↓
Validation
```

Collection Evaluation未実施のままRegistration Completeにしない。

適切なCollectionが存在しない場合は正常な `unassigned` とする。

---

# 7. Document Title

表示Titleの優先順位：

```text
1. Manual Override
2. First-page / First-slide Native Main Heading
3. Google Drive Filename without extension
```

通常PipelineではOCRを使用しない。

AIによる創作Titleは禁止。

内部では最低限：

```text
extractedTitle
titleOverride
displayTitle
```

を区別可能にする。

Human Portal / AI Compact Indexでは最終Display Titleを使用する。

---

# 8. Document Thumbnail

実Originalの：

- PDF → Page 1
- PPTX → Slide 1

を静的Thumbnailとして生成する。

生成タイミング：

```text
Document Registration時
```

Browser runtimeでPDF/PPTXを毎回Renderしない。

推奨：

```text
assets/generated/documents/<stable-id>.webp
```

表示ルール：

- `object-fit: contain`
- Original pageをcropしない
- Neutral background
- Lazy loading
- Missing thumbnail fallback

ThumbnailはPresentation ArtifactでありEvidenceではない。

---

# 9. Document Presentation Index

Human Portal専用のDocument Projectionを生成する。

最低限：

```text
resourceId
documentId
driveId
title
sourceFormat
thumbnail
engine
level
tags
domains
canonicalUrl
```

`domains` はMRC `catalog/taxonomy.json` に登録された値から選ぶcanonical Presentation metadataであり、`catalog/document-identities.json` では管理しない。配列を必須とし、空配列を許容する。値がある場合はTaxonomy内の重複しない値だけを使う。根拠が不足するDocumentは `domains: []` のままにする。イベント名、filenameだけ、`CEDEC2026` tag、`General` engine、弱いtitle連想だけではDomainを設定しない。PortalはDomainを推論せず、空配列を「未分類」として一覧・検索に残す。必要ならTaxonomy外のUI Filter値 `__unclassified__` で空配列を抽出する。Private/internal informationをPublic Portalへ公開しない。

Domain acceptance criteria:

- Domainを持つDocumentは `taxonomy.domains` の値だけを使い、重複を持たない。
- 根拠不足のDocumentは `domains: []` を維持できる。
- PortalはDomainを補完・推論しない。
- 未分類Documentも一覧・検索から除外されない。
- 必要に応じ、Portal専用の「未分類」Filterで `domains.length === 0` を選べる。これはTaxonomyへ追加しない。

---

# 10. Documents UI

参考：

`technote.qualiarts.jp`

ただしVisual Copyではなく情報階層のみ参考にする。

表示優先順位：

```text
1. First-page Thumbnail
2. Actual Document Title
3. Format + Engine
4. Tags
```

一覧で原則表示しない：

```text
Drive filename
Language guess
Google Drive Original label
Internal IDs
Review-state management data
```

Filter：

```text
Search
Category
Format
Tags
```

Navigation：

```text
Document List
→ Portal Viewer
→ Google Drive Original
```

Thumbnailはfixed container + containとする。

---

# 11. Website Title Registration

Website Titleは登録時に実ページから取得する。

優先順位：

```text
1. Structured Data article headline
2. Article main heading
3. Valid h1
4. og:title
5. HTML title
6. Manual/Input title
7. URL
```

全Websiteを定期巡回しない。

登録済みWebsite Titleを定期自動更新しない。

将来的に個別ResourceだけRefreshできる設計は許可する。

---

# 12. Website UI

Website一覧は画像なしを基本とする。

方向性：

```text
Dense Technical Directory
High Information Density
```

主表示：

- Actual Page Title
- Publisher
- Topics
- Tags
- 必要最小限のReview / Use State

大量のDashboard Card UIを避ける。

---

# 13. Collection Contract

CollectionはFolder/Categoryではなく、

> 特定テーマをHuman / AIが段階的に理解するReading Guide

とする。

画像は使用しない。

Collection memberは `RES-*`。

1 Resourceの複数Collection所属を許可する。

Roles：

```text
foundation
overview
implementation
production-case
optimization
failure-case
research
advanced
```

同一ResourceがCollectionごとに異なるRoleを持ってよい。

---

# 14. Collection Assignment

判定入力優先順位：

```text
1. Canonical Tags / Topics
2. Title
3. Engine / Domain
4. Source-grounded Derived Summary
5. Evidence
```

Collection評価だけを理由に毎回Original全文を再取得しない。

### High Confidence

- 強いCanonical Topic一致
- 複数Metadataによる補強
- 他候補との差が明確

→ 自動Assignment

### Medium Confidence

- 複数Collectionが妥当
- Metadataだけでは断定不能

→ Assignment Candidate

### Low Confidence

→ Unassigned

High ConfidenceはRecallよりPrecisionを優先する。

---

# 15. Unassigned

Unassignedは正常状態。

最低限：

```text
collectionAssignment = unassigned
reason = ...
```

を保持する。

Human Portalでは警告しない。

AI Retrieval対象から除外しない。

Maintenance時には確認できるようにする。

---

# 16. New Collection Candidate

既存Collectionへ属さないResourceが増え、意味のあるKnowledge Clusterを形成した場合、新Collection候補を作る。

```text
Resources
→ Cluster detection
→ Collection Candidate
→ Pending Review Queue
→ Review
→ Approved
→ catalog/collections.json
```

自動でCanonical Collectionへ昇格させない。

Candidateには：

```text
candidate ID
suggested title
reason
member resources
shared topics
suggested reading path
suggested roles
status
```

を保持する。

---

# 17. Relation Lifecycle

RelationはCollectionより意味が強いためCanonical Relationを自動生成しない。

AIは：

```text
from
to
relation type
reason
evidence
```

を持つRelation Candidateまで生成可能。

Review後のみCanonical `relations.json` へ追加する。

---

# 18. Legacy Collection Backfill

既存Resource全件についてCollection assignmentを再評価する。

特に：

```text
COL-OIT
Order Independent Transparency
```

が空になっている原因を修正する。

AVBOITなどTags / Topics / EvidenceからHigh Confidenceで判断できるResourceを適切に割り当てる。

他Collectionについても同様の欠落を監査する。

推測による一括割当は禁止。

---

# 19. AI Compact Resource Index

AI Retrieval専用の軽量Projectionを生成する。

最低限：

```text
resourceId
kind
title
topics
tags
derived summary
collections
relations
source pointer
```

Document source pointerから直接：

```text
DOC ID
Drive ID
Canonical URL
```

へ到達可能にする。

Human Presentation情報：

```text
thumbnail
CSS
UI state
layout
```

は入れない。

---

# 20. Derived Summary

AI Retrieval用Summaryを許可する。

ただし：

```text
source-grounded-derived
```

として扱う。

用途：

```text
Candidate Selection
Retrieval Ranking
Context Narrowing
```

には使用可能。

Final factual groundingとしてSummaryだけを使わない。

---

# 21. AI Retrieval Contract

基本Flow：

```text
Question
↓
Compact Resource Index
↓
Hybrid Retrieval
↓
Top 3–5 Resources
↓
Collection / Relation 1-hop
↓
Evidence
↓
Canonical Original when required
```

Hybrid Retrievalでは：

- Title
- Canonical Tags
- Topics
- Collection
- Derived Summary
- Relation

を利用する。

Semantic Search backendが現在存在しない場合、大規模Vector DB等を勝手に導入しない。

まずContractとMetadataを整える。

---

# 22. Required Skill Updates

最低限：

```text
register-document
register-website
resource-center-governance
library-maintenance
portal-presentation-publish
```

を新Architectureへ整合させる。

同じContractをSkillごとに大量複製せず、上位ContractとConsumer Skillの責務を整理する。

---

# 23. Portal Visual System

Portal全体：

- AI SaaS Dashboard感を減らす
- Card乱用を避ける
- Typography / spacing / divider主体
- Neutral palette + limited accent
- ShadowよりBorder
- Radius控えめ
- Dark Mode維持
- Responsive
- Keyboard / focus accessibility維持
- Static GitHub Pages architecture維持

React / Vue等へのFramework Migrationは行わない。

---

# 24. Home

採用Direction：

```text
Visual Discovery
Game Scene + Technical Graphics
```

Heroでは：

- Game Environment
- Geometry
- Wireframe
- Rendering
- Shader
- Lighting
- GPU / Data visualization

を融合する。

Fantasy専用Portalにはしない。

---

# 25. Trend

採用Direction：

```text
Editorial / Magazine
```

Technical / Graphics / Data Visualization寄り。

現在の：

- Article bodyを保存しない
- Article imageを無条件保存しない
- Short-lived discovery

契約を維持する。

---

# 26. Collections UI

画像なし。

Reading PathそのものをUIにする。

一覧では最大3 Step程度表示：

```text
01 Foundation
↓
02 Implementation
↓
03 Production Case

+N more
```

空Collectionは：

```text
準備中
Resources are being curated.
```

として表示。

大分類：

```text
Rendering
AI
Tools
...
```

によるGroupingを可能にする。

---

# 27. Collection Ordering

基本：

```text
Category
→ Collection Title
```

手動Orderだけに依存しない。

---

# 28. Public Boundary

Portalへ公開可能なのはPublic-safe Projectionのみ。

禁止：

- Private Evidence detail
- Logs
- Restricted data
- Private Drive topology
- Operational trace
- Internal AI reasoning
- Credential
- OAuth token

---

# 29. Validation

既存Validatorを弱めない。

最低限検証：

## Identity

- RES uniqueness
- DOC ↔ RES ↔ Drive integrity
- duplicateなし

## Document

- Display Title
- Title provenance
- Thumbnail or fallback
- Canonical URL

## Collection

- RES member only
- valid role
- no dangling references
- duplicateなし
- assignment stateあり

## AI Projection

- Source pointer valid
- Derived Summary marking
- Relation / Collection reference integrity
- Private field leakageなし

## Portal

- Public Boundary
- Broken assetなし
- Responsive
- Light/Dark
- Internal Drive topology漏洩なし

---

# 30. Tests

最低限：

- Native page title extraction
- Extraction failure → Filename fallback
- Manual override priority
- Thumbnail generation
- Missing thumbnail fallback
- Website headline resolution
- Collection High assignment
- Ambiguous → Candidate
- No match → Unassigned
- Relation candidate isolation
- DOC / RES / Drive mapping
- Public projection sanitization
- AI Compact Index integrity

---

# 31. Migration Order

実装順：

```text
1. Architecture / Schema
2. Skills
3. Validators / Tests
4. AI Compact Index
5. Resource Identity Backfill
6. Collection Backfill
7. Document Presentation Index
8. Title / Thumbnail Pipeline
9. Website Registration Title
10. Portal UI
11. Full Validation
12. PR
```

UIから先に作らない。

---

# 32. Non-Goals

今回行わない：

- Original BinaryのGitHub Mirror
- Google Drive OriginalのRename
- Drive Move / Delete / Upload
- Website全件定期巡回
- OCR-first Title extraction
- Automatic Canonical Relation
- Automatic New Collection creation
- Collection images
- Website thumbnails
- AI SummaryのCanonical Fact化
- Validator緩和
- Framework migration
- Source of Truth変更

---

# 33. Completion Criteria

以下を満たす。

1. Website / Documentが共通RES Layerで扱える。
2. Existing Document Resource migrationが完了、またはDrive Blockerが明確。
3. DOC ↔ RES ↔ Driveを検証できる。
4. Document Title priorityが実装される。
5. First-page Thumbnail Pipelineが実装される。
6. 実Originalへアクセス可能な資料はBackfillされる。
7. Website登録時Actual Titleが取得される。
8. CollectionsがReading Path UIになる。
9. High Confidence Assignmentが実装される。
10. Medium Candidateが追跡可能。
11. Unassignedが追跡可能。
12. New Collection Candidate Queueが存在する。
13. RelationはCandidate止まり。
14. COL-OITを含むLegacy Backfillを監査する。
15. AI Compact IndexからOriginal pointerへ直接到達できる。
16. Human Portal / AI Projectionが分離される。
17. Public Boundaryを維持する。
18. Existing tests + new testsが成功する。
19. README / Architecture / Skillsが実装と一致する。
20. Review可能なPRを作成する。

Google Drive Permission不足等の外部要因だけで未完了の場合は、その部分のみBLOCKED/PENDINGとして明示する。
