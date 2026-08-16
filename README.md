# MyResourceCenter

技術資料・Webサイト・Knowledgeを管理する **Original-first Resource Center** です。

## Architecture

Original Binary Documentは `sources/Original/` をCanonical Source of Truthとして一元管理します。Large PDF / PPTX / PNGはGit LFSをtransportとして利用できます。

```text
MyResourceCenter
  ├─ sources/Original/                  ← Canonical Original Binary
  │    ├─ PDF/
  │    └─ pptx/
  │         ↓ register-document / language routing
  ├─ catalog/                           ← identity / routing / taxonomy
  ├─ sources/Japanese/                  ← Human navigation
  ├─ sources/English/                   ← English→Japanese deploy registry
  ├─ sources/evidence/                  ← QA / traceability
  ├─ sources/markdown/                  ← Legacy / optional build intermediate
  └─ generated/                         ← derived artifacts
          ↓ public projection
MyResourceCenter-Portal
  ├─ Japanese → Originalを直接開く
  └─ English  → 日本語Presentation + Original
```

Canonical storage contract:

- `catalog/original-storage.json`

Canonical governance:

- `.ai/skills/resource-center-governance/SKILL.md`

## Git LFS boundary

```text
Git LFS object       = Original binary
Git blob LFS pointer = locator / metadata only
```

Pointerしか取得できない環境では資料本文を読んだ扱いにしません。

```text
BLOCKED_ORIGINAL_UNREADABLE
```

Tool / ConnectorがLFS objectを取得できないことを理由にCanonical StorageをDrive等へ変更しません。

## Repository responsibility

### MyResourceCenter

- `sources/Original/` — PDF / PPTX等のCanonical Original Binary
- `catalog/` — Original / Resource / Relation / Collection / Storage index
- `sources/Japanese/` — Japanese OriginalへのHuman閲覧Pointer
- `sources/English/` — English→Japanese HTMLのDeploy Record
- `sources/evidence/` — QA / traceability
- `sources/markdown/` — Legacy / optional build intermediate
- `.ai/skills/` — 登録・Grounding・再構築・Publish運用
- `generated/skills/` — 再生成可能なAgent向け派生Skill

### MyResourceCenter-Portal

Human向けPresentation / GitHub Pages。

- Japanese: Canonical Originalを直接開く
- English: 日本語HTMLをPrimaryとして読む + Canonical Originalへ戻れる
- Documents: `documents.html`

### Unity-Knowledge-Products

MyResourceCenterのOriginalを「Unityで実装するなら」にContextualizeする派生Knowledge。

## AI grounding contract

ユーザーが「登録した資料を元に〜」「この資料を参考に〜」等を依頼した場合、AIは**Canonical Original binaryを直接参照**します。

```text
Catalog / Registry / Portal / Generated Skill
        ↓ locate only
sources/Original/<original> actual binary
        ↓ mandatory grounding
Answer / Analysis / Design / Code / Quiz / Document
```

禁止事項:

- Git LFS pointerをOriginal本文として扱う
- Markdown / HTML / SummaryをOriginal代替Evidenceとして扱う
- Originalを取得できていないのに「資料を確認済み」と主張する
- Tool制約を理由にSource of Truthを変更する

Canonical Skill:

- `.ai/skills/registered-source-grounding/SKILL.md`

## Document registration

新規Originalは `sources/Original/` へ登録します。

```text
Original added
  ↓ identity / MIME / duplicate / binary availability
Language verification from Original content
  ↓
Catalog / Presentation route
```

Canonical Skill:

- `.ai/skills/register-document/SKILL.md`
- `.ai/skills/document-language-routing/SKILL.md`

FilenameだけではLanguageを確定しません。Original本文を確認できない場合は `LANGUAGE_UNVERIFIED` として `sources/Original/unclassified.json` に残します。

## Japanese route

日本語OriginalはDefault再生成しません。

```text
SRC → LANG → CAT → PTR → DONE_ORIGINAL
```

PortalのPrimary actionはOriginal direct-openです。

Defaultで作らないもの:

- 全文Markdown
- 再編集HTML
- Source-to-Markdown QA

## English route

English OriginalはCanonical Originalを維持したまま、日本語Human Presentationへ再構築します。

```text
SRC → LANG → MAP → TXT → VIS → NOTE → REP → HTML → QA → DEPLOY → CAT
    → DONE_JAPANESE_PRESENTATION
```

- Original全Page / Slideを確認
- Relevant Speaker Notes / Appendix / Figure / Table / Code / Equationを確認
- Sourceの説明順・具体例・数値・失敗例を保持
- generated / reconstructed visualは `knowledge-figure-design` を適用
- Final Human artifactはStatic HTML
- Markdownを使う場合はBuild Intermediate
- Deploy後read-backまで完了して初めてDONE

Portal:

```text
English + deployed
→ Primary: 日本語版を読む
→ Secondary: Originalを見る

English + pending
→ 日本語版再構築待ち
```

Original ViewerだけではEnglish routeをCompleteにしません。

## Source boundaries

```text
GitHub Original Binary = factual truth / AI Source of Truth
Git LFS Pointer        = locator only
Catalog / Registry     = identity / routing
Evidence               = QA / traceability
Portal HTML            = Human presentation
Markdown               = optional intermediate / legacy derived
Generated Skill        = compressed AI aid
External copy metadata = legacy provenance only
```

この境界をTool都合で逆転させません。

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

通常変更は `work` Branch → Validation → Pull Request → `main` の順で行います。
