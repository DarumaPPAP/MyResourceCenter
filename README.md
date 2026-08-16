# MyResourceCenter

技術資料・Webサイト・Original Sourceを管理する **Source Libraryの正本** です。

## Document architecture

Documentの元資料は言語に関係なく `sources/Original/` に集約します。

```text
sources/Original/                  ← AI / factual Source of Truth
        ↓ language routing
        ├─ Japanese
        │    ↓
        │  sources/Japanese/       ← pointer / presentation registry
        │    ↓
        │  Portal → Originalを直接開く
        │
        └─ English
             ↓
           Source-faithful Japanese rebuild
             ↓
           knowledge-figure-design when needed
             ↓
           MyResourceCenter-Portal/documents/English/<slug>/index.html
             ↓
           sources/English/        ← deployment registry
```

**Japanese / EnglishはOriginalの保存先ではありません。Human Presentationの管理層です。**

## Repository responsibility

### MyResourceCenter

- `sources/Original/` — PDF / PPTX / DOCX等の元資料本体
- `sources/Japanese/` — 日本語OriginalへのHuman閲覧Pointer
- `sources/English/` — English→Japanese HTMLのDeploy Record
- `sources/evidence/` — English rebuild QA / traceability
- `sources/markdown/` — Legacy / optional build intermediate
- `catalog/` — Original / Resource / Relation / Collection index
- `.ai/skills/` — 登録・Grounding・再構築・Visual・Publish運用
- `generated/skills/` — 再生成可能なAgent向け派生Skill

### MyResourceCenter-Portal

Human向けPresentation / GitHub Pagesを管理します。

- Japanese: Originalを直接開く
- English: 日本語HTMLを読む + Originalへ戻れる
- English HTML canonical path: `documents/English/<slug>/index.html`

### Unity-Knowledge-Products

MyResourceCenterのOriginalを「Unityで実装するなら」にContextualizeする派生Knowledge。

## Japanese route

日本語Originalは再生成しません。

```text
sources/Original/<japanese-original>
  ↓
SRC → CAT → PTR
  ↓
Portal → Originalを開く
  ↓
DONE_ORIGINAL
```

Defaultで作らないもの:

- 全文Markdown
- 再編集HTML
- 再構築Figure
- Source-to-Markdown QA

## English route

English Originalは日本語Human Presentationへ再構築します。

```text
sources/Original/<english-original>
  ↓
SRC → MAP → TXT → VIS → NOTE → REP → HTML → QA → DEPLOY → CAT
  ↓
MyResourceCenter-Portal/documents/English/<slug>/index.html
  ↓
DONE_JAPANESE_PRESENTATION
```

- Original全Page / Slideを確認
- Relevant Speaker Notes / Appendix / Figure / Table / Codeを確認
- Sourceの説明順・具体例・数値・失敗例を保持
- generated / reconstructed visualは `knowledge-figure-design` を必須適用
- Final Human artifactはStatic HTML
- Markdownを使う場合はBuild Intermediate

## AI grounding contract

ユーザーが「登録した資料を元に〜」「この資料を参考に〜」等を依頼した場合、AIは**必ずOriginalを直接参照**します。

```text
Catalog / Japanese Registry / English Registry / Portal HTML / Generated Skill
        ↓ locate only
sources/Original/<original>
        ↓ mandatory grounding
Answer / Analysis / Design / Code / Quiz / Document
```

Portal HTMLやGenerated Skillだけを読んでOriginal参照済みとは扱いません。

Canonical Skill:

- `.ai/skills/registered-source-grounding/SKILL.md`

## AI Index

AIはCatalogを対象特定に使い、最終GroundingはOriginalへ戻ります。

- `catalog/resources.json`
- `catalog/websites.json`
- `catalog/documents.json`
- `catalog/originals.json`
- `catalog/taxonomy.json`
- `catalog/relations.json`
- `catalog/collections.json`
- `catalog/source-integrity.json`
- `catalog/meta.json`

## Documents

- `sources/Original/` — New canonical Original location
- `sources/Japanese/` — Japanese pointer registry
- `sources/English/` — English presentation deployment registry
- `sources/evidence/` — Rebuild QA
- `sources/markdown/` — Legacy / optional intermediate
- `sources/originals/` — Legacy inventory。別Migrationまで維持

既存Legacy OriginalはこのArchitecture変更だけでは自動移動しません。ユーザーが今後直接追加するOriginalから `sources/Original/` を使用します。

## Skills

- `.ai/skills/document-language-routing/SKILL.md`
- `.ai/skills/registered-source-grounding/SKILL.md`
- `.ai/skills/register-document/SKILL.md`
- `.ai/skills/strengthen-markdown/SKILL.md`
- `.ai/skills/representation-decision/SKILL.md`
- `.ai/skills/knowledge-figure-design/SKILL.md`
- `.ai/skills/portal-presentation-publish/SKILL.md`
- `.ai/skills/compile-knowledge-skill/SKILL.md`
- `.ai/skills/library-maintenance/SKILL.md`

English Visual flow:

```text
Original Fact
  ↓
representation-decision
  ↓
knowledge-figure-design
  ↓
figure-review / overflow QA
  ↓
Portal HTML asset
```

## Source boundaries

```text
Original Source      = factual truth / AI Source of Truth
Evidence             = QA / traceability
Japanese Registry    = Human navigation
English Portal HTML  = Human presentation
Generated Skill      = compressed AI aid
```

この境界を逆転させません。

## Validation

```bash
python tools/validate_library.py
python tools/validate_relations.py
python tools/validate_collections.py
python tools/validate_generated_skills.py
```

English Presentationでは追加でOriginal coverage / visual provenance / HTML links / Portal deploy URLを確認します。
