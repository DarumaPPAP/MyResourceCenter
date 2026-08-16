---
name: register-document
description: `sources/Original/` に登録されたPDF / PPTX等をCatalogへ登録し、主言語に応じてJapanese pointerまたはEnglish→Japanese Portal HTML presentationを生成・管理する。
---

# register-document

## Purpose

Document登録の入口。

**元資料の保管先をJapanese / Englishで分けない。**

すべての元資料は `sources/Original/` をCanonical Source of Truthとし、言語差はHuman Presentationだけに反映する。

```text
sources/Original/<original>
        ↓
document-language-routing
        ├─ Japanese → Pointer / Catalog / Portal direct-open
        └─ English  → Japanese HTML rebuild / figures / Portal deploy
```

## Canonical locations

- Original Source: `sources/Original/`
- Japanese Presentation Registry: `sources/Japanese/`
- English Presentation Registry: `sources/English/`
- Evidence / QA workspace: `sources/evidence/<DOC-ID>/`
- Legacy / optional build intermediate: `sources/markdown/`
- Original inventory: `catalog/originals.json`
- Document metadata: `catalog/documents.json`
- Human HTML deploy target: `DarumaPPAP/MyResourceCenter-Portal`

## Intake

1. `sources/Original/` またはCatalogから対象Originalを特定する。
2. file identity / MIME / size / duplicate / source hashを確認する。
3. Source本文の主言語を判定する。
4. `.ai/skills/document-language-routing/SKILL.md` を適用する。
5. Routeに必要な処理だけ実行する。

ユーザーが `sources/Original/` へ直接commitした元資料をAIが勝手に移動・改名・再圧縮・再エンコードしてはいけない。

---

# Route A — Japanese → Original Pointer

## Goal

日本語OriginalはそのままHuman-readableなので、再生成せずOriginalを直接開けるようにする。

## Procedure

1. Japanese routeであることをOriginal上で確認。
2. Original identity / title / publisher / author / date / format / hashをCatalogへ登録。
3. `sources/Japanese/` にPresentation Recordを作る。
4. Recordには最低限 `documentId`, `originalPath`, `sourceLanguage: ja`, `presentationMode: original`, `portalAction: open-original` を持たせる。
5. Portal Catalog / CardからOriginalを直接開く導線を用意する。
6. Linkが有効であることを確認する。
7. `DONE_ORIGINAL`。

## Completion gates

```text
SRC → CAT → PTR → DONE_ORIGINAL
```

### Defaultで生成しない

- Source-faithful Markdown
- Translation HTML
- Reconstructed Figure
- Source-to-Markdown QA
- 大規模Evidence Workspace

ユーザーが明示的に派生成果物を要求した場合だけ例外とする。

---

# Route B — English → Japanese Portal HTML

## Goal

英語Originalは、Humanが日本語で読める高品質Presentationへ再構築する。

最終Human成果物は**日本語HTML**であり、Markdownは必要ならBuild Intermediateとしてのみ使う。

## Required skills / protocol

- `.ai/skills/strengthen-markdown/SKILL.md` — English Sourceの日本語Source-faithful content build
- `.ai/skills/representation-decision/SKILL.md`
- `.ai/skills/knowledge-figure-design/SKILL.md` — generated / reconstructed visual時必須
- `.ai/skills/portal-presentation-publish/SKILL.md`
- `docs/SOURCE_FAITHFUL_REBUILD_PROTOCOL.md`

## Completion gates

```text
SRC
→ MAP
→ TXT
→ VIS
→ NOTE
→ REP
→ HTML
→ QA
→ DEPLOY
→ CAT
→ DONE_JAPANESE_PRESENTATION
```

### SRC

- `sources/Original/` のEnglish Originalを直接取得
- page / slide count、Structure、Notes有無、visual densityを確認

### MAP

全Source Unitを次のいずれかへ割り当てる。

- `normalized`
- `merged-with-adjacent`
- `visual-preserved`
- `omitted-with-reason`
- `unreadable`

### TXT

以下のUnique semantic contentを保持する。

- Bullet / Sub-bullet
- Definition / Example
- Architecture / Pipeline
- Code / Equation
- Numeric condition
- Failure / Limitation
- Rejected Alternative
- Production anecdote
- Tool / Device / Feature list
- Speaker Notes固有情報

### VIS

Original Figure / Screenshot / Graph / Tableを確認する。

Reconstructed Diagram / Chart / Supplemental Visualを生成する場合は**必ず `knowledge-figure-design` を適用**する。

### NOTE

日本語Source-faithful contentを組み立てる。

Markdownを使ってもよいが、これはBuild Intermediateであり正本ではない。

### REP

Prose / Table / Code / Original Figure / Reconstructed Diagram / Chart / Mixedの最適なPresentationを決める。

### HTML

`portal-presentation-publish` に従いHuman向けHTMLへ組み上げる。

### QA

- 全Source Unit accounted
- 数値 / 条件 / Code / Equation / Notes確認
- Visual provenance確認
- generated figure review / overflow 0
- HTML内リンク / image / responsive表示確認
- Originalへのlink確認

### DEPLOY

Portalへ配置する。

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

`sources/English/<record>` とCatalogへ:

- `documentId`
- `originalPath`
- `sourceLanguage: en`
- `presentationMode: translated-html`
- `portalPath`
- `portalUrl`
- `deployStatus`
- `sourceHash`
- `generatedFrom`

を記録する。

## Source boundary

```text
Original Source        = AI / factual Source of Truth
Japanese / English     = Human Presentation Registry
Portal HTML            = Human Presentation
Evidence               = QA / traceability
Markdown               = Legacy or build intermediate
Generated Skill        = Derived Agent aid
```

AIが登録資料を根拠として作業するときは `.ai/skills/registered-source-grounding/SKILL.md` に従い、Portal HTMLではなくOriginalを直接参照する。

## Git workflow

- MyResourceCenterはpermanent `work` branchを使用。
- `main`へ直接Document処理をしない。
- 1 execution window = 1 PR `work → main`。
- PortalへのDeployはPortal repository側で履歴を残す。

## Acceptance

- Originalが `sources/Original/` に集約されている
- JapaneseはPointerだけで完結する
- Englishは日本語HTML + generated visual + deployまで完了する
- AI一次参照先がOriginalだけに固定されている
- Original / Presentation / QA / Build Intermediateの責務が混ざっていない
