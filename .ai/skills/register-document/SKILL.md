---
name: register-document
description: Google Drive `/Sources` に保存されたPDF / PPTX等のOriginalをCatalogへ登録し、主言語に応じてJapanese direct-openまたはEnglish→Japanese Portal HTMLへRoutingする。
---

# register-document

## Required policy

最初に `.ai/skills/resource-center-governance/SKILL.md` を適用する。

## Purpose

Document登録の入口。すべてのOriginal binaryはGoogle Drive `/Sources` をCanonical Original Storageとし、GitHubはCatalog / Knowledge / Presentation metadata / Evidence / Toolingを管理する。

```text
Google Drive / Sources / 未登録
        ↓ identity / duplicate / MIME validation
Google Drive / Sources / pdf | pptx
        ↓ Catalog registration
        ├─ Japanese → Portal direct-open
        └─ English  → Source-faithful Japanese HTML + Original direct-open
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
- Legacy / optional build intermediate: `sources/markdown/`
- Legacy Git binary mirror: `sources/Original/`
- Human HTML deploy target: `DarumaPPAP/MyResourceCenter-Portal`

## Intake

1. Google Drive `/Sources/未登録` から対象Originalを検出する。
2. Drive file ID / filename / MIME / size / duplicateを確認する。
3. 同一OriginalがCatalog登録済みなら重複登録しない。
4. MIMEに対応するCanonical folder (`pdf` / `pptx`) へ移動する。
5. Drive file IDとCanonical URLをCatalogへ登録する。
6. Canonical Drive Original本文から主要説明言語を確認する。
7. 本文を確認できない場合は `LANGUAGE_UNVERIFIED` としてRoutingを停止する。
8. `.ai/skills/document-language-routing/SKILL.md` を適用する。
9. PortalからCanonical Drive Originalへ到達できることを確認する。

OriginalをAIが勝手に改名・再圧縮・再エンコード・形式変換してはいけない。

## Route A — Japanese

```text
SRC → LANG → CAT → PTR → DONE_ORIGINAL
```

- Canonical Drive Originalを直接確認する。
- `sourceLanguage = ja` をOriginal本文で確認する。
- Catalogには最低限 `documentId`, `driveId`, `canonicalOriginalUrl`, `sourceLanguage`, `presentationMode` を保持する。
- PortalのPrimary actionはCanonical Drive Original direct-open。
- Defaultで全文Markdown / Translation HTML / Reconstructed Figureを生成しない。

## Route B — English

```text
SRC → LANG → MAP → TXT → VIS → NOTE → REP → HTML → QA → DEPLOY → CAT
    → DONE_JAPANESE_PRESENTATION
```

- Canonical Drive Originalを直接取得する。
- page / slide count、Structure、Relevant Notes、Figure / Table / Code / Equationを確認する。
- Source-faithful Japanese HTMLを構築する。
- Portalには日本語PresentationをPrimary、Canonical Drive OriginalをSecondaryとして配置する。
- QA / Deploy / read-back未完了なら `PENDING_JAPANESE_PRESENTATION` または `PENDING_DEPLOY`。

## Source boundary

```text
Google Drive Original   = AI / factual Source of Truth
GitHub Catalog          = identity / routing
Japanese / English      = Human Presentation Registry
Portal HTML             = Human Presentation
Evidence                = QA / traceability
Markdown                = Legacy / build intermediate
Generated Skill         = Derived Agent aid
GitHub sources/Original = Legacy mirror only
```

## Acceptance

- すべてのOriginalがサイズ・言語に関係なくGoogle Drive `/Sources` の同一Storage policyで管理される
- Drive file ID / Canonical URLがCatalogに登録される
- JapaneseはCanonical Drive Original direct-openで完結する
- Englishは日本語HTML + Canonical Drive Original direct-openの二経路を持つ
- AI一次参照先がCanonical Drive Originalだけに固定されている
- GitHub mirror / Markdown / Portal HTMLをOriginal代替にしない
