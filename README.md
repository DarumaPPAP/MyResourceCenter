# MyResourceCenter

技術資料・Webサイト・Knowledgeを管理する **Original-first Resource Center** です。

## Architecture

Original Binary DocumentはGoogle Drive `/Sources` をCanonical Source of Truthとして一元管理します。GitHubはCatalog / Knowledge / Presentation metadata / Evidence / Toolingを管理します。

```text
Google Drive
└─ Sources/                           ← Canonical Original Binary
   ├─ pdf/
   ├─ pptx/
   └─ 未登録/
        ↓ register-document / language routing
MyResourceCenter
  ├─ catalog/                         ← identity / routing / storage metadata
  ├─ sources/Japanese/                ← Human navigation
  ├─ sources/English/                 ← English→Japanese deploy registry
  ├─ sources/evidence/                ← QA / traceability
  ├─ sources/markdown/                ← Legacy / optional build intermediate
  ├─ sources/Original/                ← Legacy Git binary mirror only
  └─ generated/                       ← derived artifacts
          ↓ public projection
MyResourceCenter-Portal
  ├─ Japanese → Canonical Drive Originalを直接開く
  └─ English  → 日本語Presentation + Canonical Drive Original
```

Canonical storage contract:

- `catalog/original-storage.json`

Canonical governance:

- `.ai/skills/resource-center-governance/SKILL.md`

## Repository responsibility

### Google Drive `/Sources`

- PDF / PPTX / DOCX等のCanonical Original Binary
- ファイルサイズや言語でStorage policyを分岐しない
- Canonical identityはDrive file ID + Original filenameを基本とする

### MyResourceCenter

- `catalog/` — Original / Resource / Relation / Collection / Storage index
- `sources/Japanese/` — Japanese OriginalへのHuman閲覧Pointer
- `sources/English/` — English→Japanese HTMLのDeploy Record
- `sources/evidence/` — QA / traceability
- `sources/markdown/` — Legacy / optional build intermediate
- `sources/Original/` — Legacy Git binary mirror。Canonicalではない
- `.ai/skills/` — 登録・Grounding・再構築・Publish運用
- `generated/skills/` — 再生成可能なAgent向け派生Skill

### MyResourceCenter-Portal

- Japanese: Canonical Drive Originalを直接開く
- English: 日本語HTMLをPrimaryとして読む + Canonical Drive Originalへ戻れる
- Documents: `documents.html`

## AI grounding contract

ユーザーが「登録した資料を元に〜」「この資料を参考に〜」等を依頼した場合、AIは**Catalogから解決したCanonical Google Drive Originalを直接参照**します。

```text
Catalog / Registry / Portal / Generated Skill
        ↓ locate only
Google Drive Original
        ↓ mandatory grounding
Answer / Analysis / Design / Code / Quiz / Document
```

禁止事項:

- GitHub `sources/Original/` のLegacy mirrorをCanonical Originalとして扱う
- Markdown / HTML / SummaryをOriginal代替Evidenceとして扱う
- Originalを取得できていないのに「資料を確認済み」と主張する
- Tool制約を理由にSource of Truthを変更する

## Document registration

新規OriginalはGoogle Drive `/Sources/未登録` から登録し、MIMEに応じて `/Sources/pdf` または `/Sources/pptx` へ整理します。

```text
Drive Original intake
  ↓ identity / MIME / duplicate
Canonical Drive folder
  ↓ language verification from Original content
Catalog / Presentation route
```

FilenameだけではLanguageを確定しません。Original本文を確認できない場合は `LANGUAGE_UNVERIFIED` としてRoutingを停止します。

## Japanese route

```text
SRC → LANG → CAT → PTR → DONE_ORIGINAL
```

PortalのPrimary actionはCanonical Drive Original direct-openです。

## English route

```text
SRC → LANG → MAP → TXT → VIS → NOTE → REP → HTML → QA → DEPLOY → CAT
    → DONE_JAPANESE_PRESENTATION
```

- Canonical Drive Original全Page / Slideを確認
- Relevant Speaker Notes / Appendix / Figure / Table / Code / Equationを確認
- Final Human artifactはStatic HTML
- Markdownを使う場合はBuild Intermediate
- Deploy後read-backまで完了して初めてDONE
- Portalは日本語版Primary + Drive Original Secondary

## Source boundaries

```text
Google Drive Original   = factual truth / AI Source of Truth
GitHub Catalog          = identity / routing
Evidence                = QA / traceability
Portal HTML             = Human presentation
Markdown                = optional intermediate / legacy derived
Generated Skill         = compressed AI aid
GitHub Original mirror  = legacy copy only
```

## Portal

https://darumappap.github.io/MyResourceCenter-Portal/

## Validation

```bash
python tools/validate_skill_contracts.py
python tools/validate_library.py
python tools/validate_relations.py
python tools/validate_collections.py
python tools/validate_generated_skills.py
python tools/validate_safe_pipeline.py
```

## Agent policy

- `AGENTS.md`
- `.ai/skills/source-safety/SKILL.md`
- `.ai/skills/resource-center-governance/SKILL.md`

通常変更はValidation → Pull Request → `main` の順で行います。
