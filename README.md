# MyResourceCenter

技術資料・Webサイト・Knowledgeを管理する **Original-first Resource Center** です。

## Architecture

Original Binary Documentは、ファイルサイズに関係なくGoogle Drive `/Sources` をCanonical Storageとして一元管理します。GitHubはCatalog / Knowledge / Evidence / Tooling / Human Presentation metadataを管理します。

```text
Google Drive / Sources                 ← Canonical Original Storage
  ├─ pdf/
  ├─ pptx/
  └─ 未登録/                            ← Intake
          ↓ register-document
GitHub / MyResourceCenter
  ├─ catalog/                           ← identity / routing / taxonomy
  ├─ sources/Japanese/                  ← Human navigation
  ├─ sources/English/                   ← English→Japanese deploy registry
  ├─ sources/evidence/                  ← QA / traceability
  ├─ generated/                         ← derived artifacts
  └─ sources/Original/                  ← Legacy Git mirror only
          ↓ public projection
MyResourceCenter-Portal
  ├─ Japanese → Drive Originalを直接開く
  └─ English  → 日本語Presentation + Drive Original
```

**PDF / PPTXの保存先をサイズによってGit / LFS / Driveへ振り分けません。**

Canonical storage contract:

- `catalog/original-storage.json`

## Repository responsibility

### Google Drive `/Sources`

- PDF / PPTX / DOCX等のOriginal Binary
- Original filename / Drive file ID
- サイズに依存しないCanonical storage

### MyResourceCenter

- `catalog/` — Original / Resource / Relation / Collection / Storage index
- `sources/Japanese/` — Japanese OriginalへのHuman閲覧Pointer
- `sources/English/` — English→Japanese HTMLのDeploy Record
- `sources/evidence/` — QA / traceability
- `sources/markdown/` — Legacy / optional build intermediate
- `.ai/skills/` — 登録・Grounding・再構築・Publish運用
- `generated/skills/` — 再生成可能なAgent向け派生Skill
- `sources/Original/` — 過去にGitへ置いたOriginalのLegacy mirror。Canonicalではない

### MyResourceCenter-Portal

Human向けPresentation / GitHub Pages。

- Japanese: Canonical Drive Originalを直接開く
- English: 日本語HTMLを読む + Canonical Drive Originalへ戻れる
- Documents: `documents.html`

### Unity-Knowledge-Products

MyResourceCenterのOriginalを「Unityで実装するなら」にContextualizeする派生Knowledge。

## AI grounding contract

ユーザーが「登録した資料を元に〜」「この資料を参考に〜」等を依頼した場合、AIは**CatalogからCanonical Drive Originalを解決し、Original実体を直接参照**します。

```text
Catalog / Registry / Portal / Generated Skill
        ↓ locate only
Google Drive Canonical Original
        ↓ mandatory grounding
Answer / Analysis / Design / Code / Quiz / Document
```

禁止事項:

- Git LFS pointerをOriginal本文として扱う
- Markdown / HTML / SummaryをOriginal代替Evidenceとして扱う
- Originalを取得できていないのに「資料を確認済み」と主張する

Canonical Skill:

- `.ai/skills/registered-source-grounding/SKILL.md`

## Document registration

新規OriginalはGoogle Drive `/Sources/未登録` へ追加します。

```text
未登録
  ↓ identity / MIME / duplicate validation
pdf | pptx
  ↓ Drive file ID / Canonical URL registration
Catalog
  ↓
Portal direct-open
```

Canonical Skill:

- `.ai/skills/register-document/SKILL.md`

## Japanese route

日本語Originalは再生成しません。

```text
Drive Original
  ↓ Catalog / Pointer
Portal → Originalを開く
  ↓
DONE_ORIGINAL
```

Defaultで作らないもの:

- 全文Markdown
- 再編集HTML
- Source-to-Markdown QA

## English route

English OriginalはCanonical Originalを維持したまま、日本語Human Presentationへ再構築します。

```text
Drive English Original
  ├─ Portal → Original direct-open
  └─ Source-faithful Japanese rebuild
       ↓
     MyResourceCenter-Portal/documents/English/<slug>/index.html
```

- Original全Page / Slideを確認
- Relevant Speaker Notes / Appendix / Figure / Table / Codeを確認
- Sourceの説明順・具体例・数値・失敗例を保持
- generated / reconstructed visualは `knowledge-figure-design` を適用
- Final Human artifactはStatic HTML
- Markdownを使う場合はBuild Intermediate

## AI Index

- `catalog/original-storage.json`
- `catalog/originals.json`
- `catalog/resources.json`
- `catalog/resources-06.json`
- `catalog/websites.json`
- `catalog/documents.json`
- `catalog/taxonomy.json`
- `catalog/relations.json`
- `catalog/collections.json`
- `catalog/source-integrity.json`
- `catalog/meta.json`

## Source boundaries

```text
Google Drive Original = factual truth / AI Source of Truth
GitHub Catalog        = identity / routing
Evidence              = QA / traceability
Portal HTML           = Human presentation
Markdown              = optional intermediate
Generated Skill       = compressed AI aid
Git Binary Mirror     = legacy only
```

この境界を逆転させません。

## Portal

https://darumappap.github.io/MyResourceCenter-Portal/

## Validation

```bash
python tools/validate_library.py
python tools/validate_relations.py
python tools/validate_collections.py
python tools/validate_generated_skills.py
```
