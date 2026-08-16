---
name: register-document
description: Google Drive `/Sources` に保存されたPDF / PPTX等のOriginalをCatalogへ登録し、主言語に応じてJapanese direct-openまたはEnglish→Japanese Portal HTML presentationを生成・管理する。
---

# register-document

## Purpose

Document登録の入口。

**Originalの保存先をサイズ・言語・AI可読性で別サービスへ分岐しない。**

すべての元資料はGoogle Drive `/Sources` をCanonical Original Storageとし、GitHubはCatalog / Knowledge / Presentation metadata / Toolingを管理する。

```text
Google Drive / Sources / 未登録
        ↓ identity / duplicate / MIME validation
Google Drive / Sources / pdf | pptx
        ↓ Catalog registration
        ├─ Japanese → Portal direct-open
        └─ English  → Japanese HTML rebuild + Original direct-open
```

## Canonical locations

- Original Storage root: Google Drive `/Sources`
- PDF: Google Drive `/Sources/pdf`
- PPTX: Google Drive `/Sources/pptx`
- Intake: Google Drive `/Sources/未登録`
- Storage contract: `catalog/original-storage.json`
- Original inventory: `catalog/originals.json` + registered Original resources
- Document metadata: `catalog/documents.json`
- Japanese Presentation Registry: `sources/Japanese/`
- English Presentation Registry: `sources/English/`
- Evidence / QA workspace: `sources/evidence/<DOC-ID>/`
- Legacy Git binary mirror: `sources/Original/`
- Human HTML deploy target: `DarumaPPAP/MyResourceCenter-Portal`

## Intake

1. Google Drive `/Sources/未登録` から対象Originalを検出する。
2. Drive file ID / filename / MIME / size / duplicateを確認する。
3. 同一Originalが既にCatalog登録済みなら重複登録しない。
4. MIMEに対応するCanonical folder (`pdf` / `pptx`) へ移動する。
5. Drive file IDとCanonical URLをCatalogへ登録する。
6. Source本文の主言語をOriginal上で確認できる場合は判定する。
7. `.ai/skills/document-language-routing/SKILL.md` を適用する。
8. Portal CatalogへOriginal URLを投影し、ワンクリックで開けることを確認する。

OriginalをAIが勝手に改名・再圧縮・再エンコード・形式変換してはいけない。

---

# Route A — Japanese → Original direct-open

## Goal

日本語Originalは再生成せず、PortalからCanonical Drive Originalを直接開けるようにする。

## Procedure

1. Japanese routeであることをOriginal上で確認。
2. Drive file ID / title / publisher / author / date / format等をCatalogへ登録。
3. `sources/Japanese/` にPresentation Recordを作る場合、`canonicalOriginalUrl` / `driveId` を保持する。
4. Portal CardからDrive Originalへ直接リンクする。
5. Linkが有効であることを確認する。
6. `DONE_ORIGINAL`。

### Defaultで生成しない

- Source-faithful Markdown
- Translation HTML
- Reconstructed Figure
- Source-to-Markdown QA

ユーザーが明示的に派生成果物を要求した場合だけ例外とする。

---

# Route B — English → Japanese Portal HTML

## Goal

English OriginalはCanonical Drive Originalを正本に保ったまま、日本語Human Presentationへ再構築する。

```text
Google Drive English Original
        ├─ direct-open from Portal
        └─ Source-faithful Japanese HTML
```

## Required skills / protocol

- `.ai/skills/registered-source-grounding/SKILL.md`
- `.ai/skills/strengthen-markdown/SKILL.md`
- `.ai/skills/representation-decision/SKILL.md`
- `.ai/skills/knowledge-figure-design/SKILL.md`
- `.ai/skills/portal-presentation-publish/SKILL.md`
- `docs/SOURCE_FAITHFUL_REBUILD_PROTOCOL.md`

## Completion gates

```text
SRC → MAP → TXT → VIS → NOTE → REP → HTML → QA → DEPLOY → CAT → DONE_JAPANESE_PRESENTATION
```

### SRC

- CatalogからCanonical Drive Originalを解決し直接取得する。
- page / slide count、Structure、Notes有無、visual densityを確認する。
- Connector制約等でOriginalを完全に取得できない場合、読了済みとして先へ進めない。

### MAP / TXT / VIS / NOTE / REP

OriginalのUnique semantic content、Figure / Screenshot / Graph / Table / Speaker Notesを確認し、Source-faithful presentationを構築する。Markdownを使う場合はBuild Intermediateであり正本ではない。

### HTML / QA / DEPLOY

Portalへ日本語HTMLを配置し、必ずCanonical Drive Originalへの戻りリンクを付ける。

Canonical target:

```text
MyResourceCenter-Portal/
└─ documents/
   └─ English/
      └─ <slug>/
         ├─ index.html
         └─ assets/
```

### CAT

Catalog / Registryへ最低限以下を記録する。

- `documentId`
- `driveId`
- `canonicalOriginalUrl`
- `sourceLanguage`
- `presentationMode`
- `portalPath`
- `portalUrl`
- `deployStatus`

## Source boundary

```text
Google Drive Original   = AI / factual Source of Truth
GitHub Catalog          = identity / routing
Japanese / English      = Human Presentation Registry
Portal HTML             = Human Presentation
Evidence                = QA / traceability
Markdown                = Legacy or build intermediate
Generated Skill         = Derived Agent aid
GitHub sources/Original = Legacy mirror
```

AIが登録資料を根拠として作業するときは `.ai/skills/registered-source-grounding/SKILL.md` に従い、Canonical Drive Originalを直接参照する。

## Acceptance

- すべてのOriginalがサイズに関係なくGoogle Drive `/Sources` の同一Storage policyで管理される。
- Drive file ID / Canonical URLがCatalogに登録される。
- PortalからOriginalをワンクリックで開ける。
- JapaneseはOriginal direct-openで完結する。
- Englishは日本語HTML + Original direct-openの二経路を持つ。
- AI一次参照先がCanonical Drive Originalだけに固定されている。
- Git LFS pointer / Markdown / Portal HTMLをOriginal代替にしない。
